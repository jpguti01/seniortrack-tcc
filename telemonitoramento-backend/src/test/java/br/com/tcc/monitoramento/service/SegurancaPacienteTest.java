package br.com.tcc.monitoramento.service;

import br.com.tcc.monitoramento.model.Alerta;
import br.com.tcc.monitoramento.model.Cuidador;
import br.com.tcc.monitoramento.model.Gravidade;
import br.com.tcc.monitoramento.model.LimiarSeguranca;
import br.com.tcc.monitoramento.model.Paciente;
import br.com.tcc.monitoramento.model.RegistroSinalVital;
import br.com.tcc.monitoramento.model.RegistroSinalVital.StatusAvaliacao;
import br.com.tcc.monitoramento.model.RegistroSinalVital.TipoSinalVital;
import br.com.tcc.monitoramento.model.SolicitacaoVinculo;
import br.com.tcc.monitoramento.repository.AlertaRepository;
import br.com.tcc.monitoramento.repository.CuidadorRepository;
import br.com.tcc.monitoramento.repository.LimiarSegurancaRepository;
import br.com.tcc.monitoramento.repository.PacienteRepository;
import br.com.tcc.monitoramento.repository.RegistroSinalVitalRepository;
import br.com.tcc.monitoramento.repository.SolicitacaoVinculoRepository;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyBoolean;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/**
 * Tres cenarios de seguranca do paciente cobrados na revisao do orientador
 * (25/11/2026):
 *
 * C1 - um segundo cuidador aceito nao pode substituir o primeiro em silencio;
 * C2 - dois limiares para o mesmo paciente e tipo nao podem coexistir, nem
 *      derrubar a avaliacao de uma medicao;
 * C3 - medicao de paciente sem limiar precisa gravar o estado explicito
 *      NAO_AVALIADO, em vez de ficar indistinguivel de uma medicao normal.
 */
class SegurancaPacienteTest {

    private static Cuidador cuidador(long id, String nome) {
        Cuidador cuidador = new Cuidador(nome, nome + "@example.invalid", "hash", 40, "+5511000000000");
        cuidador.setId(id);
        return cuidador;
    }

    private static Paciente paciente(long id) {
        Paciente paciente = new Paciente("Paciente sintetico", "paciente@example.invalid", "hash", 70, "+5511000000000");
        paciente.setId(id);
        return paciente;
    }

    private static LimiarSeguranca limiar(Long id, Paciente p, Cuidador c, double min, double max) {
        LimiarSeguranca limiar = new LimiarSeguranca(max, min, TipoSinalVital.GLICEMIA);
        limiar.setId(id);
        limiar.setPaciente(p);
        limiar.setCuidador(c);
        return limiar;
    }

    private static RegistroSinalVital registro(Paciente p, double valor) {
        RegistroSinalVital registro = new RegistroSinalVital();
        registro.setId(500L);
        registro.setPaciente(p);
        registro.setTipoSinalVital(TipoSinalVital.GLICEMIA);
        registro.setValorSinalVital(valor);
        registro.setHoraRegistro(LocalDateTime.now());
        return registro;
    }

    // ------------------------------------------------------------------
    // C1 - segundo cuidador substituindo o primeiro
    // ------------------------------------------------------------------

    private record VinculoFixture(SolicitacaoVinculoService service,
                                  SolicitacaoVinculoRepository solicitacoes,
                                  PacienteRepository pacientes) {
    }

    private VinculoFixture vinculo(SolicitacaoVinculo solicitacao) {
        SolicitacaoVinculoRepository solicitacoes = mock(SolicitacaoVinculoRepository.class);
        CuidadorRepository cuidadores = mock(CuidadorRepository.class);
        PacienteRepository pacientes = mock(PacienteRepository.class);
        when(solicitacoes.findById(solicitacao.getId())).thenReturn(Optional.of(solicitacao));
        return new VinculoFixture(
                new SolicitacaoVinculoService(solicitacoes, cuidadores, pacientes), solicitacoes, pacientes);
    }

    @Test
    void aceitarNaoSubstituiCuidadorAtivoEmSilencio() {
        Cuidador primeiro = cuidador(1L, "Primeiro");
        Cuidador segundo = cuidador(2L, "Segundo");
        Paciente paciente = paciente(10L);
        primeiro.adicionarPaciente(paciente);

        SolicitacaoVinculo solicitacao = new SolicitacaoVinculo(segundo, paciente);
        solicitacao.setId(99L);
        VinculoFixture fixture = vinculo(solicitacao);

        NegocioException erro = assertThrows(NegocioException.class, () -> fixture.service().aceitar(99L));

        assertTrue(erro.getMessage().toLowerCase().contains("cuidador"),
                "a mensagem deve explicar que ja existe um cuidador vinculado");
        assertSame(primeiro, paciente.getCuidador(), "o cuidador original nao pode perder o acesso");
        assertEquals(SolicitacaoVinculo.Status.PENDENTE, solicitacao.getStatus(),
                "a solicitacao recusada por regra deve continuar pendente");
        verify(fixture.pacientes(), never()).save(any());
    }

