"""Ensaio de seguranca do paciente e tempo do alerta (RNF03).

Responde aos tres casos cobrados pelo orientador em 25/11/2026:
  C1  segundo cuidador substituindo o primeiro;
  C2  dois limiares para o mesmo paciente e tipo;
  C3  paciente sem limiar configurado.
E mede o tempo do alerta no cenario "Limiares e alertas" com N repeticoes
(padrao 40), reportando mediana e percentil 95 contra a meta de 2 s do RNF03.

Uso: python -X utf8 docs/revisao-dezembro/ensaio_seguranca.py --rotulo antes
Somente localhost:8082 e banco sintetico dedicado. Nao grava tokens ou senhas.
"""
import argparse
import csv
import json
import math
import platform
import secrets
import time
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = 'http://127.0.0.1:8082'
OUT = Path(__file__).resolve().parent / 'evidencias'
OUT.mkdir(parents=True, exist_ok=True)
RUN = datetime.now().astimezone().isoformat()
SUFIXO = secrets.token_hex(5)
SENHA = secrets.token_urlsafe(18)
META_RNF03_MS = 2000


class Falha(AssertionError):
    pass


def api(method, path, body=None, session=None, extra=None):
    """Devolve (status, corpo, ms). Nunca levanta por status HTTP."""
    headers = {'Content-Type': 'application/json', **(extra or {})}
    if session:
        headers['Authorization'] = 'Bearer ' + session['token']
    req = Request(BASE + path, method=method, headers=headers,
                  data=None if body is None else json.dumps(body).encode())
    inicio = time.perf_counter()
    try:
        with urlopen(req, timeout=15) as r:
            code, raw = r.status, r.read()
    except HTTPError as e:
        code, raw = e.code, e.read()
    except URLError as e:
        raise Falha(f'{method} {path}: servidor inacessivel ({e.reason})') from e
    ms = (time.perf_counter() - inicio) * 1000
    try:
        corpo = json.loads(raw) if raw else None
    except json.JSONDecodeError:
        corpo = raw.decode('utf-8', 'replace') if raw else None
    return code, corpo, ms


def exigir(condicao, mensagem):
    if not condicao:
        raise Falha(mensagem)


def conta(tipo, rotulo):
    email = f'seg-{tipo}-{rotulo}-{SUFIXO}@example.invalid'
    code, corpo, _ = api('POST', '/auth/cadastro/' + tipo,
                         dict(nome=f'{tipo} {rotulo}', idade=70 if tipo == 'paciente' else 40,
                              email=email, senha=SENHA, telefone='+5511000000000'))
    exigir(code == 201, f'cadastro de {tipo} {rotulo} devolveu {code}: {corpo!r}')
    corpo['email'] = email
    return corpo


def vincular(paciente, cuidador):
    """Fluxo completo de vinculo. Devolve o status HTTP do aceite."""
    code, corpo, _ = api('POST', '/cuidador/pacientes/vincular', {'emailPaciente': paciente['email']}, cuidador)
    exigir(code == 202, f'solicitacao de vinculo devolveu {code}: {corpo!r}')
    code, pendentes, _ = api('GET', '/pacientes/solicitacoes-vinculo', session=paciente)
    exigir(code == 200, f'consulta de pendentes devolveu {code}')
    pedido = next((x for x in pendentes if x['cuidadorId'] == cuidador['id']), None)
    exigir(pedido is not None, 'a solicitacao criada nao aparece entre as pendentes')
    code, corpo, _ = api('PUT', f'/pacientes/solicitacoes-vinculo/{pedido["id"]}/aceitar', session=paciente)
    return code, corpo


def tem_acesso(cuidador, paciente):
    code, _, _ = api('GET', f'/pacientes/{paciente["id"]}', session=cuidador)
    return code == 200


def limiar(paciente, cuidador, tipo, minimo, maximo, referencia, contexto='Ensaio sintetico de revisao'):
    return api('POST', '/limiarseguranca', dict(paciente={'id': paciente['id']}, tipoSinalVital=tipo,
               valorMin=minimo, valorMax=maximo, referencia=referencia, contexto=contexto), cuidador)


def registrar(paciente, tipo, valor):
    return api('POST', '/registrosinalvital', dict(tipoSinalVital=tipo, valorSinalVital=valor), paciente)


