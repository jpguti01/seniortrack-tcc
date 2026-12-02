"""Aplica a documentacao de software os ajustes pedidos em 25/11/2026.

Entrada : C:/TCC/SeniorTrack - Documento de Especificacao - TCC1.docx
Saida   : C:/TCC/SeniorTrack - Documento de Especificacao - TCC1 - rev dez.docx
"""
from pathlib import Path
import copy

import docx

from atualizar_artigo import (achar, definir_larguras, definir_texto, definir_texto_celula,
                              inserir_paragrafo_depois, inserir_quadro_depois,
                              primeiro_com_estilo, quadro_apos, substituir)

RAIZ = Path(r'C:\TCC')
ENTRADA = RAIZ / 'SeniorTrack - Documento de Especificação - TCC1.docx'
SAIDA = RAIZ / 'SeniorTrack - Documento de Especificação - TCC1 - rev dez.docx'


def main():
    doc = docx.Document(str(ENTRADA))
    modelo_quadro = doc.tables[0]

    # ------------------------------------------------------------------
    # 1. Capa e folha de rosto: nome correto do curso
    # ------------------------------------------------------------------
    for p in doc.paragraphs:
        if 'Engenharia da Computação' in p.text:
            definir_texto(p, p.text.replace('Engenharia da Computação', 'Engenharia de Computação'))

    # ------------------------------------------------------------------
    # 2. Resumo e Abstract na versao avaliada
    # ------------------------------------------------------------------
    substituir(doc, 'Este trabalho apresenta a especificação e a avaliação técnica do SeniorTrack',
        'Este trabalho apresenta a especificação e a avaliação técnica do SeniorTrack, protótipo de '
        'telemonitoramento básico para registro de pressão arterial, glicemia e peso de pessoas idosas e '
        'acompanhamento por cuidadores autorizados. A solução utiliza Flutter, Java/Spring Boot e '
        'PostgreSQL. O desenvolvimento compreende requisitos, priorização MoSCoW, histórias de usuário e '
        'modelagem de casos de uso, classes e sequência. A versão avaliada é a tag v1.1.1-tcc1 do '
        'repositório do projeto. Com dados sintéticos, foram aprovados cinco cenários funcionais de API, '
        'com 70 verificações HTTP, além de 50 testes automatizados Java e 56 testes Dart. O tempo entre '
        'o envio de uma medição fora da faixa e a consulta do alerta pelo cuidador teve mediana de 90 ms '
        'e percentil 95 de 130 ms em 40 repetições, atendendo à meta de 2 s do RNF03. Três casos de '
        'segurança do paciente reprovaram na versão anterior e foram corrigidos: a aceitação de um '
        'segundo cuidador substituía o primeiro sem aviso; dois limiares para o mesmo tipo faziam a '
        'medição ser gravada sem avaliação e sem alerta; e a medição sem limiar não recebia estado '
        'próprio. A revisão anterior já havia corrigido a origem CORS permissiva, a consulta cadastral '
        'de cuidadores e os dados pessoais nas notificações externas. O documento distingue '
        'funcionalidades implementadas e limitações ainda existentes. O protótipo não realiza '
        'diagnóstico, não prescreve condutas e não substitui o atendimento profissional; o registro de '
        'pressão ainda não inclui componente diastólico.')

    substituir(doc, 'This work presents the specification and technical evaluation of SeniorTrack',
        'This work presents the specification and technical evaluation of SeniorTrack, a basic '
        'telemonitoring prototype for recording blood pressure, blood glucose and body weight of older '
        'adults and for follow-up by authorized caregivers. The solution uses Flutter, Java/Spring Boot '
        'and PostgreSQL. The development comprises requirements, MoSCoW prioritization, user stories and '
        'use case, class and sequence modeling. The evaluated version is tag v1.1.1-tcc1 of the project '
        'repository. Using synthetic data, five functional API scenarios passed with 70 HTTP checks, in '
        'addition to 50 automated Java tests and 56 Dart tests. The time from submitting an out-of-range '
        'measurement to the caregiver being able to read the alert had a median of 90 ms and a 95th '
        'percentile of 130 ms over 40 repetitions, meeting the 2 s target of RNF03. Three patient-safety '
        'cases failed in the previous version and were corrected: accepting a second caregiver silently '
        'replaced the first; two thresholds for the same signal type caused the measurement to be stored '
        'without evaluation and without an alert; and a measurement with no threshold received no '
        'explicit state. The earlier review had already corrected the permissive CORS origin, caregiver '
        'profile queries and personal data in external notifications. The document distinguishes '
        'implemented features from remaining limitations. The prototype does not perform diagnosis, does '
        'not prescribe treatment and does not replace professional care; blood pressure recording does '
        'not yet include the diastolic component.')

    # ------------------------------------------------------------------
    # 3. Delimitacao
    # ------------------------------------------------------------------
    substituir(doc, 'O escopo mantém os perfis Paciente e Cuidador',
        'O escopo mantém os perfis Paciente e Cuidador, com vínculo dependente de aceite do paciente. A '
        'arquitetura utiliza Java/Spring Boot, PostgreSQL e Flutter. A revisão técnica de 09/11/2026 e a '
        'revisão de segurança do paciente de 02/12/2026 documentam os testes e as correções resumidos na '
        'seção 9; a versão avaliada é a tag v1.1.1-tcc1. Os diagramas de classes, de registro e alerta e '
        'de arquitetura foram atualizados para a implementação; os demais diagramas originais são '
        'mantidos como modelagem do projeto, com as diferenças indicadas no texto.')

    # ------------------------------------------------------------------
    # 4. Casos de uso alinhados a implementacao
    # ------------------------------------------------------------------
    substituir(doc, 'Regras e RF: RF05; o modelo atual mantém um cuidador por paciente',
        'Regras e RF: RF05; o modelo atual mantém um cuidador por paciente. Aceitar a solicitação de um '
        'segundo cuidador, havendo vínculo ativo, é recusado com mensagem explícita: a troca exige que o '
        'paciente revogue o vínculo atual em DELETE /pacientes/{id}/cuidador e só então aceite a nova '
        'solicitação. Múltiplos cuidadores simultâneos permanecem como evolução.')

    substituir(doc, 'Alternativas e exceções: Sem limiar, o registro é salvo e o motor não gera alerta',
        'Alternativas e exceções: Sem limiar, o registro é salvo, o motor não gera alerta e o registro '
        'recebe o estado NAO_AVALIADO, devolvido no campo statusAvaliacao e sinalizado na lista do '
        'aplicativo; quando há limiar, o estado passa a AVALIADO. Não há chave de idempotência nesse '
        'fluxo, e a consistência entre gravação, avaliação e envio permanece como ponto de teste.')

    substituir(doc, 'Alternativas e exceções: ausência de tipo, paciente/cuidador, extremos não finitos',
        'Alternativas e exceções: ausência de tipo, paciente/cuidador, extremos não finitos e mínimo '
        'maior ou igual ao máximo são recusados. Há um único intervalo vigente por paciente e tipo: '
        'reconfigurar o mesmo tipo atualiza o intervalo existente, e o banco mantém restrição de '
        'unicidade sobre paciente e tipo. Referência e contexto são persistidos; histórico de vigência '
        'continua ausente.')

    substituir(doc, 'Pós-condição: limiar associado ao paciente/cuidador',
        'Pós-condição: um intervalo vigente associado ao paciente/cuidador, com referência/contexto, '
        'data de alteração e versão otimista. Não há histórico completo de vigências.')

    # ------------------------------------------------------------------
    # 5. Secao 9: resultados da versao avaliada
    # ------------------------------------------------------------------
    substituir(doc, 'A avaliação técnica foi executada em 09/11/2026',
        'A avaliação técnica foi executada em 09/11/2026 e reexecutada em 02/12/2026 sobre a versão '
        'corrigida, em ambiente controlado e com dados sintéticos. Nas duas execuções foram aprovados '
        'cinco cenários funcionais — cadastro/login, vínculo, medições/histórico, limiares/alertas e '
        'controle de acesso — com 70 verificações HTTP. A execução de 02/12/2026 acrescentou três casos '
        'de segurança do paciente, descritos na seção 9.7, e a medição do tempo do alerta. Esses '
        'resultados se limitam aos cenários executados e não representam aprovação integral de todos os '
        'requisitos.')

    substituir(doc, 'As séries sintéticas reuniram 120 medições',
        'As séries sintéticas reuniram 120 medições, com 40 exemplos de pressão sistólica, 40 de '
        'glicemia e 40 de peso, percorrendo valores de fronteira em torno dos limites e das margens de '
        '25%. Houve concordância nos 120 casos: 72 positivos e 48 negativos, sem falsos positivos ou '
        'falsos negativos. É preciso registrar o alcance dessa verificação: o resultado esperado de cada '
        'exemplo foi calculado pela mesma regra implementada no motor, e não por um avaliador humano ou '
        'por um desfecho clínico. Sensibilidade e especificidade iguais a 1,00 medem, portanto, a '
        'consistência entre o oráculo e a implementação, e não desempenho diagnóstico. As faixas usadas '
        'no ensaio foram ancoradas na Diretriz Brasileira de Hipertensão Arterial – 2025 (meta inferior '
        'a 130 mmHg) e nas metas de glicemia de jejum da Sociedade Brasileira de Diabetes para a pessoa '
        'idosa saudável (80 a 130 mg/dL); a faixa de peso é exclusivamente sintética.')

    substituir(doc, 'As suítes automatizadas registraram 38 testes Java',
        'As suítes automatizadas registraram 50 testes Java aprovados, sem falhas ou erros, e 56 testes '
        'Dart aprovados; eram 38 e 51 em 09/11/2026, e o acréscimo corresponde aos testes escritos para '
        'os casos de segurança do paciente. A execução de referência dos testes Java utilizou JDK 21; a '
        'tentativa com Java 25 apresenta incompatibilidade de Mockito/Byte Buddy. O analisador do '
        'Flutter não apontou problemas. Foram corrigidos, em 09/11/2026, CORS permissivo, consulta geral '
        'de cuidadores e exposição de dados pessoais nas notificações; e, em 02/12/2026, a substituição '
        'silenciosa do cuidador, a ausência de unicidade do limiar, a ausência de estado explícito da '
        'avaliação e o aviso de alerta que ainda alcançava o cuidador revogado, porque o motor de '
        'regras recorria ao cuidador que havia configurado o limiar quando o paciente já não tinha '
        'vínculo; essa última correção é coberta por dois testes automatizados.')

    substituir(doc, 'A avaliação apresentada concentra-se nos cenários funcionais em ambiente local',
        'A meta de desempenho do RNF03 foi medida. No cenário "Limiares e alertas", em 40 repetições '
        'independentes, o tempo entre o envio de uma medição fora da faixa e a disponibilidade do alerta '
        'para consulta pelo cuidador teve mediana de 90 ms, percentil 95 de 130 ms e máximo de 152 ms, '
        'com 40 alertas gerados em 40 tentativas, todos abaixo da meta de 2 s. Um ensaio de carga '
        'anterior, com 20 clientes simultâneos e 12.000 amostras, havia registrado percentil 95 de '
        '252 ms no tempo de resposta do registro. As medidas foram obtidas em máquina local, com canais '
        'externos desativados, e constituem limite inferior do tempo percebido: não incluem rede móvel, '
        'serviço de push nem entrega em aparelho. Permanecem sem avaliação a capacidade de atendimento '
        'simultâneo em produção e a disponibilidade em janela de sete dias.')

    # ------------------------------------------------------------------
    # 5b. Quadro 7 (metricas da secao 9.2): alinhar ao que foi medido
    #     Sem isso, o quadro continua dizendo que o desempenho nao foi
    #     quantificado, contradizendo o Resumo e a secao 9.5.
    # ------------------------------------------------------------------
    # US01: o criterio 4 ainda dava como planejada a exibicao de NAO AVALIADO,
    # que passou a existir na revisao de dezembro.
    substituir(
        doc,
        '4. Sem limiar, o motor não gera alerta',
        '4. Sem limiar, o motor não gera alerta e a medição é gravada com o estado NAO_AVALIADO, '
        'devolvido no campo statusAvaliacao e exibido na lista do aplicativo como "Não avaliada • sem '
        'faixa configurada"; o estado passa a AVALIADO quando um limiar é configurado para o tipo.')

    quadro_metricas = quadro_apos(doc, 'Quadro 7 – Métricas e critérios de aprovação')
    metricas = {
        'Regras e integridade':
            '120 classificações sintéticas concordantes com a regra esperada. O resultado esperado de '
            'cada exemplo foi calculado pela mesma regra implementada no motor: a concordância mede a '
            'consistência entre o oráculo e o código, e não desempenho diagnóstico. Idempotência e '
            'consistência transacional ampliada permanecem pendentes.',
        'Desempenho':
            'Meta p95 ≤ 2 s atendida na medição de 02/12/2026: mediana de 90 ms, percentil 95 de '
            '130 ms e máximo de 152 ms em 40 repetições do cenário "Limiares e alertas", com 40 '
            'alertas gerados em 40 tentativas. Medida em máquina local, sem rede móvel nem entrega '
            'em aparelho; capacidade de atendimento simultâneo em produção continua sem avaliação.',
    }
    for linha in quadro_metricas.rows:
        rotulo = linha.cells[0].text.strip()
        if rotulo in metricas:
            definir_texto_celula(linha.cells[1], metricas.pop(rotulo))
    if metricas:
        raise SystemExit(f'LINHAS NAO ENCONTRADAS no Quadro 7: {sorted(metricas)}')

    # ------------------------------------------------------------------
    # 6. Nova secao 9.7 com os casos de seguranca do paciente
    # ------------------------------------------------------------------
    ancora97 = achar(doc, 'Quadro 9 – Registro da execução dos testes')
    # posiciona depois da fonte do Quadro 9
    fonte_q9 = ancora97._p.getnext()
    while fonte_q9 is not None and not (fonte_q9.tag.endswith('}p')
                                        and 'Fonte:' in docx.text.paragraph.Paragraph(fonte_q9, doc).text):
        fonte_q9 = fonte_q9.getnext()
    fonte_q9 = docx.text.paragraph.Paragraph(fonte_q9, doc)

    # o corpo e a legenda copiam paragrafos de corpo, nao o titulo recem-criado
    modelo_corpo = ancora97
    h97 = inserir_paragrafo_depois(fonte_q9, '9.7 Casos de segurança do paciente', 'Heading 2',
                                   modelo=primeiro_com_estilo(doc, 'Heading 2'))
    p97 = inserir_paragrafo_depois(h97, modelo=modelo_corpo, texto=
        'Em 02/12/2026 foram executados três casos que a matriz de testes previa de forma genérica e que '
        'nunca haviam sido exercitados de ponta a ponta. Os três reprovaram na versão então vigente, e '
        'os defeitos encontrados não eram de confidencialidade, e sim de segurança do paciente: em um '
        'deles, uma glicemia de 200 mg/dL ficou gravada no histórico, o paciente recebeu uma resposta de '
        'erro e nenhum alerta chegou ao cuidador. O código foi corrigido e os casos foram reexecutados '
        'com o mesmo roteiro. O Quadro 10 registra o comportamento observado antes e depois.')
    pq11 = inserir_paragrafo_depois(p97, 'Quadro 10 – Casos de segurança do paciente antes e depois da correção',
                                    modelo=modelo_corpo)
    quadro11 = [
        ['Caso executado', 'Observado antes', 'Observado depois'],
        ['C1 – Paciente com cuidador vinculado aceita a solicitação de um segundo cuidador.',
         'HTTP 204. O vínculo passou ao novo cuidador e o anterior perdeu o acesso ao histórico e aos '
         'alertas, sem aviso. Não havia operação de revogação.',
         'HTTP 400 com mensagem. O cuidador anterior mantém o acesso. Após DELETE '
         '/pacientes/{id}/cuidador (HTTP 204), o novo aceite é concluído.'],
        ['C2 – Dois limiares para o mesmo paciente e tipo; registro de glicemia de 200 mg/dL com faixa '
         'de 70 a 140.',
         'Duas linhas persistidas. A medição ficou gravada, a resposta foi de erro e nenhum alerta foi '
         'gerado, por falha na consulta do limiar após a gravação.',
         'Uma linha vigente. HTTP 201 com estado AVALIADO e um alerta de gravidade CRITICO para o '
         'cuidador.'],
        ['C3 – Paciente sem limiar registra glicemia de 400 mg/dL.',
         'HTTP 201 sem alerta e sem marca no registro: indistinguível de uma medição avaliada e dentro '
         'da faixa.',
         'HTTP 201 com statusAvaliacao igual a NAO_AVALIADO, na resposta e no histórico. Configurado o '
         'limiar, a medição seguinte retorna AVALIADO.'],
    ]
    # o quadro modelo tem colunas estreitas (codigo/prioridade/descricao);
    # aqui as tres colunas trazem texto longo e precisam de largura propria.
    definir_larguras(inserir_quadro_depois(pq11, modelo_quadro, quadro11), [4.6, 5.7, 5.7])
    tbl11 = pq11._p.getnext()
    fonte11 = copy.deepcopy(fonte_q9._p)
    tbl11.addnext(fonte11)
    definir_texto(docx.text.paragraph.Paragraph(fonte11, doc),
                  'Fonte: elaboração própria (2026), a partir de docs/revisao-dezembro/ensaio_seguranca.py '
                  'e das evidências seguranca-paciente-antes.json e seguranca-paciente-depois.json.')

    # ------------------------------------------------------------------
    # 7. Secao 10: cronograma com o realizado
    # ------------------------------------------------------------------
    substituir(doc, 'Quadro 10 – Replanejamento das sprints', 'Quadro 11 – Replanejamento das sprints')
    substituir(doc, 'O cronograma abaixo preserva o planejamento anterior',
        'O Quadro 11 registra o cronograma em duas colunas de leitura: o que foi planejado em cada '
        'período e o que de fato foi concluído. O planejamento original previa a entrega em 02/11/2026. '
        'As atividades posteriores a essa data correspondem às revisões solicitadas pelo orientador e '
        'não alteram retroativamente o plano: a revisão técnica e os ensaios ocorreram em 09/11/2026, a '
        'revisão editorial dos documentos em 17/11/2026 e a correção dos defeitos de segurança do '
        'paciente, com a publicação da versão avaliada, em 02/12/2026.')

    quadro_sprints = quadro_apos(doc, 'Quadro 11 – Replanejamento das sprints')
    definir_texto_celula(quadro_sprints.rows[0].cells[2], 'Critério de saída e situação realizada')
    realizado = [
        'Concluído. Ambiente, modelo e acesso revisados; pendências registradas.',
        'Concluído. T01–T03 e T06 executados; massa sintética e oráculos preparados.',
        'Concluído. T04–T09 executados; limiares, alerta e painel integrados.',
        'Parcialmente concluído. Integração e segurança executadas; carga e usabilidade não foram '
        'executadas neste período.',
        'Concluído. Correções e regressão aplicadas; evidências consolidadas.',
        'Concluído. Artigo redigido com os resultados executados.',
        'Entregue em 02/11/2026. Três ciclos de revisão se seguiram: 09/11 (ensaios e correções de '
        'segurança), 17/11 (revisão editorial e normalização ABNT) e 02/12 (correção dos três casos de '
        'segurança do paciente, medição do RNF03 e publicação da tag v1.1.1-tcc1).',
    ]
    for linha, texto in zip(quadro_sprints.rows[1:], realizado):
        atual = linha.cells[2].text.strip()
        definir_texto_celula(linha.cells[2], f'{atual} Realizado: {texto}')

    substituir(doc, 'A observação de disponibilidade por sete dias não foi realizada',
        'A observação de disponibilidade por sete dias (RNF04) não foi realizada e permanece pendente; '
        'não deve ser inferida das verificações funcionais, dos ensaios de resiliência ou da medição do '
        'tempo do alerta, que trata de outro requisito.')

    # ------------------------------------------------------------------
    # 8. Quadro 2: requisitos nao funcionais atualizados
    # ------------------------------------------------------------------
    quadro_rnf = quadro_apos(doc, 'Quadro 2 – Requisitos não funcionais')
    definir_texto_celula(quadro_rnf.rows[3].cells[2],
        'Meta p95 ≤ 2 s entre o registro e a disponibilidade do alerta. Medido: mediana de 90 ms e p95 '
        'de 130 ms em 40 repetições do cenário "Limiares e alertas"; ensaio de carga anterior com 20 '
        'clientes registrou p95 de 252 ms. M.')
    definir_texto_celula(quadro_rnf.rows[5].cells[2],
        'Autenticação JWT e checagens por perfil e associação. A revogação de vínculo pelo paciente foi '
        'implementada (DELETE /pacientes/{id}/cuidador) e exercitada no caso C1. M.')
    definir_texto_celula(quadro_rnf.rows[8].cells[2],
        'Integridade entre registro e alerta: a falha que gravava a medição sem avaliá-la foi corrigida '
        'pela unicidade do limiar. Transação única com a notificação e prevenção de duplicação por '
        'chave permanecem planejadas. M.')
    definir_texto_celula(quadro_rnf.rows[11].cells[2],
        'Exibir limitações; classificação percentual não equivale a gravidade clínica. O estado não '
        'avaliado explícito foi implementado: o registro grava NAO_AVALIADO ou AVALIADO, exposto na API '
        'e sinalizado na interface. M.')

    # ------------------------------------------------------------------
    # 9. Sumario: entrada da nova secao 9.7
    # ------------------------------------------------------------------
    linha96 = achar(doc, '9.6 Evidências antes do artigo')
    nova = copy.deepcopy(linha96._p)
    linha96._p.addnext(nova)
    p_nova = docx.text.paragraph.Paragraph(nova, linha96._parent)
    p_nova.runs[0].text = '9.7 Casos de segurança do paciente\t'
    for extra in p_nova.runs[1:]:
        extra.text = ''
    p_nova.runs[-1].text = '34'

    doc.save(str(SAIDA))
    print('documentacao atualizada ->', SAIDA)


if __name__ == '__main__':
    main()