    @Test
    void aceitarVinculaQuandoPacienteNaoTemCuidador() {
        Cuidador unico = cuidador(1L, "Unico");
        Paciente paciente = paciente(10L);
        SolicitacaoVinculo solicitacao = new SolicitacaoVinculo(unico, paciente);
        solicitacao.setId(99L);
        VinculoFixture fixture = vinculo(solicitacao);

        assertDoesNotThrow(() -> fixture.service().aceitar(99L));

        assertSame(unico, paciente.getCuidador());
        assertEquals(SolicitacaoVinculo.Status.ACEITA, solicitacao.getStatus());
    }

    @Test
    void aceitarDoMesmoCuidadorJaVinculadoNaoFalha() {
        Cuidador atual = cuidador(1L, "Atual");
        Paciente paciente = paciente(10L);
        atual.adicionarPaciente(paciente);
        SolicitacaoVinculo solicitacao = new SolicitacaoVinculo(atual, paciente);
        solicitacao.setId(99L);
        VinculoFixture fixture = vinculo(solicitacao);

        assertDoesNotThrow(() -> fixture.service().aceitar(99L));

        assertSame(atual, paciente.getCuidador());
        assertEquals(SolicitacaoVinculo.Status.ACEITA, solicitacao.getStatus());
    }

    @Test
    void revogarPeloPacienteLiberaUmNovoVinculo() {
        Cuidador primeiro = cuidador(1L, "Primeiro");
        Cuidador segundo = cuidador(2L, "Segundo");
        Paciente paciente = paciente(10L);
        primeiro.adicionarPaciente(paciente);

        SolicitacaoVinculo solicitacao = new SolicitacaoVinculo(segundo, paciente);
        solicitacao.setId(99L);

        SolicitacaoVinculoRepository solicitacoes = mock(SolicitacaoVinculoRepository.class);
        CuidadorRepository cuidadores = mock(CuidadorRepository.class);
        PacienteRepository pacientes = mock(PacienteRepository.class);
        when(solicitacoes.findById(99L)).thenReturn(Optional.of(solicitacao));
        when(pacientes.findById(10L)).thenReturn(Optional.of(paciente));
        SolicitacaoVinculoService service = new SolicitacaoVinculoService(solicitacoes, cuidadores, pacientes);

        service.revogarCuidador(10L);
        assertNull(paciente.getCuidador(), "a revogacao explicita encerra o vinculo atual");

        assertDoesNotThrow(() -> service.aceitar(99L));
        assertSame(segundo, paciente.getCuidador());
    }

    // ------------------------------------------------------------------
    // C2 - dois limiares para o mesmo paciente e tipo
    // ------------------------------------------------------------------

    @Test
    void segundoLimiarDoMesmoTipoAtualizaOExistenteEmVezDeDuplicar() {
        Paciente paciente = paciente(10L);
        Cuidador cuidador = cuidador(1L, "Cuidador");
        LimiarSeguranca existente = limiar(7L, paciente, cuidador, 80, 130);

        LimiarSegurancaRepository limiares = mock(LimiarSegurancaRepository.class);
        when(limiares.findByPacienteIdAndTipoSinalVitalOrderByIdDesc(10L, TipoSinalVital.GLICEMIA))
                .thenReturn(List.of(existente));
        when(limiares.save(any(LimiarSeguranca.class))).thenAnswer(i -> i.getArgument(0));

        LimiarSegurancaService service = new LimiarSegurancaService(
                limiares, mock(PacienteRepository.class), mock(CuidadorRepository.class));

        LimiarSeguranca novo = limiar(null, paciente, cuidador, 70, 140);
        novo.setReferencia("SBD 2026, tabela 1");
        novo.setContexto("Ensaio sintetico");

        LimiarSeguranca salvo = service.salvar(novo);

        ArgumentCaptor<LimiarSeguranca> captor = ArgumentCaptor.forClass(LimiarSeguranca.class);
        verify(limiares, times(1)).save(captor.capture());
        assertEquals(7L, captor.getValue().getId(), "deve atualizar a linha existente, nao criar outra");
        assertEquals(70, salvo.getValorMin());
        assertEquals(140, salvo.getValorMax());
        assertEquals("SBD 2026, tabela 1", salvo.getReferencia());
    }

