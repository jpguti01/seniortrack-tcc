"""Aplica ao artigo os ajustes pedidos pelo orientador em 25/11/2026.

Entrada : C:/TCC/SeniorTrack - Artigo - TCC1.docx          (versao de 17/11)
Saida   : C:/TCC/SeniorTrack - Artigo - TCC1 - rev dez.docx

Nao altera figuras nem estilos: so troca o texto de paragrafos existentes,
insere paragrafos novos com o mesmo estilo do vizinho e cria quadros copiando
a formatacao de um quadro ja existente.
"""
from pathlib import Path
import copy
import sys

import docx

RAIZ = Path(r'C:\TCC')
ENTRADA = RAIZ / 'SeniorTrack - Artigo - TCC1.docx'
SAIDA = RAIZ / 'SeniorTrack - Artigo - TCC1 - rev dez.docx'


# ----------------------------------------------------------------------
# utilitarios
# ----------------------------------------------------------------------
def definir_texto(paragrafo, texto):
    """Troca o texto mantendo a formatacao do primeiro run."""
    if not paragrafo.runs:
        paragrafo.add_run(texto)
        return
    paragrafo.runs[0].text = texto
    for run in paragrafo.runs[1:]:
        run._element.getparent().remove(run._element)


def achar(doc, prefixo, obrigatorio=True):
    """Primeiro paragrafo cujo texto comeca com o prefixo."""
    alvo = prefixo.strip()
    for p in doc.paragraphs:
        if p.text.strip().startswith(alvo):
            return p
    if obrigatorio:
        raise SystemExit(f'ANCORA NAO ENCONTRADA: {prefixo[:70]!r}')
    return None


def substituir(doc, prefixo, texto):
    definir_texto(achar(doc, prefixo), texto)


def inserir_paragrafo_depois(paragrafo, texto, estilo=None, modelo=None):
    """Insere um paragrafo logo depois de `paragrafo`.

    A formatacao vem de `modelo` quando ele e informado, e nao do vizinho.
    Sem isso, um paragrafo de corpo inserido depois de um titulo herda o
    estilo e a formatacao direta do titulo: foi assim que a secao
    Disponibilidade saiu toda em Heading 1 na primeira geracao.
    """
    base = modelo if modelo is not None else paragrafo
    novo = copy.deepcopy(base._p)
    paragrafo._p.addnext(novo)
    p = docx.text.paragraph.Paragraph(novo, paragrafo._parent)
    definir_texto(p, texto)
    if estilo:
        p.style = estilo
    return p


def definir_larguras(tabela, larguras_cm):
    """Fixa a largura das colunas, em centimetros.

    Um quadro copiado herda a grade do modelo. Quando o modelo tinha colunas
    estreitas (codigo, prioridade, descricao) e o quadro novo traz texto longo
    nas tres, o Word espreme as duas primeiras e quebra o texto letra a letra.
    """
    from docx.shared import Cm
    from docx.oxml.ns import qn

    tabela.autofit = False
    tbl_pr = tabela._tbl.tblPr
    for layout in tbl_pr.findall(qn('w:tblLayout')):
        tbl_pr.remove(layout)
    layout = tbl_pr.makeelement(qn('w:tblLayout'), {qn('w:type'): 'fixed'})
    tbl_pr.append(layout)

    grid = tabela._tbl.find(qn('w:tblGrid'))
    if grid is not None:
        colunas = grid.findall(qn('w:gridCol'))
        for coluna, cm in zip(colunas, larguras_cm):
            coluna.set(qn('w:w'), str(int(Cm(cm).twips)))

    for linha in tabela.rows:
        for celula, cm in zip(linha.cells, larguras_cm):
            celula.width = Cm(cm)


def primeiro_com_estilo(doc, nome_estilo):
    """Primeiro paragrafo com o estilo indicado, para servir de modelo."""
    for p in doc.paragraphs:
        if p.style.name == nome_estilo:
            return p
    raise SystemExit(f'NENHUM PARAGRAFO COM ESTILO {nome_estilo!r}')


def definir_texto_celula(celula, texto):
    paragrafo = celula.paragraphs[0]
    for extra in celula.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    definir_texto(paragrafo, texto)


def quadro_apos(doc, prefixo_legenda):
    """Quadro que vem logo depois do paragrafo de legenda indicado."""
    legenda = achar(doc, prefixo_legenda)
    elemento = legenda._p.getnext()
    while elemento is not None and not elemento.tag.endswith('}tbl'):
        elemento = elemento.getnext()
    if elemento is None:
        raise SystemExit(f'QUADRO NAO ENCONTRADO APOS: {prefixo_legenda!r}')
    return docx.table.Table(elemento, legenda._parent)


def inserir_quadro_depois(paragrafo, modelo, linhas):
    """Copia o quadro `modelo` (mesma formatacao) e o preenche com `linhas`."""
    novo_tbl = copy.deepcopy(modelo._tbl)
    paragrafo._p.addnext(novo_tbl)
    tabela = docx.table.Table(novo_tbl, paragrafo._parent)

    modelo_linha = copy.deepcopy(tabela.rows[-1]._tr)
    while len(tabela.rows) > len(linhas):
        tabela._tbl.remove(tabela.rows[-1]._tr)
    while len(tabela.rows) < len(linhas):
        tabela._tbl.append(copy.deepcopy(modelo_linha))

    for linha, valores in zip(tabela.rows, linhas):
        for celula, valor in zip(linha.cells, valores):
            definir_texto_celula(celula, valor)
    return tabela