# ----------------------------------------------------------------------
# C1 - segundo cuidador substituindo o primeiro
# ----------------------------------------------------------------------
def caso1():
    obs = {}
    paciente = conta('paciente', 'c1')
    primeiro = conta('cuidador', 'c1a')
    segundo = conta('cuidador', 'c1b')

    code, _ = vincular(paciente, primeiro)
    exigir(code == 204, f'o primeiro aceite devolveu {code}')
    exigir(tem_acesso(primeiro, paciente), 'o primeiro cuidador deveria ter acesso apos o aceite')

    code, corpo = vincular(paciente, segundo)
    obs['status_aceite_segundo_cuidador'] = code
    obs['mensagem'] = corpo.get('erro') if isinstance(corpo, dict) else corpo
    obs['primeiro_mantem_acesso'] = tem_acesso(primeiro, paciente)
    obs['segundo_tem_acesso'] = tem_acesso(segundo, paciente)

    # Caminho explicito: o paciente revoga e so entao o segundo pode ser aceito.
    code, corpo, _ = api('DELETE', f'/pacientes/{paciente["id"]}/cuidador', session=paciente)
    obs['status_revogacao_pelo_paciente'] = code
    obs['primeiro_apos_revogacao'] = tem_acesso(primeiro, paciente)
    if code == 204:
        code, _ = vincular(paciente, segundo)
        obs['status_aceite_apos_revogacao'] = code
        obs['segundo_apos_revogacao'] = tem_acesso(segundo, paciente)

    conforme = (obs['status_aceite_segundo_cuidador'] == 400
                and obs['primeiro_mantem_acesso'] is True
                and obs['segundo_tem_acesso'] is False
                and obs.get('status_revogacao_pelo_paciente') == 204
                and obs.get('status_aceite_apos_revogacao') == 204
                and obs.get('segundo_apos_revogacao') is True)
    return conforme, obs


# ----------------------------------------------------------------------
# C2 - dois limiares para o mesmo paciente e tipo
# ----------------------------------------------------------------------
def caso2():
    obs = {}
    paciente = conta('paciente', 'c2')
    cuidador = conta('cuidador', 'c2')
    code, _ = vincular(paciente, cuidador)
    exigir(code == 204, f'aceite do vinculo devolveu {code}')

    code, _, _ = limiar(paciente, cuidador, 'GLICEMIA', 80, 130,
                        'SBD 2026, Metas de controle glicemico, tabela 1')
    obs['status_primeiro_limiar'] = code
    code, corpo, _ = limiar(paciente, cuidador, 'GLICEMIA', 70, 140,
                            'SBD 2026, Metas de controle glicemico, tabela 1 (revisto)')
    obs['status_segundo_limiar'] = code

    code, lista, _ = api('GET', f'/limiarseguranca/paciente/{paciente["id"]}', session=cuidador)
    glicemia = [x for x in lista or [] if x['tipoSinalVital'] == 'GLICEMIA']
    obs['limiares_persistidos_para_o_tipo'] = len(glicemia)
    obs['faixa_vigente'] = [[x['valorMin'], x['valorMax']] for x in glicemia]

    code, corpo, _ = registrar(paciente, 'GLICEMIA', 200)
    obs['status_registro_fora_da_faixa'] = code
    obs['status_avaliacao_do_registro'] = (corpo or {}).get('statusAvaliacao') if isinstance(corpo, dict) else None
    registro_id = (corpo or {}).get('id') if isinstance(corpo, dict) else None

    code, alertas, _ = api('GET', f'/alertas/paciente/{paciente["id"]}', session=cuidador)
    meus = [a for a in alertas or [] if a['registroSinalVital']['id'] == registro_id]
    obs['alertas_gerados'] = len(meus)
    obs['gravidade'] = meus[0]['gravidade'] if meus else None

    # Falha silenciosa: a medicao pode ficar gravada mesmo quando a resposta e'
    # de erro e nenhum alerta foi gerado. O cuidador nao fica sabendo.
    code, hist, _ = api('GET', f'/registrosinalvital/paciente/{paciente["id"]}', session=paciente)
    gravados = [r for r in hist or [] if r['valorSinalVital'] == 200]
    obs['medicao_gravada_no_historico'] = len(gravados) > 0
    obs['medicao_gravada_sem_alerta'] = bool(gravados) and not meus

    conforme = (obs['limiares_persistidos_para_o_tipo'] == 1
                and obs['status_registro_fora_da_faixa'] == 201
                and obs['alertas_gerados'] == 1
                and obs['gravidade'] == 'CRITICO')
    return conforme, obs


# ----------------------------------------------------------------------
# C3 - paciente sem limiar configurado
# ----------------------------------------------------------------------
def caso3():
    obs = {}
    paciente = conta('paciente', 'c3')
    cuidador = conta('cuidador', 'c3')
    code, _ = vincular(paciente, cuidador)
    exigir(code == 204, f'aceite do vinculo devolveu {code}')

    code, corpo, _ = registrar(paciente, 'GLICEMIA', 400)
    obs['status_registro'] = code
    obs['status_avaliacao_na_resposta'] = (corpo or {}).get('statusAvaliacao') if isinstance(corpo, dict) else None
    registro_id = (corpo or {}).get('id') if isinstance(corpo, dict) else None

    code, hist, _ = api('GET', f'/registrosinalvital/paciente/{paciente["id"]}', session=cuidador)
    registro = next((r for r in hist or [] if r['id'] == registro_id), None)
    obs['status_avaliacao_no_historico'] = (registro or {}).get('statusAvaliacao')

    code, alertas, _ = api('GET', f'/alertas/paciente/{paciente["id"]}', session=cuidador)
    obs['alertas_gerados'] = len(alertas or [])

    # Depois de configurar o limiar, uma nova medicao precisa sair como AVALIADO.
    limiar(paciente, cuidador, 'GLICEMIA', 80, 130, 'SBD 2026, tabela 1')
    code, corpo, _ = registrar(paciente, 'GLICEMIA', 100)
    obs['status_avaliacao_com_limiar'] = (corpo or {}).get('statusAvaliacao') if isinstance(corpo, dict) else None

    conforme = (obs['status_registro'] == 201
                and obs['status_avaliacao_na_resposta'] == 'NAO_AVALIADO'
                and obs['status_avaliacao_no_historico'] == 'NAO_AVALIADO'
                and obs['alertas_gerados'] == 0
                and obs['status_avaliacao_com_limiar'] == 'AVALIADO')
    return conforme, obs