    @Test
    void limiaresDuplicadosNoBancoNaoDerrubamAAvaliacao() {
        Paciente paciente = paciente(10L);
        Cuidador cuidador = cuidador(1L, "Cuidador");
        paciente.setCuidador(cuidador);
        // Linha antiga (80-130) e linha mais recente (70-140) para o mesmo tipo.
        LimiarSeguranca antigo = limiar(7L, paciente, cuidador, 80, 130);
        LimiarSeguranca recente = limiar(9L, paciente, cuidador, 70, 140);

        LimiarSegurancaRepository limiares = mock(LimiarSegurancaRepository.class);
        AlertaRepository alertas = mock(AlertaRepository.class);
        RegistroSinalVitalRepository registros = mock(RegistroSinalVitalRepository.class);
        NotificacaoService notificacoes = mock(NotificacaoService.class);
        when(limiares.findByPacienteIdAndTipoSinalVitalOrderByIdDesc(10L, TipoSinalVital.GLICEMIA))
                .thenReturn(List.of(recente, antigo));
        when(registros.findByPacienteIdAndTipoSinalVitalAndHoraRegistroBetween(anyLong(), any(), any(), any()))
                .thenReturn(List.of());

        RegistroSinalVital registro = registro(paciente, 200);
        MotorRegrasService motor = new MotorRegrasService(limiares, alertas, registros, notificacoes);

        assertDoesNotThrow(() -> motor.analisarRegistro(registro));

        ArgumentCaptor<Alerta> alerta = ArgumentCaptor.forClass(Alerta.class);
        verify(alertas).save(alerta.capture());
        assertEquals(Gravidade.CRITICO, alerta.getValue().getGravidade(),
                "200 esta acima de 1,25 x 140, o limiar mais recente");
        assertEquals(StatusAvaliacao.AVALIADO, registro.getStatusAvaliacao());
    }

    // ------------------------------------------------------------------
    // C3 - paciente sem limiar configurado
    // ------------------------------------------------------------------

    @Test
    void medicaoSemLimiarGravaEstadoNaoAvaliado() {
        Paciente paciente = paciente(10L);
        LimiarSegurancaRepository limiares = mock(LimiarSegurancaRepository.class);
        AlertaRepository alertas = mock(AlertaRepository.class);
        RegistroSinalVitalRepository registros = mock(RegistroSinalVitalRepository.class);
        NotificacaoService notificacoes = mock(NotificacaoService.class);
        when(limiares.findByPacienteIdAndTipoSinalVitalOrderByIdDesc(10L, TipoSinalVital.GLICEMIA))
                .thenReturn(List.of());
        when(registros.save(any(RegistroSinalVital.class))).thenAnswer(i -> i.getArgument(0));

        RegistroSinalVital registro = registro(paciente, 400);
        new MotorRegrasService(limiares, alertas, registros, notificacoes).analisarRegistro(registro);

        assertEquals(StatusAvaliacao.NAO_AVALIADO, registro.getStatusAvaliacao(),
                "sem limiar o registro nao pode ficar indistinguivel de uma medicao avaliada");
        verify(alertas, never()).save(any());
        verify(notificacoes, never()).notificarCuidador(any(), any(), any(), anyBoolean());
    }

    @Test
    void registroJaAvaliadoVoltaANaoAvaliadoQuandoOLimiarDeixaDeExistir() {
        Paciente paciente = paciente(10L);
        LimiarSegurancaRepository limiares = mock(LimiarSegurancaRepository.class);
        RegistroSinalVitalRepository registros = mock(RegistroSinalVitalRepository.class);
        when(limiares.findByPacienteIdAndTipoSinalVitalOrderByIdDesc(10L, TipoSinalVital.GLICEMIA))
                .thenReturn(List.of());
        when(registros.save(any(RegistroSinalVital.class))).thenAnswer(i -> i.getArgument(0));

        RegistroSinalVital registro = registro(paciente, 400);
        registro.setStatusAvaliacao(StatusAvaliacao.AVALIADO);

        new MotorRegrasService(limiares, mock(AlertaRepository.class), registros, mock(NotificacaoService.class))
                .analisarRegistro(registro);

        assertEquals(StatusAvaliacao.NAO_AVALIADO, registro.getStatusAvaliacao());
        verify(registros).save(registro);
    }

