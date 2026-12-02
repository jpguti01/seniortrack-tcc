# -*- coding: utf-8 -*-
"""Atualiza os diagramas do Apendice A do artigo (item 9 do orientador).

Entrada/saida: 'SeniorTrack - Artigo - TCC1 - rev dez.docx'
(roda depois de atualizar_artigo.py, sobre o arquivo que ele gerou).

No artigo a legenda vem DEPOIS da imagem, e o Apendice A termina na Figura 11,
entao a sequencia da notificacao entra como Figura 12 no fim, sem renumerar nada.
"""
from pathlib import Path
import copy
import sys

import docx
from docx.oxml.ns import qn
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atualizar_artigo import achar, definir_texto, substituir  # noqa: E402
from atualizar_diagramas_doc import ajustar_extent, tamanho_na_pagina, DEZ, NOV  # noqa: E402

RAIZ = Path(r'C:\TCC')
ARQUIVO = RAIZ / 'SeniorTrack - Artigo - TCC1 - rev dez.docx'

LARGURA_MAX_CM = 17.0
ALTURA_MAX_CM = 22.0

FIGURAS = [
    ('Figura 1 – Diagrama de casos de uso', DEZ / '01-casos-de-uso.png'),
    ('Figura 2 – Diagrama de classes', DEZ / '02-classes.png'),
    ('Figura 3 – Arquitetura em camadas', DEZ / '03-arquitetura.png'),
    ('Figura 4 – Diagrama de sequência de cadastro', NOV / '04-cadastro.png'),
    ('Figura 5 – Diagrama de sequência de login', NOV / '05-login.png'),
    ('Figura 6 – Diagrama de sequência de vinculação', DEZ / '06-vinculo.png'),
    ('Figura 7 – Diagrama de sequência de registro manual', DEZ / '07-registro.png'),
    ('Figura 8 – Diagrama de sequência de configuração de limiares', DEZ / '08-limiares-alertas.png'),
    ('Figura 9 – Diagrama de sequência de consulta ao histórico', NOV / '09-historico.png'),
    ('Figura 10 – Diagrama de sequência de visualização do dashboard', NOV / '10-painel.png'),
    ('Figura 11 – Diagrama de sequência de edição de registro', NOV / '11-correcao.png'),
]

LEGENDA_12 = 'Figura 12 – Diagrama de sequência da notificação ao cuidador'


def tamanho(caminho_png):
    largura_px, altura_px = Image.open(caminho_png).size
    largura = LARGURA_MAX_CM
    altura = largura * altura_px / largura_px
    if altura > ALTURA_MAX_CM:
        altura = ALTURA_MAX_CM
        largura = altura * largura_px / altura_px
    from docx.shared import Cm
    return Cm(largura), Cm(altura)


def imagem_antes(doc, paragrafo):
    elemento = paragrafo._p.getprevious()
    while elemento is not None:
        blips = elemento.findall('.//' + qn('a:blip'))
        if blips:
            rid = blips[0].get(qn('r:embed'))
            return elemento, doc.part.rels[rid].target_part
        elemento = elemento.getprevious()
    raise SystemExit(f'imagem nao encontrada antes de {paragrafo.text[:60]!r}')


def trocar_figura(doc, prefixo, caminho_png):
    legenda = achar(doc, prefixo)
    elemento, parte = imagem_antes(doc, legenda)
    parte._blob = caminho_png.read_bytes()
    cx, cy = tamanho(caminho_png)
    ajustar_extent(elemento, cx, cy)
    print(f'  figura trocada: {prefixo[:48]:50s} <- {caminho_png.name}')


def inserir_figura_12(doc):
    legenda11 = achar(doc, 'Figura 11 – Diagrama de sequência de edição de registro')
    elem_img11, _parte = imagem_antes(doc, legenda11)
    fonte11 = legenda11._p.getnext()
    if fonte11 is None or not docx.text.paragraph.Paragraph(
            fonte11, legenda11._parent).text.strip().startswith('Fonte:'):
        raise SystemExit('nao achei a fonte da Figura 11 do artigo')

    nova_fonte = copy.deepcopy(fonte11)
    nova_legenda = copy.deepcopy(legenda11._p)
    nova_img = copy.deepcopy(elem_img11)

    fonte11.addnext(nova_fonte)
    fonte11.addnext(nova_legenda)
    fonte11.addnext(nova_img)

    definir_texto(docx.text.paragraph.Paragraph(nova_legenda, legenda11._parent), LEGENDA_12)

    p_img = docx.text.paragraph.Paragraph(nova_img, legenda11._parent)
    for run in list(p_img.runs):
        run._element.getparent().remove(run._element)
    png = DEZ / '12-notificacao.png'
    cx, cy = tamanho(png)
    p_img.add_run().add_picture(str(png), width=cx, height=cy)
    print(f'  figura nova inserida: {LEGENDA_12}')


