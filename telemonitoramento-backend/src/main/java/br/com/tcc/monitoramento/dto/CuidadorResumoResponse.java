package br.com.tcc.monitoramento.dto;

import br.com.tcc.monitoramento.model.Cuidador;

/** Consulta do proprio cadastro; exclui telefone, token FCM e credenciais. */
public record CuidadorResumoResponse(Long id, String nome, String email) {
    public CuidadorResumoResponse(Cuidador cuidador) {
        this(cuidador.getId(), cuidador.getNome(), cuidador.getEmail());
    }
}
