package br.com.tcc.monitoramento.service;

import br.com.tcc.monitoramento.controller.CuidadorController;
import br.com.tcc.monitoramento.model.Cuidador;
import br.com.tcc.monitoramento.security.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.test.util.ReflectionTestUtils;
import java.net.InetSocketAddress;
import java.util.List;
import java.util.concurrent.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class SegurancaRevisaoTest {
    private UsuarioAutenticado usuario(long id, TipoUsuario tipo) {
        return new UsuarioAutenticado(id, "sintetico@example.invalid", "hash", tipo);
    }
    private CuidadorController controller(CuidadorService service) {
        return new CuidadorController(service, null, null, null, null, null, null);
    }
    @Test void consultaCadastralNegaPacienteEOutroCuidador() {
        var service = mock(CuidadorService.class);
        var c = controller(service);
        assertThrows(AccessDeniedException.class, () -> c.listar(usuario(1, TipoUsuario.PACIENTE)));
        assertThrows(AccessDeniedException.class, () -> c.buscarPorId(2L, usuario(1, TipoUsuario.CUIDADOR)));
        verifyNoInteractions(service);
    }
    @Test void consultaPropriaMinimizaDados() throws Exception {
        var service = mock(CuidadorService.class);
        Cuidador cuidador = new Cuidador("Sintetico", "teste@example.invalid", "segredo", 40, "telefone-privado");
        cuidador.setId(1L); cuidador.setTokenFcm("token-privado");
        when(service.buscarPorId(1L)).thenReturn(cuidador);
        var c = controller(service);
        assertEquals(1, c.listar(usuario(1, TipoUsuario.CUIDADOR)).getBody().size());
        String json = new ObjectMapper().writeValueAsString(c.buscarPorId(1L, usuario(1, TipoUsuario.CUIDADOR)).getBody());
        assertFalse(json.contains("telefone")); assertFalse(json.contains("token")); assertFalse(json.contains("senha"));
        verify(service, never()).listar();
    }
    @Test void corsSomenteOrigensExplicitas() {
        var config = new SecurityConfig(mock(JwtAuthenticationFilter.class));
        ReflectionTestUtils.setField(config, "allowedOrigins", "https://app.example.invalid,http://localhost:5050");
        var cors = config.corsConfigurationSource().getCorsConfiguration(new MockHttpServletRequest("GET", "/pacientes"));
        assertNotNull(cors.checkOrigin("https://app.example.invalid"));
        assertNull(cors.checkOrigin("https://evil.example.invalid"));
        assertNull(cors.checkOrigin("http://localhost:5051"));
        assertNull(cors.checkOrigin("null"));
    }
    @Test void corsRecusaCuringaNaConfiguracao() {
        var config = new SecurityConfig(mock(JwtAuthenticationFilter.class));
        ReflectionTestUtils.setField(config, "allowedOrigins", "*");
        assertThrows(IllegalArgumentException.class, config::corsConfigurationSource);
    }
    @Test void todosEventosSaemComMensagemGenerica() throws Exception {
        var canal = mock(CanalNotificacaoExterno.class);
        when(canal.ativo()).thenReturn(true);
        var service = new NotificacaoService(List.of(canal));
        var cuidador = new Cuidador(); cuidador.setTelefone("destinatario");
        service.notificarCuidador(cuidador, "SOS paciente identificado", "Glicemia 250 paciente Maria", true);
        verify(canal, timeout(2000)).enviar("destinatario", NotificacaoService.TITULO_PUBLICO, NotificacaoService.MENSAGEM_PUBLICA);
    }
    @Test void webhookNaoEnviaTelefoneOuDadosClinicos() throws Exception {
        var payload = new CompletableFuture<String>();
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/", exchange -> {
            payload.complete(new String(exchange.getRequestBody().readAllBytes(), java.nio.charset.StandardCharsets.UTF_8));
            exchange.sendResponseHeaders(204, -1); exchange.close();
        });
        server.start();
        try {
            var canal = new WebhookNotificacaoCanal("http://127.0.0.1:" + server.getAddress().getPort(), "", new ObjectMapper());
            canal.enviar("telefone-privado", NotificacaoService.TITULO_PUBLICO, NotificacaoService.MENSAGEM_PUBLICA);
            String json = payload.get(2, TimeUnit.SECONDS);
            assertFalse(json.contains("telefone")); assertFalse(json.contains("privado"));
            assertFalse(json.contains("glicemia")); assertTrue(json.contains("SeniorTrack"));
        } finally { server.stop(0); }
    }
    @Test void falhaDoCanalNaoPropagaEOutroCanalContinua() throws Exception {
        var falho = mock(CanalNotificacaoExterno.class); var outro = mock(CanalNotificacaoExterno.class);
        when(falho.ativo()).thenReturn(true); when(outro.ativo()).thenReturn(true);
        doThrow(new java.io.IOException("simulada")).when(falho).enviar(any(), any(), any());
        var cuidador = new Cuidador(); cuidador.setTelefone("sintetico");
        assertDoesNotThrow(() -> new NotificacaoService(List.of(falho, outro)).notificarCuidador(cuidador, "SOS", "dado", true));
        verify(outro, timeout(2000)).enviar(any(), eq(NotificacaoService.TITULO_PUBLICO), eq(NotificacaoService.MENSAGEM_PUBLICA));
    }
}
