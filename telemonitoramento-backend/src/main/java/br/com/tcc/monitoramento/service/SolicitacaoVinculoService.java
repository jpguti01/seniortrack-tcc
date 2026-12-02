package br.com.tcc.monitoramento.service;

import br.com.tcc.monitoramento.model.Cuidador;
import br.com.tcc.monitoramento.model.Paciente;
import br.com.tcc.monitoramento.model.SolicitacaoVinculo;
import br.com.tcc.monitoramento.model.SolicitacaoVinculo.Status;
import br.com.tcc.monitoramento.repository.CuidadorRepository;
import br.com.tcc.monitoramento.repository.PacienteRepository;
import br.com.tcc.monitoramento.repository.SolicitacaoVinculoRepository;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Optional;

/**
 * RF05: um cuidador SOLICITA o vínculo por e-mail; o vínculo só é efetivado
 * quando o próprio paciente aceita. Isto evita que qualquer pessoa que saiba
 * o e-mail de um paciente ganhe acesso ao histórico de saúde dele sem
 * consentimento.
 */
@Service
public class SolicitacaoVinculoService {

    private final SolicitacaoVinculoRepository solicitacaoRepository;
    private final CuidadorRepository cuidadorRepository;
    private final PacienteRepository pacienteRepository;

    public SolicitacaoVinculoService(SolicitacaoVinculoRepository solicitacaoRepository,
                                      CuidadorRepository cuidadorRepository,
                                      PacienteRepository pacienteRepository) {
        this.solicitacaoRepository = solicitacaoRepository;
        this.cuidadorRepository = cuidadorRepository;
        this.pacienteRepository = pacienteRepository;
    }

    // Sempre silenciosa: nao revela se o e-mail pertence a um paciente
    // cadastrado (evita enumeracao). So cria a solicitacao pendente quando ha
    // correspondencia e ainda nao existe um pedido pendente igual.
    public void solicitar(Long cuidadorId, String emailPaciente) {
        Optional<Paciente> pacienteOpt = pacienteRepository.findByEmail(emailPaciente);
        if (pacienteOpt.isEmpty()) {
            return;
        }
        Paciente paciente = pacienteOpt.get();

        if (solicitacaoRepository.existsByCuidador_IdAndPaciente_IdAndStatus(cuidadorId, paciente.getId(), Status.PENDENTE)) {
            return;
        }

        Cuidador cuidador = cuidadorRepository.findById(cuidadorId)
                .orElseThrow(() -> new NegocioException("Cuidador não encontrado."));

        solicitacaoRepository.save(new SolicitacaoVinculo(cuidador, paciente));
    }

    public List<SolicitacaoVinculo> listarPendentes(Long pacienteId) {
        return solicitacaoRepository.findByPaciente_IdAndStatusOrderByCriadoEmDesc(pacienteId, Status.PENDENTE);
    }

    // So o proprio paciente da solicitacao pode aceitar - a checagem de posse
    // fica no controller (AutorizacaoService), aqui so a regra de negocio.
    //
    // RF05/RNF11: aceitar NAO pode trocar o cuidador vigente em silencio. Antes
    // desta regra, o aceite de um segundo cuidador reatribuia o paciente e o
    // cuidador anterior perdia o acesso ao historico e aos alertas sem nenhum
    // aviso - ninguem passava a acompanhar aquele paciente de fato. A troca
    // agora e' um ato deliberado em dois passos: o paciente revoga o vinculo
    // atual (revogarCuidador) e so entao aceita a nova solicitacao. O mesmo
    // criterio ja valia para o convite (ConviteCuidadorService.aceitar).
    public void aceitar(Long solicitacaoId) {
        SolicitacaoVinculo solicitacao = buscarPendente(solicitacaoId);
        Cuidador cuidador = solicitacao.getCuidador();
        Paciente paciente = solicitacao.getPaciente();

        Cuidador atual = paciente.getCuidador();
        if (atual != null && !atual.getId().equals(cuidador.getId())) {
            throw new NegocioException("Este paciente já tem um cuidador vinculado. "
                    + "Encerre o vínculo atual antes de aceitar outro cuidador.");
        }

        cuidador.adicionarPaciente(paciente);
        pacienteRepository.save(paciente);
        solicitacao.setStatus(Status.ACEITA);
        solicitacaoRepository.save(solicitacao);
    }

    // RF05: encerramento do vinculo pelo proprio paciente. E' o passo explicito
    // que habilita a troca de cuidador; a posse e' conferida no controller.
    public void revogarCuidador(Long pacienteId) {
        Paciente paciente = pacienteRepository.findById(pacienteId)
                .orElseThrow(() -> new NegocioException("Paciente não encontrado."));
        if (paciente.getCuidador() == null) {
            throw new NegocioException("Este paciente não tem cuidador vinculado.");
        }
        paciente.setCuidador(null);
        pacienteRepository.save(paciente);
    }

    public void recusar(Long solicitacaoId) {
        SolicitacaoVinculo solicitacao = buscarPendente(solicitacaoId);
        solicitacao.setStatus(Status.RECUSADA);
        solicitacaoRepository.save(solicitacao);
    }

    private SolicitacaoVinculo buscarPendente(Long id) {
        SolicitacaoVinculo solicitacao = solicitacaoRepository.findById(id)
                .orElseThrow(() -> new NegocioException("Solicitação não encontrada."));
        if (solicitacao.getStatus() != Status.PENDENTE) {
            throw new NegocioException("Esta solicitação já foi respondida.");
        }
        return solicitacao;
    }

    public SolicitacaoVinculo buscarPorId(Long id) {
        return solicitacaoRepository.findById(id)
                .orElseThrow(() -> new NegocioException("Solicitação não encontrada."));
    }
}