# ----------------------------------------------------------------------
# RNF03 - tempo do alerta no cenario "Limiares e alertas"
# ----------------------------------------------------------------------
def tempo_do_alerta(repeticoes):
    """Mede do envio da medicao fora da faixa ate o alerta ficar consultavel
    pelo cuidador. Uma repeticao por paciente evita reaproveitar estado."""
    cuidador = conta('cuidador', 'rnf03')
    amostras = []
    for i in range(repeticoes):
        paciente = conta('paciente', f'rnf03-{i}')
        code, _ = vincular(paciente, cuidador)
        exigir(code == 204, f'repeticao {i}: aceite devolveu {code}')
        code, _, _ = limiar(paciente, cuidador, 'GLICEMIA', 80, 130, 'SBD 2026, tabela 1')
        exigir(code == 201, f'repeticao {i}: limiar devolveu {code}')

        inicio = time.perf_counter()
        code, corpo, ms_http = registrar(paciente, 'GLICEMIA', 131)
        exigir(code == 201, f'repeticao {i}: registro devolveu {code}')
        registro_id = corpo['id']
        achou, ms_alerta, gravidade = False, None, None
        while time.perf_counter() - inicio < 15:
            code, alertas, _ = api('GET', f'/alertas/paciente/{paciente["id"]}', session=cuidador)
            encontrado = next((a for a in alertas or [] if a['registroSinalVital']['id'] == registro_id), None)
            if encontrado:
                ms_alerta = (time.perf_counter() - inicio) * 1000
                achou, gravidade = True, encontrado['gravidade']
                break
            time.sleep(0.02)
        amostras.append(dict(repeticao=i, http_registro_ms=round(ms_http, 3),
                             alerta_consultavel_ms=round(ms_alerta, 3) if achou else None,
                             alerta_gerado=achou, gravidade=gravidade))
    with (OUT / 'rnf03-alerta-amostras.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(amostras[0].keys()))
        w.writeheader()
        w.writerows(amostras)

    tempos = sorted(a['alerta_consultavel_ms'] for a in amostras if a['alerta_gerado'])
    def pct(p):
        return tempos[math.ceil(len(tempos) * p) - 1]
    return dict(repeticoes=len(amostras), alertas_gerados=len(tempos),
                mediana_ms=round(pct(.50), 3), p95_ms=round(pct(.95), 3),
                minimo_ms=round(tempos[0], 3), maximo_ms=round(tempos[-1], 3),
                meta_ms=META_RNF03_MS, aprovado=pct(.95) <= META_RNF03_MS and len(tempos) == len(amostras),
                alcance='Do envio da medicao fora da faixa ate o alerta ficar consultavel pelo cuidador, '
                        'em maquina local, com canais externos desativados; nao mede entrega em aparelho.')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--rotulo', default='execucao', help='antes | depois')
    p.add_argument('--repeticoes', type=int, default=40)
    p.add_argument('--sem-rnf03', action='store_true')
    opts = p.parse_args()

    relatorio = {'data': RUN, 'rotulo': opts.rotulo, 'ambiente': platform.platform(),
                 'base': BASE, 'casos': []}
    for nome, func in [('C1 segundo cuidador substituindo o primeiro', caso1),
                       ('C2 dois limiares para o mesmo paciente e tipo', caso2),
                       ('C3 paciente sem limiar configurado', caso3)]:
        try:
            conforme, obs = func()
            relatorio['casos'].append(dict(caso=nome, resultado='CONFORME' if conforme else 'NAO CONFORME',
                                           observado=obs, erro=None))
        except Falha as e:
            relatorio['casos'].append(dict(caso=nome, resultado='ERRO', observado=None, erro=str(e)))
        print(f'{relatorio["casos"][-1]["resultado"]:>12}  {nome}', flush=True)

    if not opts.sem_rnf03:
        try:
            relatorio['rnf03'] = tempo_do_alerta(opts.repeticoes)
            print('RNF03:', json.dumps(relatorio['rnf03'], ensure_ascii=False), flush=True)
        except Falha as e:
            relatorio['rnf03'] = {'erro': str(e)}
            print('RNF03: ERRO', e, flush=True)

    destino = OUT / f'seguranca-paciente-{opts.rotulo}.json'
    destino.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Evidencia:', destino)


if __name__ == '__main__':
    main()
