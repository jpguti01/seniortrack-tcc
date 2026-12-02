"""Ensaio reproduzivel, somente em localhost:8082 e banco sintetico dedicado.
Uso: python -X utf8 docs/revisao-professor/executar_ensaio.py [--carga]
--carga: 300 s de aquecimento + 600 s de medicao, 20 clientes a 1 operacao/s.
Nao grava tokens ou senhas nas evidencias.
"""
import argparse
import csv
import json
import math
import platform
import secrets
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = 'http://127.0.0.1:8082'
OUT = Path(__file__).resolve().parent / 'evidencias'
OUT.mkdir(exist_ok=True)
RUN = datetime.now().astimezone().isoformat()
SUFIXO = secrets.token_hex(5)
SENHA = secrets.token_urlsafe(18)
log = []


def api(method, path, body=None, session=None, expected=200, extra=None):
    headers = {'Content-Type': 'application/json', **(extra or {})}
    if session:
        headers['Authorization'] = 'Bearer ' + session['token']
    start = time.perf_counter()
    req = Request(BASE + path, method=method, headers=headers,
                  data=None if body is None else json.dumps(body).encode())
    try:
        with urlopen(req, timeout=15) as r:
            code, raw = r.status, r.read()
    except HTTPError as e:
        code, raw = e.code, e.read()
    ms = (time.perf_counter() - start) * 1000
    if expected is not None:
        log.append(dict(metodo=method, rota=path, esperado=expected, observado=code,
                        aprovado=code == expected, duracao_ms=round(ms, 3)))
        assert code == expected, f'{method} {path}: {code}, esperado {expected}: {raw[:160]!r}'
    try:
        result = json.loads(raw) if raw else None
    except json.JSONDecodeError:
        result = None
    return result, ms


def conta(tipo, n):
    email = f'revisao-{tipo}-{n}-{SUFIXO}@example.invalid'
    result, _ = api('POST', '/auth/cadastro/' + tipo,
                    dict(nome=f'{tipo} sintetico {n}', idade=70 if tipo == 'paciente' else 40,
                         email=email, senha=SENHA, telefone='+5511000000000'), expected=201)
    result['email'] = email
    return result


def vincular(p, c, aceitar=True):
    api('POST', '/cuidador/pacientes/vincular', {'emailPaciente': p['email']}, c, 202)
    api('GET', f'/pacientes/{p["id"]}', session=c, expected=403)
    pendentes, _ = api('GET', '/pacientes/solicitacoes-vinculo', session=p)
    ident = next(x['id'] for x in pendentes if x['cuidadorId'] == c['id'])
    api('PUT', f'/pacientes/solicitacoes-vinculo/{ident}/' + ('aceitar' if aceitar else 'recusar'),
        session=p, expected=204)
    api('GET', f'/pacientes/{p["id"]}', session=c, expected=200 if aceitar else 403)


def faixa(p, c, tipo, minimo, maximo, referencia='Ensaio sintetico', contexto='Somente avaliacao computacional'):
    return api('POST', '/limiarseguranca', dict(paciente={'id': p['id']}, tipoSinalVital=tipo,
               valorMin=minimo, valorMax=maximo, referencia=referencia, contexto=contexto), c, 201)[0]


def registrar(p, tipo, valor):
    return api('POST', '/registrosinalvital', dict(tipoSinalVital=tipo, valorSinalVital=valor), p, 201)