def main():
    if not ARQUIVO.exists():
        raise SystemExit(f'nao encontrei {ARQUIVO}')
    doc = docx.Document(str(ARQUIVO))

    if achar(doc, LEGENDA_12[:30], obrigatorio=False) is not None:
        raise SystemExit('os diagramas do artigo ja foram atualizados; nada a fazer')

    print('trocando as imagens do Apendice A:')
    for prefixo, png in FIGURAS:
        if not png.exists():
            raise SystemExit(f'falta o PNG {png}')
        trocar_figura(doc, prefixo, png)

    print('inserindo a Figura 12:')
    inserir_figura_12(doc)

    # a imagem nova mostra a correcao da ultima medicao, nao a edicao cadastral
    substituir(doc, 'Figura 11 – Diagrama de sequência de edição de registro',
               'Figura 11 – Diagrama de sequência de correção da última medição (UC05)')
    # a Figura 4 foi regerada do codigo e nao mostra persistencia em cascata
    substituir(doc, 'Figura 4 – Diagrama de sequência de cadastro',
               'Figura 4 – Diagrama de sequência de cadastro de paciente e de cuidador')

    print('reescrevendo as descricoes do Apendice A:')
    substituir(
        doc,
        'A Figura 1 reúne Paciente e Cuidador',
        'A Figura 1 reúne Paciente e Cuidador e seus objetivos de uso. O registro inclui a '
        'validação de limiar, e o alerta push estende essa avaliação quando houver desvio; a '
        'seta extend aponta do alerta para a validação. Configurar Limiares pertence ao '
        'cuidador. A revisão de dezembro acrescentou Revogar Cuidador ao paciente, porque o '
        'aceite de um novo vínculo passou a ser recusado enquanto houver outro cuidador '
        'associado. O motor de regras integra o sistema e não constitui ator externo.')
    substituir(
        doc,
        'A Figura 2 apresenta Cuidador, Paciente',
        'A Figura 2 foi regerada a partir do código da versão corrigida (tag v1.1.0-tcc1) e '
        'apresenta Usuario como superclasse de Paciente e Cuidador, RegistroSinalVital com o '
        'atributo statusAvaliacao, LimiarSeguranca com unicidade do par paciente/tipo, Alerta, '
        'SolicitacaoVinculo, ConviteCuidador, DesafioAcesso e os módulos de medicamentos, '
        'bem-estar e SOS. A Figura 3 organiza apresentação, controle, serviço, persistência e '
        'dados e indica as restrições novas no banco.')

    substituir(
        doc,
        'A Figura 4 descreve cadastro e persistência em cascata',
        'A Figura 4 descreve o cadastro como ele existe no código: rotas /auth/cadastro/paciente '
        'e /auth/cadastro/cuidador, validação, senha com BCrypt, aceite opcional de código de '
        'convite e emissão do token. O cadastro de cuidador é transacional e não cria paciente '
        'nem limiares em cascata; o contrato POST /api/cuidadores do desenho anterior foi '
        'retirado da figura.')

    substituir(
        doc,
        'A Figura 5 apresenta login, validação de credenciais',
        'A Figura 5 apresenta login, validação de credenciais, criação de sessão e '
        'direcionamento por perfil. A Figura 6 representa a solicitação de vínculo, a resposta '
        'do paciente e, na versão corrigida, a recusa do aceite quando o paciente já tem outro '
        'cuidador, além da revogação explícita por DELETE /pacientes/{id}/cuidador. O código '
        'também implementa convite gerado pelo paciente, que complementa esse desenho.')

    substituir(
        doc,
        'A Figura 7 representa abertura do formulário',
        'A Figura 7 representa a abertura do formulário, o envio das medições e as respostas '
        'para dados válidos ou inválidos. O sistema identifica o paciente pela sessão '
        'autenticada, atribui o horário no servidor, salva a medição e grava nela o estado da '
        'avaliação: NAO_AVALIADO quando não há limiar configurado para o tipo e AVALIADO quando '
        'a comparação ocorreu. O aplicativo marca na tela a medição não avaliada.')

    substituir(
        doc,
        'A Figura 8 representa configuração de limites',
        'A Figura 8 representa a configuração de limites e a geração de alertas da versão '
        'corrigida: um limiar vigente por paciente e tipo, com atualização do existente em vez '
        'de inserção de outra linha, e leitura ordenada que não falha diante de duplicatas de '
        'bases antigas. A Figura 9 distingue a consulta ao histórico pelo paciente e pelo '
        'cuidador autorizado, com verificação de acesso antes da recuperação dos dados. A '
        'Figura 12 detalha a notificação ao cuidador e a minimização do conteúdo enviado.')

    substituir(
        doc,
        'A Figura 10 apresenta seleção de paciente',
        'A Figura 10 apresenta a seleção de paciente, a consulta a medições e alertas, a '
        'organização do painel e o filtro de período. A implementação acrescenta estados de '
        'dados incompletos e informações de medicamentos, bem-estar e SOS. A Figura 11 passou a '
        'representar o fluxo de UC05 existente no código — correção e exclusão da última medição '
        'do próprio paciente —, e não a edição de dados cadastrais; permanecem registradas as '
        'ausências de versão anterior, justificativa e reavaliação automática do alerta.')

    substituir(doc, 'As Figuras 1 a 11 são apresentadas',
               'As Figuras 1 a 12 são apresentadas a seguir na ordem das descrições.')

    print('atualizando o quadro de divergencias:')
    alterados = 0
    for tabela in doc.tables:
        for linha in tabela.rows:
            for celula in linha.cells:
                if 'Figura 11 mostra edição cadastral' in celula.text:
                    for p in celula.paragraphs:
                        if 'Figura 11' in p.text:
                            definir_texto(
                                p,
                                'Resolvida na revisão de dezembro: a Figura 11 foi regerada e '
                                'mostra a correção da última medição (UC05).')
                            alterados += 1
    print(f'  celulas atualizadas: {alterados}')

    doc.save(str(ARQUIVO))
    print(f'\ngravado: {ARQUIVO}')


if __name__ == '__main__':
    main()