    @Test
    void medicaoDentroDaFaixaGravaEstadoAvaliado() {
        Paciente paciente = paciente(10L);
        Cuidador cuidador = cuidador(1L, "Cuidador");
        paciente.setCuidador(cuidador);
        LimiarSegurancaRepository limiares = mock(LimiarSegurancaRepository.class);
        AlertaRepository alertas = mock(AlertaRepository.class);
        RegistroSinalVitalRepository registros = mock(RegistroSinalVitalRepository.class);
        when(limiares.findByPacienteIdAndTipoSinalVitalOrderByIdDesc(10L, TipoSinalVital.GLICEMIA))
                .thenReturn(List.of(limiar(7L, paciente, cuidador, 80, 130)));
        when(registros.save(any(RegistroSinalVital.class))).thenAnswer(i -> i.getArgument(0));

        RegistroSinalVital registro = registro(paciente, 100);
        new MotorRegrasService(limiares, alertas, registros, mock(NotificacaoService.class))
                .analisarRegistro(registro);

        assertEquals(StatusAvaliacao.AVALIADO, registro.getStatusAvaliacao());
        verify(alertas, never()).save(any());
    }

    @Test
    void registroNovoNasceNaoAvaliado() {
        RegistroSinalVital registro = new RegistroSinalVital();
        assertNotNull(registro.getStatusAvaliacao());
        assertEquals(StatusAvaliacao.NAO_AVALIADO, registro.getStatusAvaliacao());
    }

    // ------------------------------------------------------------------
    // C4 - depois da revogacao, o cuidador que perdeu o vinculo nao pode
    //      continuar recebendo aviso de alerta do paciente. O limiar guarda
    //      quem o configurou, e esse campo nao pode servir de atalho para
    //      notificar quem nao tem mais acesso.
    // ------------------------------------------------------------------

    @Test
    void alertaNaoNotificaCuidadorRevogado() {
        Paciente paciente = paciente(10L);
        Cuidador revogado = cuidador(1L, "Revogado");
        paciente.setCuidador(null);

        LimiarSegurancaRepository limiares = mock(LimiarSegurancaRepository.class);
        AlertaRepository alertas = mock(AlertaRepository.class);
        RegistroSinalVitalRepository registros = mock(RegistroSinalVitalRepository.class);
        NotificacaoService notificacoes = mock(NotificacaoService.class);
        when(limiares.findByPacienteIdAndTipoSinalVitalOrderByIdDesc(10L, TipoSinalVital.GLICEMIA))
                .thenReturn(List.of(limiar(7L, paciente, revogado, 80, 130)));
        when(registros.save(any(RegistroSinalVital.class))).thenAnswer(i -> i.getArgument(0));

        RegistroSinalVital registro = registro(paciente, 200);
        new MotorRegrasService(limiares, alertas, registros, notificacoes).analisarRegistro(registro);

        verify(alertas).save(any());
        assertEquals(StatusAvaliacao.AVALIADO, registro.getStatusAvaliacao(),
                "o alerta continua sendo gravado para o paciente ver no proprio historico");
        verify(notificacoes, never()).notificarCuidador(any(), any(), any(), anyBoolean());
    }

    @Test
    void alertaNotificaOCuidadorVinculadoNoMomentoDaAvaliacao() {
        Paciente paciente = paciente(10L);
        Cuidador antigo = cuidador(1L, "Antigo");
        Cuidador atual = cuidador(2L, "Atual");
        paciente.setCuidador(atual);

        LimiarSegurancaRepository limiares = mock(LimiarSegurancaRepository.class);
        RegistroSinalVitalRepository registros = mock(RegistroSinalVitalRepository.class);
        NotificacaoService notificacoes = mock(NotificacaoService.class);
        when(limiares.findByPacienteIdAndTipoSinalVitalOrderByIdDesc(10L, TipoSinalVital.GLICEMIA))
                .thenReturn(List.of(limiar(7L, paciente, antigo, 80, 130)));
        when(registros.save(any(RegistroSinalVital.class))).thenAnswer(i -> i.getArgument(0));

        new MotorRegrasService(limiares, mock(AlertaRepository.class), registros, notificacoes)
                .analisarRegistro(registro(paciente, 200));

        ArgumentCaptor<Cuidador> destino = ArgumentCaptor.forClass(Cuidador.class);
        verify(notificacoes).notificarCuidador(destino.capture(), any(), any(), anyBoolean());
        assertSame(atual, destino.getValue(),
                "o aviso vai para o cuidador vinculado, nao para quem configurou o limiar");
    }
}