def cenarios():
    report = {'data': RUN, 'ambiente': platform.platform(), 'base': BASE, 'cenarios': []}
    ps, cs = [], []
    def case(nome, func):
        before = len(log)
        try:
            func()
            report['cenarios'].append(dict(cenario=nome, resultado='APROVADO', verificacoes_http=len(log)-before, falha=None))
        except Exception as e:
            report['cenarios'].append(dict(cenario=nome, resultado='REPROVADO', verificacoes_http=len(log)-before,
                                           falha=str(e)))
            raise
        finally:
            report['requisicoes'] = log
            (OUT/'cenarios.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    def c1():
        ps.extend(conta('paciente', n) for n in range(6))
        cs.extend(conta('cuidador', n) for n in range(3))
        for perfil, session in [('PACIENTE', ps[0]), ('CUIDADOR', cs[0])]:
            r, _ = api('POST', '/auth/login', dict(email=session['email'], senha=SENHA, perfil=perfil))
            assert r['tipo'] == perfil and r['id'] == session['id']
        api('POST', '/auth/login', dict(email=ps[0]['email'], senha='senha-invalida'), expected=401)
    def c2():
        vincular(ps[0], cs[1], False)
        for i, p in enumerate(ps): vincular(p, cs[i//2])
    def c3():
        for tipo, valor in [('PRESSAO_ARTERIAL',125),('GLICEMIA',100),('PESO',70)]:
            registrar(ps[0], tipo, valor)
        hist, _ = api('GET', f'/registrosinalvital/paciente/{ps[0]["id"]}', session=cs[0])
        assert len(hist) == 3 and {x['tipoSinalVital'] for x in hist} == {'PESO','GLICEMIA','PRESSAO_ARTERIAL'}
        edited, _ = api('PUT', f'/registrosinalvital/paciente/{ps[0]["id"]}/ultimo',
                         {'valorSinalVital': 71}, ps[0])
        assert edited['valorSinalVital'] == 71
        # Campo paciente forjado e ignorado; o servidor deve usar o token.
        api('POST','/registrosinalvital', {'tipoSinalVital':'PESO','valorSinalVital':70,
             'paciente':{'id':ps[1]['id']}}, ps[0], 201)
        other, _ = api('GET', f'/registrosinalvital/paciente/{ps[1]["id"]}', session=ps[1])
        assert other == []
    def c4():
        faixa(ps[0],cs[0],'GLICEMIA',80,130,'SBD, Metas de controle glicemico, tabela 1',
              'Ensaio: glicemia em jejum/pre-prandial de pessoa idosa saudavel; nao generalizar')
        for value in [79.9,80,100,130,130.1]: registrar(ps[0],'GLICEMIA',value)
        alerts, _ = api('GET',f'/alertas/paciente/{ps[0]["id"]}',session=cs[0])
        assert sorted(a['registroSinalVital']['valorSinalVital'] for a in alerts) == [79.9,130.1]
        for minimo,maximo in [(100,100),(130,80)]:
            api('POST','/limiarseguranca',dict(paciente={'id':ps[0]['id']},tipoSinalVital='PESO',
                  valorMin=minimo,valorMax=maximo),cs[0],400)
    def c5():
        api('GET',f'/registrosinalvital/paciente/{ps[0]["id"]}',session=cs[1],expected=403)
        api('POST','/registrosinalvital',dict(tipoSinalVital='PESO',valorSinalVital=70),cs[0],403)
        api('GET','/cuidador',session=ps[0],expected=403)
        api('GET',f'/cuidador/{cs[0]["id"]}',session=cs[1],expected=403)
        own, _ = api('GET','/cuidador',session=cs[0]); assert len(own) == 1 and own[0]['id'] == cs[0]['id']
        assert set(own[0]) == {'id','nome','email'}
        api('OPTIONS','/registrosinalvital',expected=403,
             extra={'Origin':'https://origem-indevida.example.invalid','Access-Control-Request-Method':'POST'})
        api('OPTIONS','/registrosinalvital',expected=200,
             extra={'Origin':'http://localhost:5050','Access-Control-Request-Method':'POST'})
    for nome,func in [('Cadastro e login',c1),('Vinculo entre contas',c2),('Medicoes e historico',c3),
                      ('Limiares e alertas',c4),('Controle de acesso',c5)]: case(nome,func)
    print('Quadro 5:',len(report['cenarios']),'cenarios aprovados;',len(log),'verificacoes HTTP')

    # 120 pontos em seis series (20 por paciente, 40 por tipo), oraculo predefinido.
    # Cada bloco inclui min-e, min, min+e, max-e, max, max+e e limiares percentuais.
    configs = [('PRESSAO_ARTERIAL',120,129.9,'DBHA 2025, cap. 9: meta superior <130; piso 120 experimental'),
               ('GLICEMIA',80,130,'SBD 2026, Metas de controle glicemico, tabela 1: jejum de idoso saudavel'),
               ('PESO',60,90,'Faixa exclusivamente sintetica; nao existe faixa clinica universal em kg')]
    series = []
    for t,(tipo,lo,hi,ref) in enumerate(configs):
        for j in range(2):
            p = conta('paciente', f'serie-{t}-{j}'); c=cs[t]; vincular(p,c)
            faixa(p,c,tipo,lo,hi,ref)
            e=0.1
            vals=[lo-e,lo,lo+e,(lo+hi)/2,hi-e,hi,hi+e,lo*.75-e,lo*.75,lo*.75+e,
                  hi*1.25-e,hi*1.25,hi*1.25+e,lo-1,hi+1,lo+1,hi-1,(lo+hi)/2,lo-2,hi+2]
            for k,v in enumerate(vals):
                reg,ms=registrar(p,tipo,v)
                series.append(dict(serie=f'{t}-{j}',indice=k,tipo=tipo,valor=v,minimo=lo,maximo=hi,
                     esperado_alerta=v<lo or v>hi,esperado_critico=v<lo*.75 or v>hi*1.25,
                     registro_id=reg['id'],paciente_id=p['id'],tempo_http_ms=round(ms,3)))
            actual,_=api('GET',f'/alertas/paciente/{p["id"]}',session=c)
            by_id={a['registroSinalVital']['id']:a for a in actual}
            for row in series[-20:]:
                a=by_id.get(row['registro_id']);row['observado_alerta']=a is not None
                row['gravidade_observada']=a['gravidade'] if a else 'SEM_ALERTA'
                row['correto']=row['observado_alerta']==row['esperado_alerta'] and (not a or
                     (a['gravidade']=='CRITICO')==row['esperado_critico'])
    with (OUT/'series-sinteticas.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=series[0].keys());w.writeheader();w.writerows(series)
    metrics=[]
    for tipo,_,_,_ in configs:
        rows=[r for r in series if r['tipo']==tipo]
        tp=sum(r['esperado_alerta'] and r['observado_alerta'] for r in rows)
        tn=sum(not r['esperado_alerta'] and not r['observado_alerta'] for r in rows)
        fp=sum(not r['esperado_alerta'] and r['observado_alerta'] for r in rows)
        fn=sum(r['esperado_alerta'] and not r['observado_alerta'] for r in rows)
        metrics.append(dict(tipo=tipo,n=len(rows),VP=tp,VN=tn,FP=fp,FN=fn,
                            sensibilidade=tp/(tp+fn),especificidade=tn/(tn+fp),
                            classificacoes_corretas=sum(r['correto'] for r in rows)))
    (OUT/'motor-metricas.json').write_text(json.dumps({'data':RUN,'metricas':metrics},indent=2),encoding='utf-8')
    print('Motor:',sum(r['correto'] for r in series),'/',len(series),'conformes ao oraculo sintetico')
    assert all(r['correto'] for r in series)
    return cs[0]


def carga(c):
    patients=[]
    for i in range(20):
        p=conta('paciente',f'carga-{i}');vincular(p,c);faixa(p,c,'GLICEMIA',80,130)
        patients.append(p)
    start=time.perf_counter(); warm=300; duration=600
    def worker(index,p):
        rows=[];next_at=start
        while time.perf_counter()<start+warm+duration:
            time.sleep(max(0,next_at-time.perf_counter()))
            if time.perf_counter()>=start+warm+duration:break
            at=time.perf_counter()-start
            try:
                r,ms=api('POST','/registrosinalvital',{'tipoSinalVital':'GLICEMIA','valorSinalVital':131},p,expected=None)
                ok=isinstance(r,dict) and bool(r.get('id'))
                rows.append(dict(cliente=index,segundo=round(at,3),fase='aquecimento' if at<warm else 'medicao',
                                 ms=round(ms,3),sucesso=ok,registro_id=r.get('id') if ok else None))
            except Exception as e:
                rows.append(dict(cliente=index,segundo=round(at,3),fase='aquecimento' if at<warm else 'medicao',
                                  ms=15000,sucesso=False,registro_id=None))
            next_at+=1
        return rows
    print('RNF03: iniciando 300 s de aquecimento e 600 s medidos com 20 clientes',flush=True)
    with ThreadPoolExecutor(max_workers=20) as pool:
        rows=[r for batch in pool.map(lambda x:worker(*x),enumerate(patients)) for r in batch]
    measured=[r for r in rows if r['fase']=='medicao'];times=sorted(r['ms'] for r in measured)
    # Confere persistencia de TODOS os alertas apos as respostas, fora da janela cronometrada.
    persisted=[]
    for p in patients:
        alerts,_=api('GET',f'/alertas/paciente/{p["id"]}',session=c)
        persisted.extend(a['registroSinalVital']['id'] for a in alerts)
    ids=set(persisted)
    for r in rows:r['alerta_persistido']=r['registro_id'] in ids
    with (OUT/'rnf03-amostras.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    stats=dict(data=RUN,clientes=20,aquecimento_s=warm,medicao_s=duration,amostras=len(measured),
               sucesso=sum(r['sucesso'] for r in measured),falhas=sum(not r['sucesso'] for r in measured),
               p50_ms=times[math.ceil(len(times)*.50)-1],p95_ms=times[math.ceil(len(times)*.95)-1],
               p99_ms=times[math.ceil(len(times)*.99)-1],max_ms=max(times),
               amostras_acima_2s=sum(r['ms']>2000 for r in measured),
               alertas_persistidos=sum(r['alerta_persistido'] for r in measured),
               aprovado=max(times[math.ceil(len(times)*.95)-1],0)<=2000 and all(r['sucesso'] and r['alerta_persistido'] for r in measured),
               alcance='Tempo HTTP ate resposta apos persistencia e avaliacao, limite superior da geracao local; canais externos desativados')
    (OUT/'rnf03-resumo.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(stats,ensure_ascii=False),flush=True)


if __name__=='__main__':
    args=argparse.ArgumentParser();args.add_argument('--carga',action='store_true');opts=args.parse_args()
    c=cenarios()
    if opts.carga:carga(c)
