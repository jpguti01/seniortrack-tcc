import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:telemonitoramento_app/models/sinal_vital.dart';
import 'package:telemonitoramento_app/widgets/sinal_vital_card.dart';

/// RNF11 (segurança clínica): uma medição sem limiar configurado nunca foi
/// comparada com faixa nenhuma e não pode aparecer igual a uma medição dentro
/// da faixa. O backend grava RegistroSinalVital.statusAvaliacao; aqui se
/// verifica a leitura do campo e o aviso correspondente na lista.
void main() {
  Map<String, dynamic> corpo(String? status) => {
        'id': 1,
        'tipoSinalVital': 'GLICEMIA',
        'valorSinalVital': 400,
        'horaRegistro': '2026-12-02T10:00:00',
        if (status != null) 'statusAvaliacao': status,
      };

  group('SinalVital.fromJson', () {
    test('lê AVALIADO como avaliado', () {
      expect(SinalVital.fromJson(corpo('AVALIADO')).avaliado, isTrue);
    });

    test('lê NAO_AVALIADO como não avaliado', () {
      expect(SinalVital.fromJson(corpo('NAO_AVALIADO')).avaliado, isFalse);
    });

    test('resposta antiga sem o campo é tratada como não avaliada', () {
      expect(SinalVital.fromJson(corpo(null)).avaliado, isFalse);
    });
  });

  group('SinalVitalCard', () {
    Future<void> montar(WidgetTester tester, SinalVital sinal) =>
        tester.pumpWidget(MaterialApp(
          home: Scaffold(body: SinalVitalCard(sinal: sinal)),
        ));

    testWidgets('avisa quando a medição não foi avaliada', (tester) async {
      await montar(tester, SinalVital.fromJson(corpo('NAO_AVALIADO')));
      expect(find.textContaining('Não avaliada'), findsOneWidget);
    });

    testWidgets('não exibe o aviso quando a medição foi avaliada',
        (tester) async {
      await montar(tester, SinalVital.fromJson(corpo('AVALIADO')));
      expect(find.textContaining('Não avaliada'), findsNothing);
    });
  });
}
