# -*- coding: utf-8 -*-
"""Gera a carta de resposta ao parecer do orientador (25/11/2026)."""
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, Cm

SAIDA = Path(r'C:\TCC') / 'SeniorTrack - Carta de resposta ao parecer - rev dez.docx'

ABERTURA = [
    'Prof. Nelson Aguiar',
    'Universidade São Judas Tadeu — Bacharelado em Engenharia de Computação',
    'São Paulo, 2 de dezembro de 2026.',
]

INTRO = (
    'Prezado professor,\n\n'
    'Agradecemos o parecer de 25 de novembro de 2026. Esta carta responde aos onze pontos na '
    'ordem em que foram levantados. Para cada um indicamos o que foi feito, onde conferir e, '
    'quando é o caso, o que permanece em aberto. Seguem em anexo o artigo e o documento de '
    'especificação revisados, em .docx e em PDF.\n\n'
    'Duas observações valem para a leitura toda. A primeira é que os três casos de segurança '
    'do paciente que o senhor pediu foram executados, falharam, o código foi corrigido e os '
    'casos foram executados de novo; guardamos as duas execuções. A segunda é que a versão '
    'avaliada passou a ter commit e etiqueta públicos, porque o senhor não encontrou no '
    'repositório a versão testada em 9 de novembro — ela de fato não havia sido enviada.'
)

