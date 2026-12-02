package br.com.tcc.monitoramento.repository;

import br.com.tcc.monitoramento.model.LimiarSeguranca;
import br.com.tcc.monitoramento.model.RegistroSinalVital.TipoSinalVital;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface LimiarSegurancaRepository extends JpaRepository<LimiarSeguranca, Long> {

    // Usado pelo MotorRegrasService para buscar o limiar vigente de um tipo de
    // sinal (RF09, UC-03). Devolve lista ordenada do mais recente para o mais
    // antigo de proposito: uma consulta que devolvesse Optional lancaria
    // NonUniqueResultException se houvesse duas linhas para o mesmo par
    // paciente/tipo, e a medicao ficaria gravada sem nunca ser avaliada.
    List<LimiarSeguranca> findByPacienteIdAndTipoSinalVitalOrderByIdDesc(Long pacienteId, TipoSinalVital tipoSinalVital);

    // RF10: lista os limiares configurados de um paciente.
    List<LimiarSeguranca> findByPacienteId(Long pacienteId);
}
