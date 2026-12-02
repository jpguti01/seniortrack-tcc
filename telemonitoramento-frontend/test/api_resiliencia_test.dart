import 'dart:async';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:telemonitoramento_app/services/api_client.dart';
import 'package:telemonitoramento_app/services/api_exception.dart';

void main() {
  test('RNF07: conexao recusada nao confirma e nao reenvia a escrita',
      () async {
    var envios = 0;
    final api = ApiClient.paraTeste(cliente: MockClient((_) async {
      envios++;
      throw http.ClientException('conexao recusada');
    }));
    await expectLater(
        api.post('/registrosinalvital', corpo: {'valorSinalVital': 70}),
        throwsA(isA<ApiException>().having(
            (e) => e.mensagem, 'mensagem', contains('Falha de conexão'))));
    expect(envios, 1);
  });
  test('RNF07: timeout avisa confirmacao incerta e nao reenvia', () async {
    var envios = 0;
    final api = ApiClient.paraTeste(
        limite: const Duration(milliseconds: 20),
        cliente: MockClient((_) {
          envios++;
          return Completer<http.Response>().future;
        }));
    await expectLater(
        api.post('/registrosinalvital'),
        throwsA(isA<ApiException>()
            .having((e) => e.mensagem, 'mensagem', contains('histórico'))));
    expect(envios, 1);
  });
  test('RNF07: retorno da conexao permite consulta posterior', () async {
    var disponivel = false;
    final api = ApiClient.paraTeste(cliente: MockClient((_) async {
      if (!disponivel) throw http.ClientException('offline');
      return http.Response('[]', 200);
    }));
    await expectLater(api.get('/registrosinalvital/paciente/1'),
        throwsA(isA<ApiException>()));
    disponivel = true;
    expect(await api.get('/registrosinalvital/paciente/1'), isEmpty);
  });
  test('RNF07: transporte real com servidor local indisponivel', () async {
    final socket = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
    final porta = socket.port;
    await socket.close();
    final client = http.Client();
    try {
      await expectLater(
          client
              .get(Uri.parse('http://127.0.0.1:$porta/'))
              .timeout(const Duration(seconds: 3)),
          throwsA(isA<http.ClientException>()));
    } finally {
      client.close();
    }
  });
}