ITENS = [
    (
        '1. Casos de segurança do paciente executados e corrigidos',
        'Os três casos foram automatizados em docs/revisao-dezembro/ensaio_seguranca.py e '
        'executados contra o backend em funcionamento, com PostgreSQL 16 em contêiner. Na '
        'execução "antes" os três ficaram NÃO CONFORME:\n'
        '• C1 — o aceite de um segundo cuidador devolvia 204 e substituía o vínculo anterior em '
        'silêncio; o paciente não tinha como revogar (403).\n'
        '• C2 — dois limiares eram gravados para o mesmo paciente e tipo; a consulta do motor de '
        'regras esperava resultado único e lançava NonUniqueResultException. A medição de 200 '
        'mg/dL foi gravada no histórico, o paciente recebeu 403 e nenhum alerta foi gerado: '
        'falha clínica silenciosa.\n'
        '• C3 — a medição de paciente sem limiar configurado era gravada sem nenhuma marca de '
        'que não havia sido avaliada.\n'
        'As correções foram escritas com teste antes do código. Depois delas os três casos '
        'ficaram CONFORME: C1 recusa o segundo aceite com mensagem explícita, preserva o vínculo '
        'anterior e aceita o novo depois da revogação por DELETE /pacientes/{id}/cuidador; C2 '
        'grava um único limiar vigente, com restrição de unicidade no banco, e gera o alerta '
        'CRÍTICO; C3 grava a medição com statusAvaliacao = NAO_AVALIADO, que o aplicativo exibe '
        'na tela, e passa a AVALIADO quando um limiar é configurado.\n'
        'A revogação que criamos para o C1 expôs uma quarta falha, que corrigimos em seguida: o '
        'motor de regras, quando o paciente não tinha cuidador vinculado, recorria ao cuidador '
        'que havia configurado o limiar e lhe enviava o aviso de medição fora da faixa. Na '
        'prática, o cuidador revogado continuaria sendo avisado. O aviso passou a ir apenas para '
        'o cuidador vinculado no momento da avaliação; sem vínculo, o alerta é gravado para o '
        'paciente ver no próprio histórico e ninguém é notificado. Dois testes automatizados '
        'cobrem o caso.\n'
        'Onde conferir: documento de especificação, seção 9.7 e Quadro 10 (antes e depois); '
        'artigo, Quadro 9; evidências em docs/revisao-dezembro/evidencias/'
        'seguranca-paciente-antes.json e seguranca-paciente-depois.json; a quarta correção está '
        'em SegurancaPacienteTest (alertaNaoNotificaCuidadorRevogado e '
        'alertaNotificaOCuidadorVinculadoNoMomentoDaAvaliacao).'
    ),
    (
        '2. Origem do padrão-ouro dos 120 exemplos (atendido em parte)',
        'Registramos de saída que este ponto não está integralmente atendido: continua sem existir '
        'um padrão de referência independente. O que fizemos foi revelar a origem do gabarito e '
        'retirar do texto qualquer leitura de validação clínica. Para fechar o pedido seria '
        'preciso um conjunto rotulado por profissional de saúde ou por desfecho clínico, '
        'independente da regra implementada — trabalho que não cabe no prazo deste ciclo e que '
        'registramos como limitação.\n'
        'O senhor estava certo. O gabarito dos 120 exemplos sintéticos foi derivado da mesma '
        'regra que o sistema implementa (valor fora do intervalo configurado, com margem interna '
        'de 25% para o nível crítico). Não houve julgamento clínico independente. Em '
        'consequência: a concordância de 100% deixou de ser apresentada como resultado no Resumo, '
        'no Abstract e no Resumen; no corpo do artigo ela aparece como verificação de '
        'consistência da implementação com a própria especificação, com essa limitação dita em '
        'uma frase. Acrescentamos o Quadro 10 do artigo, com os valores de fronteira testados '
        'por tipo de sinal, as faixas de referência brasileiras citadas (Diretriz Brasileira de '
        'Hipertensão Arterial, SBC/SBH/SBN; metas glicêmicas da Sociedade Brasileira de '
        'Diabetes) e a sensibilidade e a especificidade por tipo, hoje 1,00 nos três casos por '
        'construção do oráculo. O quadro de métricas da seção 9.2 do documento de especificação, '
        'que resumia o ponto sem essa ressalva, foi alinhado ao texto.'
    ),
    (
        '3. RNF03 medido com repetições',
        'O cenário "Limiares e alertas" foi repetido 40 vezes, cada uma com paciente, vínculo e '
        'limiar novos, medindo do envio da medição fora da faixa até o alerta ficar consultável '
        'pelo cuidador: mediana de 90 ms, p95 de 130 ms, mínimo de 42 ms e máximo de 152 ms, com '
        '40 alertas em 40 repetições, contra a meta de 2 s. O teste de carga de 9 de novembro, '
        'com 12.000 amostras, permanece como medida complementar (p50 de 107 ms e p95 de 252 '
        'ms). O alcance da medida está declarado: máquina local, canais externos desativados, '
        'sem medir a entrega no aparelho do cuidador.\n'
        'Onde conferir: artigo, Quadro 5 (RNF03) e seção de resultados; amostras em '
        'docs/revisao-dezembro/evidencias/rnf03-alerta-amostras.csv.'
    ),
    (
        '4. Versão citável e disponibilidade',
        'As correções de 9 de novembro não haviam sido enviadas ao repositório; por isso o senhor '
        'não as encontrou. Agora estão. A versão avaliada e corrigida está em '
        'https://github.com/jpguti01/seniortrack-tcc, etiqueta v1.1.1-tcc1. O artigo ganhou a '
        'seção "Disponibilidade de código, dados e evidências", com o endereço, a etiqueta, as '
        'instruções de execução e a lista das evidências reproduzíveis. Os fontes em PlantUML de '
        'todas as figuras do Apêndice A também passaram a ficar no repositório, em '
        'docs/revisao-dezembro/diagramas, de modo que cada figura pode ser regerada e conferida.\n'
        'Duas pendências estão declaradas na própria seção, com todas as letras, por dependerem de '
        'decisão nossa e não do código: a licença ainda não foi escolhida, de modo que o '
        'repositório é público para leitura mas não autoriza reuso; e ainda não há cópia arquivada '
        'com DOI, de forma que a referência citável da versão avaliada é, por ora, a própria tag '
        'com o commit indicado. As duas serão resolvidas antes da submissão ao periódico.'
    ),
    (
        '5. Comparação com sistemas existentes e protocolo da busca',
        'O artigo passou a ter três quadros novos sobre isso: o Quadro 2 compara o SeniorTrack '
        'com sistemas existentes, incluindo brasileiros, por finalidade, público, forma de '
        'acesso e o que cada um faz com limiares e alertas; o Quadro 3 registra o protocolo da '
        'busca, com bases consultadas, termos, período, número de registros recuperados e '
        'critérios de inclusão e exclusão; e o Quadro 5 lista os requisitos não funcionais '
        'RNF01 a RNF11 com situação e evidência de cada um. A inspeção passou a ter segundo '
        'autor: cada item do Quadro 5 traz quem verificou e por qual evidência.'
    ),
    (
        '6. Palavras-chave, título, curso, MoSCoW e declarações',
        'Palavras-chave e keywords foram revistas nos três idiomas, com "Acessibilidade" '
        'incluída. O nome do curso foi corrigido para Bacharelado em Engenharia de Computação na '
        'capa, na folha de rosto e no cabeçalho do artigo. A referência do MoSCoW deixou de '
        'trazer "[s.d.]". Acrescentamos os e-mails dos quatro autores, a seção "Contribuição dos '
        'autores", a "Declaração de uso de inteligência artificial" e a seção "Periódico de '
        'destino e conflitos de interesse", com a RECIIS (Reciis — Revista Eletrônica de '
        'Comunicação, Informação e Inovação em Saúde, ISSN 1981-6278) como destino e o '
        'compromisso de formatar pelo template da revista antes da submissão. Sobre o título '
        'aparecer duas vezes: localizamos o título em português uma única vez no corpo do '
        'artigo; ele também consta das propriedades do arquivo, o que pode explicar a '
        'duplicidade vista na sua cópia. Se o senhor puder indicar a página, corrigimos.'
    ),
    (
        '7. Resumo e seção 9 atualizados com os testes',
        'O Resumo e o Abstract do documento de especificação foram reescritos para a versão '
        'efetivamente avaliada. As seções 9.1 e 9.5 passaram a trazer a execução de 9 de '
        'novembro e as correções que ela gerou, e a seção 9.7, nova, traz os casos de segurança '
        'do paciente com o Quadro 10 comparando antes e depois.'
    ),
    (
        '8. UC02 e UC09/8.3 alinhados ao código',
        'UC02 descreve a recuperação de senha como ela existe: código enviado ao telefone '
        'cadastrado, com desafio de acesso, e não por link de e-mail. UC09 e a seção 8.3 '
        'descrevem a notificação como ela é enviada: aviso genérico, sem valor, sem tipo de '
        'sinal e sem diagnóstico, com os dados completos acessíveis apenas depois de '
        'autenticação e autorização. A nova Figura 8 do documento mostra esse fluxo.'
    ),
    (
        '9. Diagramas atualizados para a implementação',
        'Todos os diagramas dos dois documentos foram regerados a partir do código da etiqueta '
        'v1.1.1-tcc1; os fontes em PlantUML estão versionados em docs/revisao-dezembro/'
        'diagramas, de modo que podem ser conferidos e regerados. As mudanças de conteúdo são:\n'
        '• casos de uso: inclusão de "Revogar cuidador" e da nota de que o aceite é recusado '
        'enquanto houver outro cuidador vinculado;\n'
        '• classes: Usuario como superclasse, statusAvaliacao em RegistroSinalVital, unicidade '
        'do par paciente/tipo em LimiarSeguranca e as entidades que faltavam;\n'
        '• cadastro: a legenda e a figura deixaram de falar em "persistência em cascata", que '
        'não existe na implementação; o cadastro de cuidador é transacional e não cria paciente '
        'nem limiares em cascata;\n'
        '• vínculo: recusa da substituição silenciosa e revogação explícita;\n'
        '• registro: marcação de NAO_AVALIADO e AVALIADO na medição;\n'
        '• limiares e alertas: limiar único por paciente e tipo e leitura que não falha com '
        'linhas duplicadas;\n'
        '• notificação: figura nova, com a minimização do conteúdo enviado;\n'
        '• correção de medição: a figura antes rotulada "editar registro" mostrava edição '
        'cadastral; passou a mostrar o fluxo de UC05 que existe no código, a correção e a '
        'exclusão da última medição;\n'
        '• arquitetura: as restrições novas no banco e a marcação do estado da avaliação.\n'
        'No documento de especificação as figuras são agora 1 a 12, com a notificação como '
        'Figura 8; no artigo, 1 a 12, com a notificação como Figura 12 do Apêndice A.'
    ),
    (
        '10. Capa e Abstract do documento',
        'A capa e a folha de rosto trazem o nome correto do curso e os RA dos quatro '
        'integrantes. O documento de especificação passou a ter Abstract com keywords, logo '
        'depois do Resumo.'
    ),
    (
        '11. Cronograma e arquivo reenviado',
        'O Quadro 11 do documento traz o replanejamento das sprints com uma linha "Realizado:" '
        'em cada sprint, dizendo o que foi efetivamente concluído, e a seção 10.1 traz o '
        'critério de conclusão e a contingência. Sobre o arquivo DOCTCC1_ajustado_1411.docx, que '
        'chegou com 0 byte: ele está substituído pelo arquivo "SeniorTrack - Documento de '
        'Especificação - TCC1 - rev dez.docx", anexo, acompanhado do PDF correspondente, para '
        'que a leitura não dependa da versão do Word.'
    ),
]