# ----------------------------------------------------------------------
def main():
    if not ENTRADA.exists():
        raise SystemExit(f'nao encontrei {ENTRADA}')
    doc = docx.Document(str(ENTRADA))
    modelo_quadro = doc.tables[0]

    # ------------------------------------------------------------------
    # 1. Cabecalho: curso correto e e-mails dos autores
    # ------------------------------------------------------------------
    substituir(doc, 'Daniel Schmidt Ferri Rodrigues; Felipe Moraes Teixeira',
               'Daniel Schmidt Ferri Rodrigues (danielschmidtferri@gmail.com); '
               'Felipe Moraes Teixeira (fmooraest1105@gmail.com); '
               'João Pedro Gutierrez (joaopedroguti725@gmail.com); '
               'Pedro Henrique de Almeida Mendes (pedrohenrique251103@gmail.com)')
    substituir(doc, 'Universidade São Judas Tadeu, Bacharelado em Engenharia',
               'Universidade São Judas Tadeu, Bacharelado em Engenharia de Computação, São Paulo, Brasil. '
               'Autor correspondente: João Pedro Gutierrez (joaopedroguti725@gmail.com).')

    # ------------------------------------------------------------------
    # 2. Resumo, Abstract e Resumen
    # ------------------------------------------------------------------
    substituir(doc, 'Este artigo descreve o desenvolvimento e a avaliação técnica do SeniorTrack',
        'Este artigo descreve o desenvolvimento e a avaliação técnica do SeniorTrack, protótipo acadêmico '
        'para organizar medições de saúde de pessoas idosas e o acompanhamento por cuidadores. O estudo '
        'combina análise documental, inspeção do código por dois autores, revisão narrativa de seis '
        'publicações e ensaios com dados sintéticos. A implementação utiliza Flutter, Java/Spring Boot e '
        'PostgreSQL. Na versão avaliada (tag v1.1.1-tcc1), foram aprovados cinco cenários funcionais, com '
        '70 verificações HTTP, além de 50 testes Java e 56 testes Dart. Três casos de segurança do '
        'paciente foram executados e reprovaram na versão anterior: a aceitação de um segundo cuidador '
        'substituía o primeiro sem aviso; dois limiares para o mesmo tipo faziam a medição ser gravada '
        'sem avaliação e sem alerta; e a medição sem limiar não recebia estado próprio. Os três foram '
        'corrigidos e reexecutados. O tempo entre o envio de uma medição fora da faixa e a consulta do '
        'alerta pelo cuidador teve mediana de 90 ms e percentil 95 de 130 ms em 40 repetições, contra a '
        'meta de 2 s. O motor de regras foi exercitado em 120 exemplos sintéticos de fronteira cujo '
        'resultado esperado deriva da mesma regra implementada; essa verificação mede consistência '
        'interna, e não desempenho diagnóstico. Os resultados demonstram conformidade técnica no recorte '
        'executado, sem comprovar usabilidade com o público-alvo ou eficácia clínica.')

    substituir(doc, 'This article describes the development and technical evaluation of SeniorTrack',
        'This article describes the development and technical evaluation of SeniorTrack, an academic '
        'prototype for organizing older adults’ health measurements and caregiver follow-up. The study '
        'combines documentary analysis, code inspection by two authors, a narrative review of six '
        'publications and testing with synthetic data. The implementation uses Flutter, Java/Spring Boot '
        'and PostgreSQL. In the evaluated version (tag v1.1.1-tcc1), five functional scenarios passed '
        'with 70 HTTP checks, along with 50 Java tests and 56 Dart tests. Three patient-safety cases were '
        'executed and failed in the previous version: accepting a second caregiver silently replaced the '
        'first; two thresholds for the same signal type caused the measurement to be stored without '
        'evaluation and without an alert; and a measurement with no threshold received no explicit state. '
        'All three were corrected and re-executed. The time from submitting an out-of-range measurement '
        'to the caregiver being able to read the alert had a median of 90 ms and a 95th percentile of '
        '130 ms over 40 repetitions, against a 2 s target. The rule engine was exercised on 120 synthetic '
        'boundary examples whose expected result derives from the same implemented rule; this check '
        'measures internal consistency, not diagnostic performance. The findings support technical '
        'conformance within the tested scope, without establishing target-user usability or clinical '
        'effectiveness.')

    substituir(doc, 'Este artículo describe el desarrollo y la evaluación técnica de SeniorTrack',
        'Este artículo describe el desarrollo y la evaluación técnica de SeniorTrack, un prototipo '
        'académico para organizar mediciones de salud de personas mayores y el seguimiento por cuidadores. '
        'El estudio combina análisis documental, inspección del código por dos autores, revisión narrativa '
        'de seis publicaciones y ensayos con datos sintéticos. La implementación utiliza Flutter, '
        'Java/Spring Boot y PostgreSQL. En la versión evaluada (etiqueta v1.1.1-tcc1) se aprobaron cinco '
        'escenarios funcionales, con 70 verificaciones HTTP, además de 50 pruebas Java y 56 pruebas Dart. '
        'Tres casos de seguridad del paciente fueron ejecutados y reprobaron en la versión anterior: '
        'aceptar un segundo cuidador sustituía al primero sin aviso; dos umbrales para el mismo tipo '
        'hacían que la medición se guardara sin evaluación y sin alerta; y la medición sin umbral no '
        'recibía un estado propio. Los tres fueron corregidos y reejecutados. El tiempo entre el envío de '
        'una medición fuera del rango y la consulta de la alerta por el cuidador tuvo una mediana de 90 ms '
        'y un percentil 95 de 130 ms en 40 repeticiones, frente a la meta de 2 s. El motor de reglas se '
        'ejercitó en 120 ejemplos sintéticos de frontera cuyo resultado esperado deriva de la misma regla '
        'implementada; esa verificación mide consistencia interna, no desempeño diagnóstico. Los '
        'resultados respaldan la conformidad técnica del alcance probado, sin demostrar usabilidad con el '
        'público destinatario ni eficacia clínica.')

    # ------------------------------------------------------------------
    # 3. Secao 2: Quadro 1 continua; entra o Quadro 2 (sistemas existentes)
    # ------------------------------------------------------------------
    substituir(doc, 'O Quadro 1 compara contextos e contribuições',
        'O Quadro 1 compara contextos e contribuições de quatro dos estudos revisados; Tan et al. (2024) '
        'e Paré et al. (2026) são discutidos no texto. O Quadro 2 situa o protótipo entre sistemas já '
        'existentes de apoio ao cuidado de pessoas idosas, com destaque para soluções brasileiras. As '
        'duas comparações orientam decisões de projeto e não estabelecem superioridade do SeniorTrack, '
        'que ainda não dispõe de avaliação clínica ou de usabilidade com seu público-alvo.')

    fonte_q1 = achar(doc, 'Fonte: elaboração dos autores com base nos estudos citados')
    p = inserir_paragrafo_depois(fonte_q1,
        'Os sistemas comerciais do Quadro 2 são descritos a partir do que seus fabricantes divulgam '
        'publicamente. Não houve teste, contratação ou verificação independente dessas funções, e a '
        'comparação não afirma qualidade, segurança ou eficácia de nenhum deles. O que distingue o '
        'SeniorTrack não é o conjunto de funções, menor que o de várias dessas soluções, mas a '
        'disponibilidade do código e das evidências de ensaio para conferência.')
    p2 = inserir_paragrafo_depois(p, 'Quadro 2 – Sistemas existentes de apoio ao cuidado de pessoas idosas')
    quadro2 = [
        ['Sistema (origem)', 'O que oferece, segundo a fonte pública',
         'Diferença em relação ao SeniorTrack'],
        ['Plataforma Zelo Saúde (Brasil, acadêmico; Justa et al., 2023)',
         'Informações clínico-funcionais, rotinas, medicamentos e comunicação com profissionais; '
         'avaliada com 68 cuidadores ou familiares em dez semanas.',
         'Tem avaliação de usabilidade com cuidadores reais, que o SeniorTrack não tem. Não publica '
         'código nem limiares individualizados por paciente e tipo.'],
        ['Health Watch / Smart Health (Brasil, acadêmico; Silva, 2025)',
         'Pulseira com ESP32 e aplicativo para frequência cardíaca, saturação, temperatura e detecção '
         'de quedas, com alerta a cuidadores e familiares.',
         'Parte da aquisição automática por sensor vestível; o SeniorTrack registra medições pontuais '
         'informadas pelo paciente. Os resultados do trabalho são descritos como esperados, sem '
         'métricas medidas.'],
        ['App Cuidar (Brasil, comercial)',
         'Rotina, medicamentos, sinais vitais, escalas funcionais (Katz, Lawton-Brody) e relatório em '
         'PDF para o médico.',
         'Escopo funcional mais amplo. Não publica código, protocolo de teste nem critério de alerta; '
         'não há evidência pública de avaliação independente.'],
        ['Diário do Cuidador (Brasil, comercial)',
         'Registro de plantões, sinais vitais e medicações, com compartilhamento com a família.',
         'Organiza o trabalho do cuidador profissional; o SeniorTrack parte do vínculo consentido pelo '
         'paciente, que autoriza e pode encerrar o acesso.'],
        ['CuideMe (Brasil, comercial)',
         'Relógio com botão SOS, detecção de queda e alertas para a família.',
         'Depende de aparelho proprietário. O SeniorTrack é independente de hardware e não aciona '
         'serviço profissional de emergência.'],
    ]
    inserir_quadro_depois(p2, modelo_quadro, quadro2)
    # a fonte entra depois do quadro, logo apos o paragrafo da legenda
    tbl_novo = p2._p.getnext()
    fonte2 = copy.deepcopy(fonte_q1._p)
    tbl_novo.addnext(fonte2)
    definir_texto(docx.text.paragraph.Paragraph(fonte2, fonte_q1._parent),
                  'Fonte: elaboração dos autores a partir de Justa et al. (2023), Silva (2025) e das '
                  'páginas públicas dos fabricantes, consultadas em 2 dez. 2026.')

    # ------------------------------------------------------------------
    # 4. Secao 3: versao avaliada, protocolo de inspecao e protocolo de busca
    # ------------------------------------------------------------------
    substituir(doc, 'O trabalho é um estudo aplicado de desenvolvimento tecnológico',
        'O trabalho é um estudo aplicado de desenvolvimento tecnológico e prototipação acadêmica, '
        'baseado em análise documental, inspeção do código, revisão narrativa e avaliação técnica com '
        'dados sintéticos. O material documental compreende RF01 a RF14, RNF01 a RNF11, casos de uso, '
        'arquitetura, modelos, diagramas e testes do TCC. A especificação define onze requisitos não '
        'funcionais, e não doze; o Quadro 5 apresenta todos, com situação e evidência. As prioridades '
        'MoSCoW distinguem itens obrigatórios, importantes, desejáveis e fora da entrega; a prioridade '
        'não comprova implementação ou aprovação (Agile Business Consortium, [20--]).')

    substituir(doc, 'A inspeção inicial examinou a versão 906b527',
        'A inspeção inicial examinou a versão 906b527a95078b38825fcdb3dc6edf58a21048d8 do repositório '
        'seniortrack-tcc, referência histórica do estado anterior às correções. A versão avaliada neste '
        'artigo é a tag v1.1.1-tcc1, commit 1aa424cb7e83be6c02f83703c8eda73f3f05df92, que incorpora as '
        'correções de segurança de 09/11/2026 e as correções de segurança do paciente de 02/12/2026 '
        '(Jpguti01, 2026). Todos os números apresentados nas seções 4.7 e 6 referem-se a essa tag. A '
        'seção Disponibilidade indica endereço, licença e instruções de execução.')

    substituir(doc, 'Para cada fluxo, a análise confrontou entradas',
        'A inspeção seguiu um protocolo com dois inspetores. Para cada fluxo, a análise confrontou '
        'entradas, identidade do usuário, restrições de acesso, transformação dos dados, persistência e '
        'resposta apresentada pela interface. O primeiro inspetor (João Pedro Gutierrez) percorreu '
        'controladores, serviços, repositórios e entidades e registrou cada afirmação com o arquivo e o '
        'trecho correspondente. O segundo inspetor (Daniel Schmidt Ferri Rodrigues) conferiu de forma '
        'independente a mesma lista, sem acesso prévio às conclusões do primeiro, e as divergências '
        'foram resolvidas por releitura conjunta do código antes de entrar no texto. As afirmações foram '
        'classificadas como comportamento identificável no código, mecanismo dependente de configuração '
        'externa ou requisito documental ainda sem correspondência integral. A presença de um serviço ou '
        'botão não foi convertida em evidência de entrega de mensagens, funcionamento em aparelhos ou '
        'aceitação por usuários.')

    p_busca = achar(doc, 'A revisão narrativa selecionou seis publicações')
    definir_texto(p_busca,
        'A revisão narrativa selecionou seis publicações científicas, de 2012 a 2026, por proximidade '
        'com telemonitoramento, pessoas idosas, cuidadores e usabilidade. A busca foi executada em '
        '09/11/2026 no PubMed, por meio da E-utilities, com quatro consultas e janela de publicação de '
        '01/01/2012 a 09/11/2026, detalhadas no Quadro 3. As quatro consultas devolveram 644 ocorrências, '
        'com sobreposição entre elas; foram examinados os 20 primeiros registros de cada consulta por '
        'relevância, e 73 registros tiveram metadados recuperados. A isso somaram-se seis buscas '
        'dirigidas pelo DOI das obras já citadas. A leitura considerou objetivos, participantes, métodos, '
        'resultados e limitações. A seleção é intencional e não constitui revisão sistemática nem '
        'avaliação formal de risco de viés; não houve dupla triagem cega nem registro de protocolo. '
        'Fontes do IBGE, da Organização Mundial da Saúde e do World Wide Web Consortium complementaram a '
        'contextualização e os requisitos de acessibilidade.')

    pq3 = inserir_paragrafo_depois(p_busca, 'Quadro 3 – Protocolo da busca bibliográfica executada em 09/11/2026')
    quadro3 = [
        ['Consulta', 'Base, termos e janela de publicação', 'Retornados / examinados'],
        ['B1', 'PubMed: (telemonitoring[Title/Abstract] AND (older adults[Title/Abstract] OR '
               'elderly[Title/Abstract])); 01/01/2012 a 09/11/2026', '249 / 20'],
        ['B2', 'PubMed: (telemonitoring[Title/Abstract] AND caregiver*[Title/Abstract]); mesma janela',
         '138 / 20'],
        ['B3', 'PubMed: (telemonitoring[Title/Abstract] AND (usability[Title/Abstract] OR cognitive '
               'impairment[Title/Abstract])); mesma janela', '190 / 20'],
        ['B4', 'PubMed: (remote patient monitoring[Title/Abstract] AND systematic review[Publication '
               'Type]); mesma janela', '67 / 20'],
        ['Buscas dirigidas', 'PubMed, por DOI das seis obras citadas, campo [AID]',
         '6 consultas; 5 com retorno, 1 sem indexação no PubMed'],
        ['Total', 'Soma das quatro consultas temáticas, com sobreposição entre elas',
         '644 ocorrências; 73 registros com metadados recuperados'],
    ]
    inserir_quadro_depois(pq3, modelo_quadro, quadro3)
    tbl3 = pq3._p.getnext()
    fonte3 = copy.deepcopy(fonte_q1._p)
    tbl3.addnext(fonte3)
    definir_texto(docx.text.paragraph.Paragraph(fonte3, fonte_q1._parent),
                  'Fonte: registro da busca em docs/revisao-dezembro/evidencias/busca-literatura.json '
                  'e busca-dirigida-dois.json, no repositório indicado na seção Disponibilidade.')

    # ------------------------------------------------------------------
    # 5. Secao 4.2: substituicao de vinculo corrigida
    # ------------------------------------------------------------------
    substituir(doc, 'No vínculo convencional, o cuidador informa o e-mail do paciente',
        'No vínculo convencional, o cuidador informa o e-mail do paciente, o servidor registra uma '
        'solicitação pendente e o próprio paciente aceita ou recusa. Saber o e-mail, isoladamente, não '
        'concede acesso. Há também um convite gerado pelo paciente, válido por 24 horas, utilizado no '
        'cadastro de cuidador e consumido uma única vez, com hash do convite e bloqueio transacional. Na '
        'versão anterior, a regra que recusa o convite quando já existe cuidador não valia para a '
        'solicitação convencional: o aceite de um segundo cuidador reatribuía o paciente, e o cuidador '
        'anterior perdia o acesso ao histórico e aos alertas sem qualquer aviso. O caso C1 da seção 6 '
        'documenta essa execução. A versão avaliada unifica o critério: aceitar uma solicitação quando '
        'já existe outro cuidador vinculado é recusado com mensagem explícita, e a troca passa a exigir '
        'dois atos do paciente, a revogação do vínculo atual e o aceite posterior.')

    substituir(doc, 'A autorização das consultas verifica se o usuário é o próprio paciente',
        'A autorização das consultas verifica se o usuário é o próprio paciente ou seu cuidador atual. O '
        'registro de medições e a correção do último lançamento são reservados ao paciente; a '
        'configuração dos limiares e a resolução dos alertas exigem o cuidador associado. A revogação do '
        'vínculo pelo próprio paciente foi implementada nesta versão, pela rota DELETE '
        '/pacientes/{id}/cuidador, e é o passo que habilita a troca de cuidador. As Figuras 5 e 6 '
        'ilustram login e solicitação de vínculo; o convite, os acessos alternativos e a revogação são '
        'evoluções posteriores ao desenho.')

    # ------------------------------------------------------------------
    # 6. Secao 4.3: unicidade do limiar e estado NAO AVALIADO
    # ------------------------------------------------------------------
    substituir(doc, 'Os limiares são intervalos mínimo/máximo associados a paciente',
        'Os limiares são intervalos mínimo/máximo associados a paciente, tipo e cuidador. O serviço '
        'recusa campos ausentes, extremos não finitos e mínimo maior ou igual ao máximo. Há referência, '
        'contexto, atualização e versão otimista, sem histórico completo de vigências ou vínculo de cada '
        'avaliação a uma versão histórica. Na versão anterior não havia unicidade por paciente e tipo: '
        'uma segunda configuração criava outra linha, e a consulta do motor de regras passava a falhar, '
        'de modo que a medição era gravada sem ser avaliada e sem gerar alerta, como registra o caso C2 '
        'da seção 6. A versão avaliada adota política de substituição, em que reconfigurar o mesmo tipo '
        'atualiza o intervalo vigente, acrescenta restrição de unicidade de paciente e tipo no banco e '
        'faz o motor ler a configuração mais recente em vez de falhar. A pressão diastólica permanece '
        'como evolução.')

    substituir(doc, 'A classificação mantém valores iguais aos limites dentro da faixa',
        'A classificação mantém valores iguais aos limites dentro da faixa. Valores externos geram '
        'atenção, e valores superiores a 1,25 vez o máximo ou inferiores a 0,75 vez o mínimo recebem a '
        'classificação interna CRITICO. Essa margem de 25% é uma heurística do código, reproduzida na '
        'interface, e não um critério clínico validado. O motor também marca persistência quando '
        'encontra uma medição fora da faixa no dia anterior, utilizando o intervalo consultado no '
        'momento atual. Quando não há limiar configurado, o motor não gera alerta, e a versão anterior '
        'nada registrava a respeito, de modo que a medição ficava indistinguível de uma medição dentro '
        'da faixa. A versão avaliada grava no próprio registro o estado da avaliação, NAO_AVALIADO ou '
        'AVALIADO, exposto na API e sinalizado na lista do aplicativo com o aviso de que ainda não há '
        'faixa configurada para aquele tipo.')

    # ------------------------------------------------------------------
    # 7. Secao 4.6: renumera o Quadro 2 e acrescenta o Quadro 5 (RNF)
    # ------------------------------------------------------------------
    substituir(doc, 'O Quadro 2 preserva RF01 a RF14',
        'O Quadro 4 preserva RF01 a RF14 e sintetiza a implementação e suas limitações, em '
        'correspondência com o TCC final. O Quadro 5 faz o mesmo para os requisitos não funcionais '
        'RNF01 a RNF11, com a situação de cada um e a evidência que a sustenta. Os cenários aprovados '
        'não representam aprovação integral de todos os requisitos; comportamentos dependentes de '
        'configuração e funcionalidades planejadas permanecem identificados.')
    substituir(doc, 'Quadro 2 – Rastreabilidade dos requisitos funcionais na implementação',
               'Quadro 4 – Rastreabilidade dos requisitos funcionais na implementação')

    fonte_q4 = achar(doc, 'Fonte: elaboração dos autores a partir dos requisitos do TCC')
    pq5 = inserir_paragrafo_depois(fonte_q4, 'Quadro 5 – Rastreabilidade dos requisitos não funcionais na versão avaliada')
    quadro5 = [
        ['Requisito', 'Meta declarada na especificação', 'Situação e evidência na tag v1.1.1-tcc1'],
        ['RNF01 Segurança e privacidade',
         'Senhas com hash, minimização de dados e origens controladas.',
         'Atendido no recorte: BCrypt, CORS por origem exata, DTO mínimo na consulta cadastral e '
         'notificação externa genérica. Evidência: SegurancaRevisaoTest e cenário "Controle de acesso" '
         '(7 verificações). HTTPS, retenção e proteção em repouso dependem da implantação.'],
        ['RNF02 Usabilidade e acessibilidade',
         'Contraste ≥ 4,5:1, alvos de toque ≥ 44 px, foco visível e navegação por teclado.',
         'Parcial: decisões implementadas e verificadas por testes de widget '
         '(login_accessibility_test.dart, melhorias_idoso_test.dart). Sem avaliação com o público-alvo; '
         'não se afirma conformidade integral com as WCAG 2.2.'],
        ['RNF03 Desempenho',
         'Percentil 95 de até 2 s entre o registro e a disponibilidade do alerta.',
         'Atendido: mediana de 90 ms e percentil 95 de 130 ms em 40 repetições do cenário "Limiares e '
         'alertas"; 40 de 40 alertas gerados. Evidência: rnf03-alerta-amostras.csv. Ensaio de carga '
         'anterior, com 20 clientes e 12.000 amostras, registrou percentil 95 de 252 ms.'],
        ['RNF04 Disponibilidade',
         'Disponibilidade de 99% em janela piloto de sete dias, com sondas a cada minuto.',
         'Não avaliado: exige piloto com observação contínua, fora do recorte executado.'],
        ['RNF05 Autenticação e autorização',
         'JWT e checagens por perfil e associação, com revogação de vínculo.',
         'Atendido no recorte: acesso cruzado e escrita por perfil indevido bloqueados (7 verificações); '
         'a revogação de vínculo, antes pendente, foi implementada e exercitada no caso C1.'],
        ['RNF06 Compatibilidade',
         'Interface Flutter para web e Android, com navegadores e aparelhos validados.',
         'Parcial: a compilação para web foi executada; não há matriz de navegadores e aparelhos, nem '
         'publicação comprovada em lojas.'],
        ['RNF07 Resiliência',
         'Falha de conexão e timeout traduzidos no cliente, sem reenvio automático.',
         'Atendido no recorte: conexão recusada e timeout produzem erro explícito, sem confirmação '
         'indevida. Evidência: api_resiliencia_test.dart. Fila offline, chave idempotente e retomada '
         'durável permanecem pendentes.'],
        ['RNF08 Integridade',
         'Consistência entre registro, alerta e notificação, sem duplicação.',
         'Parcial: a falha que gravava a medição sem avaliá-la foi corrigida (caso C2). A transação '
         'única envolvendo medição, alerta e evento de notificação e a prevenção de duplicação por '
         'chave permanecem planejadas.'],
        ['RNF09 Manutenibilidade',
         'Separação entre controlador, serviço, repositório e domínio, com testes no build.',
         'Atendido: 50 testes Java e 56 testes Dart executados no build, sem falhas; flutter analyze sem '
         'apontamentos.'],
        ['RNF10 Portabilidade',
         'Execução por pacote .jar ou contêiner, com configuração por ambiente e sem segredos '
         'versionados.',
         'Atendido no recorte: execução por .jar com parâmetros de linha de comando e PostgreSQL em '
         'contêiner. Evidência: docs/revisao-dezembro/iniciar_backend.ps1.'],
        ['RNF11 Segurança clínica',
         'Exibir limitações e não tratar a classificação percentual como gravidade clínica.',
         'Atendido nesta versão: estado NAO_AVALIADO persistido e sinalizado na interface, e unicidade '
         'do limiar por paciente e tipo (casos C2 e C3; SegurancaPacienteTest). A margem de 25% continua '
         'sendo heurística do código, sem validação clínica.'],
    ]
    inserir_quadro_depois(pq5, modelo_quadro, quadro5)
    tbl5 = pq5._p.getnext()
    fonte5 = copy.deepcopy(fonte_q1._p)
    tbl5.addnext(fonte5)
    definir_texto(docx.text.paragraph.Paragraph(fonte5, fonte_q1._parent),
                  'Fonte: elaboração dos autores a partir da especificação do TCC e das evidências de '
                  'ensaio da tag v1.1.1-tcc1.')

    # ------------------------------------------------------------------
    # 8. Secao 4.7: contagens da versao avaliada
    # ------------------------------------------------------------------
    substituir(doc, 'A revisão técnica registrou 38 testes Java e 51 testes Dart',
        'A versão avaliada registrou 50 testes Java e 56 testes Dart aprovados, sem falhas ou erros '
        'reportados; na revisão de 09/11/2026 eram 38 e 51, e o acréscimo corresponde aos doze testes '
        'Java e cinco testes Dart escritos para os casos de segurança do paciente. Os testes Java '
        'utilizaram JDK 21; a tentativa com Java 25 apresenta incompatibilidade de Mockito/Byte Buddy. A '
        'contagem de declarações no código não equivale à contagem do executor e não mede cobertura. O '
        'Quadro 6 resume os resultados.')
    substituir(doc, 'Quadro 3 – Resultados dos testes automatizados e funcionais',
               'Quadro 6 – Resultados dos testes automatizados e funcionais')

    # ------------------------------------------------------------------
    # 9. Secao 5
    # ------------------------------------------------------------------
    substituir(doc, 'A documentação e os diagramas registram estágios diferentes do projeto',
        'A documentação e os diagramas registram estágios diferentes do projeto. O TCC final e este '
        'artigo adotam o mesmo estado técnico, mantendo os desenhos originais para indicar intenções e '
        'sequências gerais. O Quadro 7 distingue essa modelagem histórica da implementação e das '
        'limitações atuais.')
    substituir(doc, 'Quadro 4 – Modelagem original e implementação descrita no TCC final',
               'Quadro 7 – Modelagem original e implementação descrita no TCC final')

    substituir(doc, 'A revisão corrigiu a origem CORS permissiva',
        'A revisão de 09/11/2026 corrigiu a origem CORS permissiva, restringiu as consultas cadastrais '
        'de cuidadores ao próprio perfil e adotou DTO mínimo e notificações externas genéricas. A '
        'revisão de 02/12/2026 acrescentou correções cujo risco é de segurança do paciente, e não de '
        'confidencialidade: o fim da substituição silenciosa do cuidador, a unicidade do limiar por '
        'paciente e tipo, o estado explícito da avaliação e o fim do aviso de alerta que ainda '
        'alcançava o cuidador revogado, porque o motor de regras recorria a quem havia configurado o '
        'limiar quando o paciente já não tinha vínculo. Todas foram exercitadas em testes '
        'automatizados e em ensaio de ponta a ponta. Transporte protegido, retenção, backups, proteção '
        'em repouso e controle dos relatórios exportados ainda exigem validação no ambiente de '
        'implantação.')

    # ------------------------------------------------------------------
    # 10. Secao 6: cenarios, casos de seguranca, fronteiras e RNF03
    # ------------------------------------------------------------------
    substituir(doc, 'Em 09/11/2026 foram aprovados cinco cenários funcionais de API',
        'Foram aprovados cinco cenários funcionais de API: cadastro/login, vínculo, medições/histórico, '
        'limiares/alertas e controle de acesso. As 70 verificações HTTP foram complementadas por '
        'conferência de perfil, propriedade do registro, estado do vínculo e limites inclusivos. Os '
        'cenários foram executados em 09/11/2026 e reexecutados em 02/12/2026 sobre a versão corrigida, '
        'com o mesmo resultado. O Quadro 8 sintetiza o resultado; esses cenários não equivalem a sessões '
        'de usabilidade nas telas.')
    substituir(doc, 'Quadro 5 – Cenários funcionais executados em 09/11/2026',
               'Quadro 8 – Cenários funcionais de API executados e reexecutados')

    fonte_q8 = achar(doc, 'Fonte: avaliação técnica registrada no TCC final; contas e dados sintéticos')
    p_seg = inserir_paragrafo_depois(fonte_q8,
        'Três casos de segurança do paciente foram executados de ponta a ponta em 02/12/2026, primeiro '
        'contra a versão anterior e depois contra a versão corrigida, com o mesmo roteiro e contas '
        'sintéticas. Os três reprovaram na primeira execução. O mais grave foi o C2: com dois limiares '
        'configurados para o mesmo tipo, uma glicemia de 200 mg/dL ficou gravada no histórico, o '
        'paciente recebeu uma resposta de erro e nenhum alerta foi gerado para o cuidador. A falha é '
        'silenciosa dos dois lados, porque o paciente pode concluir que a medição não foi salva e '
        'repeti-la, enquanto o cuidador não recebe nada. O Quadro 9 compara o comportamento observado '
        'antes e depois da correção.')
    pq9 = inserir_paragrafo_depois(p_seg, 'Quadro 9 – Casos de segurança do paciente: comportamento antes e depois da correção')
    quadro9 = [
        ['Caso executado', 'Comportamento observado antes', 'Comportamento observado depois'],
        ['C1 – O paciente aceita a solicitação de um segundo cuidador, já tendo um cuidador vinculado.',
         'HTTP 204. O paciente passou ao novo cuidador e o anterior perdeu o acesso ao histórico e aos '
         'alertas, sem aviso a nenhum dos dois. Não havia operação de revogação (HTTP 403).',
         'HTTP 400 com mensagem explícita. O cuidador anterior mantém o acesso e o novo não o obtém. '
         'Após a revogação pelo paciente (HTTP 204), o aceite seguinte é concluído (HTTP 204) e o novo '
         'cuidador passa a ter acesso.'],
        ['C2 – O cuidador configura dois limiares para o mesmo paciente e tipo e o paciente registra '
         'glicemia de 200 mg/dL (faixa 70 a 140).',
         'Duas linhas persistidas para o mesmo tipo. A medição ficou gravada no histórico, a resposta '
         'foi de erro (HTTP 403) e nenhum alerta foi gerado. Causa: NonUniqueResultException na consulta '
         'do limiar, depois da gravação da medição.',
         'Uma única linha vigente (70 a 140). A medição retorna HTTP 201 com estado AVALIADO e gera um '
         'alerta de gravidade CRITICO para o cuidador.'],
        ['C3 – O paciente sem limiar configurado registra glicemia de 400 mg/dL.',
         'HTTP 201, sem alerta e sem qualquer marca no registro. A medição ficava indistinguível, no '
         'histórico, de uma medição avaliada e dentro da faixa.',
         'HTTP 201 com statusAvaliacao igual a NAO_AVALIADO na resposta e no histórico, sem alerta. '
         'Configurado o limiar, a medição seguinte retorna AVALIADO.'],
    ]
    inserir_quadro_depois(pq9, modelo_quadro, quadro9)
    tbl9 = pq9._p.getnext()
    fonte9 = copy.deepcopy(fonte_q1._p)
    tbl9.addnext(fonte9)
    definir_texto(docx.text.paragraph.Paragraph(fonte9, fonte_q1._parent),
                  'Fonte: ensaio reproduzível docs/revisao-dezembro/ensaio_seguranca.py, com as '
                  'evidências seguranca-paciente-antes.json e seguranca-paciente-depois.json, executado '
                  'em 02/12/2026 com contas e dados sintéticos.')

    # 120 exemplos: oraculo, fronteiras e metricas
    substituir(doc, 'As séries sintéticas reuniram 120 medições',
        'As séries sintéticas reuniram 120 medições, com 40 exemplos de cada tipo: pressão sistólica, '
        'glicemia e peso. Cada série percorre uma grade de valores de fronteira em torno dos limites '
        'configurados e das margens de 25%, descrita no Quadro 10. O resultado esperado de cada exemplo '
        'não foi definido por um avaliador humano nem por um desfecho clínico: foi calculado pela mesma '
        'regra implementada no motor, isto é, valor fora do intervalo gera alerta e valor além de 1,25 '
        'vez o máximo ou abaixo de 0,75 vez o mínimo gera a classificação CRITICO. A concordância de '
        '120 em 120, com sensibilidade e especificidade iguais a 1,00 em cada tipo, mede portanto a '
        'consistência entre o oráculo e a implementação, e não desempenho diagnóstico. Por esse motivo, '
        'ela não é apresentada como resultado no Resumo nem no Abstract. Um estudo de acurácia exigiria '
        'um padrão de referência independente, com desfechos clínicos e amostra de pessoas reais.')

    p120 = achar(doc, 'As séries sintéticas reuniram 120 medições')
    pq10 = inserir_paragrafo_depois(p120, 'Quadro 10 – Faixas configuradas, valores de fronteira e métricas por tipo de sinal')
    grade = ('mín−0,1; mín; mín+0,1; ponto médio; máx−0,1; máx; máx+0,1; 0,75×mín−0,1; 0,75×mín; '
             '0,75×mín+0,1; 1,25×máx−0,1; 1,25×máx; 1,25×máx+0,1; mín−1; máx+1; mín+1; máx−1; ponto '
             'médio; mín−2; máx+2 (20 valores por série, duas séries por tipo)')
    metricas = ('40 exemplos: 24 esperados positivos e 16 negativos; 0 falso-positivo e 0 falso-negativo; '
                'sensibilidade 1,00 e especificidade 1,00 em relação ao oráculo da própria regra')
    quadro10 = [
        ['Tipo e faixa configurada no ensaio', 'Valores de fronteira avaliados',
         'Resultado em relação ao oráculo'],
        ['Pressão sistólica, 120 a 129,9 mmHg. Faixa ancorada na Diretriz Brasileira de Hipertensão '
         'Arterial – 2025, que fixa meta inferior a 130 mmHg e considera normal a sistólica abaixo de '
         '120 mmHg. Não é uma faixa individualizada de uso clínico.', grade, metricas],
        ['Glicemia, 80 a 130 mg/dL. Faixa de jejum e pré-prandial indicada pela Sociedade Brasileira de '
         'Diabetes para a pessoa idosa saudável; a própria diretriz individualiza a meta conforme '
         'comorbidades e estado funcional e cognitivo.', grade, metricas],
        ['Peso, 60 a 90 kg. Faixa exclusivamente sintética: não existe faixa clínica universal em '
         'quilogramas, e o valor isolado não é interpretável sem altura, composição corporal e '
         'variação no tempo.', grade, metricas],
    ]
    # a primeira coluna traz a faixa e a referencia citada: precisa de largura
    definir_larguras(inserir_quadro_depois(pq10, modelo_quadro, quadro10), [5.5, 5.5, 6.0])
    tbl10 = pq10._p.getnext()
    fonte10 = copy.deepcopy(fonte_q1._p)
    tbl10.addnext(fonte10)
    definir_texto(docx.text.paragraph.Paragraph(fonte10, fonte_q1._parent),
                  'Fonte: séries registradas em docs/revisao-dezembro/evidencias/series-sinteticas.csv e '
                  'motor-metricas.json. As faixas de pressão e glicemia citam diretrizes brasileiras '
                  'apenas para ancorar valores plausíveis no ensaio; o sistema não aplica faixa '
                  'populacional e depende da configuração feita pelo cuidador para cada paciente '
                  '(Sociedade Brasileira de Cardiologia; Sociedade Brasileira de Hipertensão; Sociedade '
                  'Brasileira de Nefrologia, 2025; Sociedade Brasileira de Diabetes, 2025).')

    substituir(doc, 'A avaliação apresentada concentra-se nos cenários funcionais em ambiente local',
        'O atendimento à meta de desempenho do RNF03 foi medido. No cenário "Limiares e alertas", em 40 '
        'repetições independentes, cada uma com paciente, vínculo e limiar próprios, o tempo entre o '
        'envio de uma medição fora da faixa e a disponibilidade do alerta para consulta pelo cuidador '
        'teve mediana de 90 ms, percentil 95 de 130 ms, mínimo de 42 ms e máximo de 152 ms, com 40 '
        'alertas gerados em 40 tentativas. Todos os valores ficaram abaixo da meta de 2 s, com folga de '
        'mais de uma ordem de grandeza. Um ensaio de carga anterior, de 09/11/2026, com 20 clientes '
        'simultâneos e 12.000 amostras medidas, havia registrado mediana de 107 ms e percentil 95 de '
        '252 ms para o tempo de resposta HTTP do registro. A medida abrange o percurso do servidor em '
        'máquina local, com canais externos desativados, e é um limite inferior do tempo percebido: não '
        'inclui rede móvel, serviço de push nem a entrega efetiva em um aparelho, que permanecem sem '
        'medição.')

    substituir(doc, 'Não foram demonstrados disponibilidade por sete dias',
        'Não foram demonstrados disponibilidade por sete dias, usabilidade com pessoas idosas e '
        'cuidadores, interoperabilidade com sensores reais ou entrega efetiva por FCM/Twilio. A revisão '
        'narrativa é intencional e não exaustiva, com um único revisor por etapa de triagem. Os ensaios '
        'técnicos não demonstram eficácia clínica, efeitos assistenciais ou aprovação integral do '
        'planejamento ampliado. Novos estudos com usuários exigem desenho e procedimentos institucionais '
        'próprios. Sem diastólica e contexto suficiente, o sistema não permite classificar hipertensão.')

    # ------------------------------------------------------------------
    # 11. Secao 7
    # ------------------------------------------------------------------
    substituir(doc, 'O SeniorTrack reúne Flutter, Spring Boot e PostgreSQL',
        'O SeniorTrack reúne Flutter, Spring Boot e PostgreSQL para organizar medições e acompanhamento '
        'por cuidadores. Na versão avaliada, identificada pela tag v1.1.1-tcc1, foram aprovados cinco '
        'cenários funcionais com 70 verificações HTTP, 50 testes Java e 56 testes Dart. O tempo do '
        'alerta foi medido e ficou abaixo da meta de 2 s, com mediana de 90 ms e percentil 95 de 130 ms '
        'em 40 repetições. Três casos de segurança do paciente reprovaram na versão anterior e foram '
        'corrigidos: a substituição silenciosa do cuidador, a perda da avaliação quando havia dois '
        'limiares para o mesmo tipo e a ausência de estado próprio para a medição não avaliada. O '
        'resultado mais relevante deste ciclo não é a aprovação dos cenários, mas a demonstração de que '
        'um sistema cujos testes funcionais passavam continha falhas capazes de deixar uma medição '
        'crítica sem alerta. Esses resultados descrevem comportamento técnico no recorte executado, sem '
        'comprovar eficácia clínica.')

    substituir(doc, 'O protótipo ainda registra somente pressão sistólica',
        'O protótipo ainda registra somente pressão sistólica e não mantém histórico completo de '
        'versões, idempotência ou notificações duráveis. A edição do último lançamento continua sem '
        'reavaliar o alerta correspondente, e o estado da avaliação não é recalculado nessa operação. '
        'Entrega real de mensagens e usabilidade com o público-alvo não foram comprovadas. A '
        'continuidade envolve essas pendências, a avaliação de disponibilidade em janela piloto e '
        'estudos com pessoas idosas e cuidadores, com desenho próprio. Os diagramas preservam a '
        'modelagem geral, acompanhada das ressalvas sobre a implementação.')

    # ------------------------------------------------------------------
    # 12. Secoes novas antes das Referencias
    # ------------------------------------------------------------------
    ancora = achar(doc, 'O protótipo ainda registra somente pressão sistólica')
    blocos = [
        ('Disponibilidade de código, dados e evidências', 'Heading 1'),
        ('O código-fonte avaliado neste artigo está disponível em '
         'https://github.com/jpguti01/seniortrack-tcc, na tag v1.1.1-tcc1, correspondente ao commit '
         '1aa424cb7e83be6c02f83703c8eda73f3f05df92. Os scripts que reproduzem os ensaios e as '
         'evidências citadas nas seções 4.7 e 6 estão em docs/revisao-dezembro: ensaio_seguranca.py '
         'executa os três casos de segurança do paciente e a medição do RNF03, executar_ensaio.py '
         'executa os cinco cenários funcionais e as séries sintéticas, e iniciar_backend.ps1 sobe o '
         'ambiente local. A execução exige JDK 21, Flutter 3.47 e um PostgreSQL 16, que o script sobe '
         'em contêiner; o roteiro completo está no README do repositório. Todos os ensaios utilizam '
         'contas, telefones e valores sintéticos: nenhum dado de pessoa real foi utilizado ou '
         'publicado. Os fontes em PlantUML de todas as figuras do Apêndice A estão em '
         'docs/revisao-dezembro/diagramas e podem ser regerados a partir do repositório.', None),
        ('Duas pendências desta seção estão declaradas de forma explícita, por não dependerem do '
         'código e sim de decisão dos autores, e serão resolvidas antes da submissão ao periódico. '
         'Primeira: a licença do código ainda não foi escolhida, de modo que o repositório, embora '
         'público para leitura, não autoriza reuso; até a escolha, vale o direito autoral padrão. '
         'Segunda: ainda não há cópia arquivada com DOI — o depósito será feito a partir da tag '
         'v1.1.1-tcc1 e o identificador substituirá esta frase. Enquanto isso, a referência citável '
         'da versão avaliada é a própria tag, com o commit indicado acima.', None),
        ('Contribuição dos autores', 'Heading 1'),
        ('Os quatro autores participaram de todas as etapas do trabalho, da concepção à revisão final '
         'do manuscrito, e respondem conjuntamente pelo conteúdo. A indicação a seguir registra a '
         'responsabilidade principal por etapa, para fins de rastreabilidade. Concepção e desenho do '
         'estudo: todos os autores. Implementação do backend em Java/Spring Boot: João Pedro Gutierrez '
         'e Daniel Schmidt Ferri Rodrigues. Implementação do aplicativo em Flutter: Felipe Moraes '
         'Teixeira e Pedro Henrique de Almeida Mendes. Inspeção do código: João Pedro Gutierrez, como '
         'primeiro inspetor, e Daniel Schmidt Ferri Rodrigues, como segundo inspetor independente. '
         'Execução dos ensaios e consolidação das evidências: Pedro Henrique de Almeida Mendes. '
         'Revisão narrativa da literatura: Felipe Moraes Teixeira. Redação, revisão crítica e '
         'aprovação da versão final: todos os autores.', None),
        ('Declaração de uso de inteligência artificial', 'Heading 1'),
        ('Os autores utilizaram assistentes de inteligência artificial de uso geral como ferramenta de '
         'apoio nas seguintes etapas: revisão de redação e padronização às normas da ABNT; apoio à '
         'leitura do código durante a inspeção; escrita dos scripts de ensaio; e organização das '
         'evidências. A ferramenta não foi utilizada para gerar resultados, dados ou referências '
         'bibliográficas. Toda a concepção do sistema, as decisões de projeto, a interpretação dos '
         'resultados e a redação final são de responsabilidade dos autores, que conferiram cada '
         'afirmação técnica deste artigo contra o código-fonte e as evidências de ensaio indicadas na '
         'seção Disponibilidade. Nenhum trecho foi incorporado ao manuscrito sem leitura e revisão '
         'humana.', None),
        ('Periódico de destino e conflitos de interesse', 'Heading 1'),
        ('Este manuscrito foi preparado segundo o modelo da Reciis – Revista Eletrônica de Comunicação, '
         'Informação & Inovação em Saúde (ISSN 1981-6278), editada pelo Instituto de Comunicação e '
         'Informação Científica e Tecnológica em Saúde da Fundação Oswaldo Cruz. No Qualis Periódicos '
         'referente ao quadriênio 2017-2020, esse ISSN consta no estrato A3, acima do mínimo B1; os '
         'autores recomendam a reconferência do estrato vigente na Plataforma Sucupira antes da '
         'submissão. A escolha considera a aderência temática do periódico à informação e à comunicação '
         'em saúde, já demonstrada pela publicação de Justa et al. (2023) no mesmo veículo. Os autores '
         'declaram não haver conflito de interesse. O trabalho não recebeu financiamento. Por não '
         'envolver pesquisa com seres humanos, não foi submetido a Comitê de Ética em Pesquisa; '
         'qualquer estudo futuro com pessoas idosas e cuidadores exigirá essa submissão.', None),
    ]
    # modelos fixos: o corpo copia um paragrafo de corpo e o titulo, um titulo.
    modelo_corpo = ancora
    modelo_titulo = primeiro_com_estilo(doc, 'Heading 1')
    anterior = ancora
    for texto, estilo in blocos:
        modelo = modelo_titulo if estilo == 'Heading 1' else modelo_corpo
        anterior = inserir_paragrafo_depois(anterior, texto, estilo, modelo=modelo)

    # ------------------------------------------------------------------
    # 13. Referencias
    # ------------------------------------------------------------------
    substituir(doc, 'JPGUTI01.',
        'JPGUTI01. SeniorTrack: telemonitoramento de sinais vitais para idosos. [Código-fonte]. GitHub, '
        '2026. Versão avaliada: tag v1.1.1-tcc1, commit 1aa424cb7e83be6c02f83703c8eda73f3f05df92. '
        'Disponível em: https://github.com/jpguti01/seniortrack-tcc/tree/v1.1.1-tcc1. Acesso em: 2 dez. '
        '2026.')

    ref_scheibe = achar(doc, 'SCHEIBE, Madlen et al.')
    novas = [
        'SILVA, Andreia Medianeira Pedrolo Weber da. Desenvolvimento de um sistema para o monitoramento '
        'de sinais vitais e quedas de idosos utilizando microcontroladores. In: SEMANA NACIONAL DE '
        'CIÊNCIA E TECNOLOGIA DO IFSC, 2025. Caderno de resumos. Florianópolis: IFSC, 2025. Disponível '
        'em: https://periodicos.ifsc.edu.br/index.php/snctifsc/article/view/4529. Acesso em: 2 dez. 2026.',
        'SOCIEDADE BRASILEIRA DE CARDIOLOGIA; SOCIEDADE BRASILEIRA DE HIPERTENSÃO; SOCIEDADE BRASILEIRA '
        'DE NEFROLOGIA. Diretriz brasileira de hipertensão arterial – 2025. Arquivos Brasileiros de '
        'Cardiologia, São Paulo, v. 122, n. 9, e20250624, 2025. DOI: '
        'https://doi.org/10.36660/abc.20250624. Disponível em: '
        'https://abccardiol.org/wp-content/uploads/2025/09/2025-0624_Diretriz_Hipertensao_2025_port.x66747.pdf. '
        'Acesso em: 2 dez. 2026.',
        'SOCIEDADE BRASILEIRA DE DIABETES. Metas no tratamento do diabetes. In: Diretriz da Sociedade '
        'Brasileira de Diabetes. São Paulo: SBD, 2025. Disponível em: '
        'https://diretriz.diabetes.org.br/metas-no-tratamento-do-diabetes/. Acesso em: 2 dez. 2026.',
    ]
    anterior = ref_scheibe
    for texto in novas:
        anterior = inserir_paragrafo_depois(anterior, texto)

    # ------------------------------------------------------------------
    # 14. Conteudo dos quadros preexistentes que mudou com a correcao
    # ------------------------------------------------------------------
    quadro_rf = quadro_apos(doc, 'Quadro 4 – Rastreabilidade dos requisitos funcionais')
    definir_texto_celula(quadro_rf.rows[3].cells[1],
        'Solicitação, aceite, recusa e convite para cadastro do cuidador; revogação do vínculo pelo '
        'próprio paciente.')
    definir_texto_celula(quadro_rf.rows[3].cells[2],
        'Um cuidador atual por paciente. A troca exige revogação explícita e novo aceite; múltiplos '
        'cuidadores simultâneos permanecem como evolução.')
    definir_texto_celula(quadro_rf.rows[5].cells[2],
        'Um intervalo vigente por paciente e tipo, com substituição na reconfiguração e unicidade no '
        'banco. Permanecem pendentes o histórico completo de vigências; a margem de 25% continua sendo '
        'heurística sem validação clínica.')
    definir_texto_celula(quadro_rf.rows[4].cells[2],
        'Sem diastólica, sem histórico de versões e sem justificativa. A edição do último lançamento '
        'não reavalia o alerta nem recalcula o estado da avaliação.')

    quadro_testes = quadro_apos(doc, 'Quadro 6 – Resultados dos testes automatizados e funcionais')
    definir_texto_celula(quadro_testes.rows[1].cells[1], '50 testes Java aprovados; sem falhas ou erros.')
    definir_texto_celula(quadro_testes.rows[1].cells[2],
        'Regras, acesso alternativo, sessões, convites, medicamentos, regressão de segurança e os doze '
        'testes de segurança do paciente (vínculo, revogação, unicidade do limiar, estado da avaliação '
        'e destino da notificação); JDK 21.')
    definir_texto_celula(quadro_testes.rows[2].cells[1], '56 testes Dart aprovados; sem falhas reportadas.')
    definir_texto_celula(quadro_testes.rows[2].cells[2],
        'Interface, dados e recursos de apoio, incluindo conexão recusada, timeout e a leitura e '
        'exibição do estado NAO_AVALIADO. flutter analyze sem apontamentos.')
    nova_linha = copy.deepcopy(quadro_testes.rows[-1]._tr)
    quadro_testes._tbl.append(nova_linha)
    linha = quadro_testes.rows[-1]
    definir_texto_celula(linha.cells[0], 'Ensaio de segurança do paciente e RNF03')
    definir_texto_celula(linha.cells[1],
        '3 casos conformes após a correção; 40 repetições cronometradas.')
    definir_texto_celula(linha.cells[2],
        'Substituição de cuidador, limiar duplicado e medição sem limiar, executados antes e depois da '
        'correção; tempo do alerta com mediana de 90 ms e percentil 95 de 130 ms.')

    doc.save(str(SAIDA))
    print('artigo atualizado ->', SAIDA)


if __name__ == '__main__':
    main()
