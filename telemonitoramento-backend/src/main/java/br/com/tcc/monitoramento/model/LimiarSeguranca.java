package br.com.tcc.monitoramento.model;

import jakarta.persistence.*;

// RF08: um unico intervalo vigente por paciente e tipo de sinal. A restricao
// de unicidade no banco e' a ultima barreira: sem ela, duas linhas para o mesmo
// par derrubam a avaliacao da medicao no MotorRegrasService.
@Entity
@Table(name = "tb_limiar_seguranca",
        uniqueConstraints = @UniqueConstraint(name = "uk_limiar_paciente_tipo",
                columnNames = {"paciente_id", "tipo_sinal_vital"}))
public class LimiarSeguranca {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Enumerated(EnumType.STRING)
    private RegistroSinalVital.TipoSinalVital tipoSinalVital;
    private double valorMax;
    private double valorMin;

    @Column(length = 1000)
    private String referencia;
    @Column(length = 1000)
    private String contexto;
    private java.time.LocalDateTime atualizadoEm;
    @Version
    private Long versao;

    public String getReferencia() { return referencia; }
    public void setReferencia(String referencia) { this.referencia = referencia; }
    public String getContexto() { return contexto; }
    public void setContexto(String contexto) { this.contexto = contexto; }
    public java.time.LocalDateTime getAtualizadoEm() { return atualizadoEm; }
    public Long getVersao() { return versao; }
    @PrePersist @PreUpdate
    void atualizarHorario() { atualizadoEm = java.time.LocalDateTime.now(); }

    @ManyToOne
    @JoinColumn(name = "paciente_id") // Cria a FK para Paciente
    private Paciente paciente;

    @ManyToOne
    @JoinColumn(name = "cuidador_id") // Cria a FK para Cuidador
    private Cuidador cuidador;


    public LimiarSeguranca() {}


 public LimiarSeguranca(double valorMax, double valorMin,  RegistroSinalVital.TipoSinalVital tipoSinalVital) {
     this.valorMax = valorMax;
     this.valorMin = valorMin;
     this.tipoSinalVital = tipoSinalVital;

 }


 //metodos

    public void setValorMax(double valorMax){
        this.valorMax = valorMax;
    }

    public void setValorMin(double valorMin){
        this.valorMin = valorMin;
    }


    public RegistroSinalVital.TipoSinalVital getTipoSinalVital() {
     return tipoSinalVital;
    }
    public double getValorMax() {
        return valorMax;
    }
    public double getValorMin() {
     return valorMin;
    }

    public void setPaciente(Paciente paciente){
        this.paciente = paciente;
 }

    public Paciente getPaciente() {
     return paciente;
    }

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public void setTipoSinalVital(RegistroSinalVital.TipoSinalVital tipoSinalVital) {
        this.tipoSinalVital = tipoSinalVital;
    }

    public Cuidador getCuidador() {
        return cuidador;
    }

    public void setCuidador(Cuidador cuidador) {
        this.cuidador = cuidador;
    }
}