PENDENTES = (
    'Cinco pontos ainda não estão fechados; preferimos deixá-los visíveis a preenchê-los sem '
    'critério:\n'
    '• o padrão de referência independente dos 120 exemplos, discutido no item 2 — é a pendência '
    'de conteúdo mais relevante desta lista, e nenhuma das métricas apresentadas deve ser lida '
    'como validação clínica enquanto ela existir;\n'
    '• a licença do código, declarada como pendência na seção Disponibilidade: até a escolha, o '
    'repositório é público para leitura mas não autoriza reuso;\n'
    '• o DOI da cópia arquivada, que será gerado no Zenodo a partir da etiqueta v1.1.1-tcc1;\n'
    '• a confirmação do estrato Qualis da RECIIS na Plataforma Sucupira — o registro que '
    'localizamos é A3 no quadriênio 2017-2020, acima do piso B1 que o senhor pediu, mas '
    'queremos confirmar antes de afirmar isso no texto;\n'
    '• a página em que o título aparece repetido, para corrigirmos o trecho exato.'
)

FECHO = (
    'Ficamos à disposição para ajustar qualquer um dos pontos acima.\n\n'
    'Atenciosamente,\n\n'
    'Daniel Schmidt Ferri Rodrigues\n'
    'Felipe Moraes Teixeira\n'
    'João Pedro Gutierrez\n'
    'Pedro Henrique de Oliveira'
)


