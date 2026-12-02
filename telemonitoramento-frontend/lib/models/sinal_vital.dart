import 'tipo_sinal_vital.dart';

/// Espelha RegistroSinalVital do backend.
class SinalVital {
  final int id;
  final TipoSinalVital tipo;
  final double valor;
  final DateTime horaRegistro;

  /// Espelha RegistroSinalVital.StatusAvaliacao do backend (RNF11). Falso
  /// quando a medição nunca foi comparada com um limiar, porque o cuidador
  /// ainda não configurou a faixa daquele tipo. Sem esta distinção, uma
  /// medição não avaliada aparece igual a uma medição dentro da faixa.
  /// Respostas antigas, sem o campo, são tratadas como não avaliadas.
  final bool avaliado;

  SinalVital({
    required this.id,
    required this.tipo,
    required this.valor,
    required this.horaRegistro,
    this.avaliado = false,
  });

  factory SinalVital.fromJson(Map<String, dynamic> json) {
    return SinalVital(
      id: json['id'] as int,
      tipo: TipoSinalVital.fromApi(json['tipoSinalVital'] as String),
      valor: (json['valorSinalVital'] as num).toDouble(),
      horaRegistro: DateTime.parse(json['horaRegistro'] as String),
      avaliado: json['statusAvaliacao'] == 'AVALIADO',
    );
  }
}