def paragrafo(doc, texto, negrito=False, espaco_antes=6, alinhamento=WD_ALIGN_PARAGRAPH.JUSTIFY):
    """Cada linha vira um paragrafo proprio: quebra manual dentro de um
    paragrafo justificado estica a ultima linha de ponta a ponta."""
    ultimo = None
    linhas = [linha for linha in texto.split('\n') if linha.strip()]
    for i, linha in enumerate(linhas):
        p = doc.add_paragraph()
        # linha de lista nao e justificada, para nao abrir buracos entre as palavras
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if linha.startswith('•') else alinhamento
        p.paragraph_format.space_before = Pt(espaco_antes if i == 0 else 2)
        p.paragraph_format.space_after = Pt(6 if i == len(linhas) - 1 else 2)
        if linha.startswith('•'):
            p.paragraph_format.left_indent = Cm(0.5)
        run = p.add_run(linha)
        run.bold = negrito
        ultimo = p
    return ultimo


def main():
    doc = docx.Document()
    estilo = doc.styles['Normal']
    estilo.font.name = 'Arial'
    estilo.font.size = Pt(11)
    for secao in doc.sections:
        secao.left_margin = secao.right_margin = Cm(2.5)
        secao.top_margin = secao.bottom_margin = Cm(2.5)

    titulo = doc.add_paragraph()
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = titulo.add_run('Carta de resposta ao parecer de 25 de novembro de 2026')
    run.bold = True
    run.font.size = Pt(13)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.add_run('SeniorTrack: telemonitoramento de pessoas idosas e acompanhamento por '
                'cuidadores').italic = True

    for linha in ABERTURA:
        paragrafo(doc, linha, espaco_antes=0, alinhamento=WD_ALIGN_PARAGRAPH.LEFT)

    paragrafo(doc, INTRO, espaco_antes=12)

    for cabecalho, corpo in ITENS:
        paragrafo(doc, cabecalho, negrito=True, espaco_antes=12,
                  alinhamento=WD_ALIGN_PARAGRAPH.LEFT)
        paragrafo(doc, corpo)

    paragrafo(doc, 'Pontos que ainda dependem de nós', negrito=True, espaco_antes=12,
              alinhamento=WD_ALIGN_PARAGRAPH.LEFT)
    paragrafo(doc, PENDENTES)

    paragrafo(doc, FECHO, espaco_antes=12, alinhamento=WD_ALIGN_PARAGRAPH.LEFT)

    doc.save(str(SAIDA))
    print(f'gravado: {SAIDA}')


if __name__ == '__main__':
    main()
