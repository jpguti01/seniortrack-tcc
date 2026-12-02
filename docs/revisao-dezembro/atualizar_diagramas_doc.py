# -*- coding: utf-8 -*-
"""Atualiza os diagramas do Documento de Especificacao (item 9 do orientador).

Entrada/saida: 'SeniorTrack - Documento de Especificacao - TCC1 - rev dez.docx'
(roda depois de atualizar_doc.py, sobre o arquivo que ele gerou).

O que faz:
  1. troca o conteudo das imagens das Figuras 2 a 11 pelos PNG gerados do
     PlantUML (fontes versionados em docs/revisao-dezembro/diagramas e
     docs/revisao-professor/diagramas), ajustando o tamanho na pagina;
  2. insere a Figura 8 nova - sequencia da notificacao ao cuidador - e
     renumera as figuras seguintes (8..11 viram 9..12);
  3. reescreve os paragrafos que afirmavam que as figuras "preservam a
     modelagem original".

E idempotente: se a Figura 8 nova ja estiver no arquivo, o script para.
"""
from pathlib import Path
import copy
import io
import sys

import docx
from docx.oxml.ns import qn
from docx.shared import Cm
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atualizar_artigo import achar, definir_texto, substituir  # noqa: E402

RAIZ = Path(r'C:\TCC')
ARQUIVO = RAIZ / 'SeniorTrack - Documento de Especificação - TCC1 - rev dez.docx'
DEZ = RAIZ / 'docs' / 'revisao-dezembro' / 'diagramas'
# Os diagramas inalterados desde novembro foram copiados para a pasta de
# dezembro: a de novembro fica fora do repositorio publico pelo .gitignore,
# e o artigo afirma que todos os fontes podem ser conferidos.
NOV = DEZ

LARGURA_MAX_CM = 16.0
ALTURA_MAX_CM = 21.0

# legenda (prefixo) -> PNG que deve ocupar a figura
FIGURAS = [
    ('Figura 1 – Diagrama de casos de uso', DEZ / '01-casos-de-uso.png'),
    ('Figura 2 – Diagrama de classes', DEZ / '02-classes.png'),
    ('Figura 3 – Diagrama de sequência de cadastro', NOV / '04-cadastro.png'),
    ('Figura 4 – Diagrama de sequência de login', NOV / '05-login.png'),
    ('Figura 5 – Diagrama de sequência de vinculação', DEZ / '06-vinculo.png'),
    ('Figura 6 – Diagrama de sequência de registro manual', DEZ / '07-registro.png'),
    ('Figura 7 – Diagrama de sequência de configuração de limiares', DEZ / '08-limiares-alertas.png'),
    ('Figura 8 – Diagrama de sequência de consulta ao histórico', NOV / '09-historico.png'),
    ('Figura 9 – Diagrama de sequência de visualização do dashboard', NOV / '10-painel.png'),
    ('Figura 10 – Diagrama de sequência de editar registro', NOV / '11-correcao.png'),
    ('Figura 11 – Arquitetura do sistema', DEZ / '03-arquitetura.png'),
]

LEGENDA_NOTIFICACAO = ('Figura 8 – Diagrama de sequência da notificação ao cuidador '
                       'e da minimização do conteúdo')

# renumeracao aplicada depois da insercao (de baixo para cima)
RENUMERAR = [
    ('Figura 11 – Arquitetura do sistema', 'Figura 12 – Arquitetura do sistema de telemonitoramento'),
    ('Figura 10 – Diagrama de sequência de editar registro',
     'Figura 11 – Diagrama de sequência de correção da última medição (UC05)'),
    ('Figura 9 – Diagrama de sequência de visualização do dashboard',
     'Figura 10 – Diagrama de sequência de visualização do dashboard'),
    ('Figura 8 – Diagrama de sequência de consulta ao histórico',
     'Figura 9 – Diagrama de sequência de consulta ao histórico de sinais vitais'),
]


def imagem_do_paragrafo(doc, paragrafo):
    """Devolve (elemento blip, parte da imagem) da primeira imagem logo apos a legenda."""
    elemento = paragrafo._p.getnext()
    while elemento is not None:
        blips = elemento.findall('.//' + qn('a:blip'))
        if blips:
            rid = blips[0].get(qn('r:embed'))
            return elemento, blips[0], doc.part.rels[rid].target_part
        if elemento.tag.endswith('}tbl'):
            break
        elemento = elemento.getnext()
    raise SystemExit(f'imagem nao encontrada apos {paragrafo.text[:60]!r}')


def tamanho_na_pagina(caminho_png):
    largura_px, altura_px = Image.open(caminho_png).size
    largura = LARGURA_MAX_CM
    altura = largura * altura_px / largura_px
    if altura > ALTURA_MAX_CM:
        altura = ALTURA_MAX_CM
        largura = altura * largura_px / altura_px
    return Cm(largura), Cm(altura)


def ajustar_extent(elemento_paragrafo, cx, cy):
    for extent in elemento_paragrafo.findall('.//' + qn('wp:extent')):
        extent.set('cx', str(int(cx)))
        extent.set('cy', str(int(cy)))
    for ext in elemento_paragrafo.findall('.//' + qn('a:ext')):
        ext.set('cx', str(int(cx)))
        ext.set('cy', str(int(cy)))
    for off in elemento_paragrafo.findall('.//' + qn('a:off')):
        off.set('x', '0')
        off.set('y', '0')


def trocar_figura(doc, prefixo, caminho_png):
    legenda = achar(doc, prefixo)
    elemento, _blip, parte = imagem_do_paragrafo(doc, legenda)
    parte._blob = caminho_png.read_bytes()
    cx, cy = tamanho_na_pagina(caminho_png)
    ajustar_extent(elemento, cx, cy)
    print(f'  figura trocada: {prefixo[:48]:50s} <- {caminho_png.name}')


def inserir_figura_notificacao(doc):
    """Copia o bloco legenda/imagem/fonte da Figura 7 e o reaproveita para a nova."""
    legenda7 = achar(doc, 'Figura 7 – Diagrama de sequência de configuração de limiares')
    elem_img7, _blip, _parte = imagem_do_paragrafo(doc, legenda7)
    fonte7 = elem_img7.getnext()
    while fonte7 is not None and not docx.text.paragraph.Paragraph(
            fonte7, legenda7._parent).text.strip().startswith('Fonte:'):
        fonte7 = fonte7.getnext()
    if fonte7 is None:
        raise SystemExit('nao achei a fonte da Figura 7')

    nova_fonte = copy.deepcopy(fonte7)
    nova_img = copy.deepcopy(elem_img7)
    nova_legenda = copy.deepcopy(legenda7._p)

    fonte7.addnext(nova_fonte)
    fonte7.addnext(nova_img)
    fonte7.addnext(nova_legenda)

    p_legenda = docx.text.paragraph.Paragraph(nova_legenda, legenda7._parent)
    definir_texto(p_legenda, LEGENDA_NOTIFICACAO)

    p_img = docx.text.paragraph.Paragraph(nova_img, legenda7._parent)
    for run in list(p_img.runs):
        run._element.getparent().remove(run._element)
    png = DEZ / '12-notificacao.png'
    cx, cy = tamanho_na_pagina(png)
    p_img.add_run().add_picture(str(png), width=cx, height=cy)
    print(f'  figura nova inserida: {LEGENDA_NOTIFICACAO[:50]}')


def main():
    if not ARQUIVO.exists():
        raise SystemExit(f'nao encontrei {ARQUIVO}')
    doc = docx.Document(str(ARQUIVO))

    if achar(doc, LEGENDA_NOTIFICACAO[:40], obrigatorio=False) is not None:
        raise SystemExit('os diagramas ja foram atualizados neste arquivo; nada a fazer')

    print('trocando as imagens pelos diagramas gerados do PlantUML:')
    for prefixo, png in FIGURAS:
        if not png.exists():
            raise SystemExit(f'falta o PNG {png}')
        trocar_figura(doc, prefixo, png)

    print('inserindo a sequencia da notificacao:')
    inserir_figura_notificacao(doc)

    # a Figura 3 foi regerada do codigo e nao mostra persistencia em cascata
    substituir(doc, 'Figura 3 – Diagrama de sequência de cadastro',
               'Figura 3 – Diagrama de sequência de cadastro de paciente e de cuidador')
    substituir(
        doc,
        '• Modelar os casos de uso, as classes e os dados, a sequência de cadastro',
        '• Modelar os casos de uso, as classes e os dados, a sequência de cadastro e as regras '
        'de registro, avaliação e notificação.')
    substituir(
        doc,
        'A Figura 3 preserva o cenário original de cadastro',
        'A Figura 3 foi regerada a partir do código e substitui o cenário original de cadastro '
        'com persistência em cascata, que não existe na implementação. AuthController recebe '
        'POST /auth/cadastro/cuidador e POST /auth/cadastro/paciente e delega o cadastro a '
        'CuidadorService ou a PacienteService; o contrato POST /api/cuidadores pertencia ao '
        'desenho anterior e foi retirado da figura.')

    print('renumerando as figuras seguintes:')
    for antigo, novo in RENUMERAR:
        substituir(doc, antigo, novo)
        print(f'  {antigo[:45]:47s} -> {novo[:45]}')

    print('atualizando o texto que falava em "modelagem original":')
    substituir(
        doc,
        'Paciente: utiliza Fazer Login, Vincular Contas',
        'Paciente: utiliza Fazer Login, Vincular Contas, Revogar Cuidador, Registrar Sinal '
        'Vital, Editar Registro e Consultar Histórico. Cuidador: utiliza Fazer Login, Vincular '
        'Contas, Configurar Limiares e Visualizar Dashboard. O motor de regras é uma rotina '
        'interna do backend, responsável pela validação dos limites e pelo disparo condicional '
        'de alertas; não constitui perfil de usuário nem ator externo na Figura 1.')
    substituir(
        doc,
        'A correspondência dos nomes é: Fazer Login',
        'A correspondência dos nomes é: Fazer Login → UC01; Vincular Contas → UC03; Revogar '
        'Cuidador → UC03 (fluxo alternativo acrescentado na revisão de dezembro); Registrar '
        'Sinal Vital → UC04; Editar Registro → UC05; Configurar Limiares → UC06; Visualizar '
        'Dashboard e Consultar Histórico → UC07. Validar Regras de Limiar integra UC04; UC08 '
        'detalha o tratamento do alerta e UC09, as notificações. Os textos indicam as '
        'diferenças da implementação atual.')
    substituir(
        doc,
        'A Figura 2 apresenta a modelagem de domínio',
        'A Figura 2 apresenta a modelagem de domínio da versão avaliada em 09/11/2026 e '
        'corrigida em 01/12/2026, gerada a partir do código-fonte. A implementação utiliza '
        'Usuario como superclasse de Paciente e Cuidador, associação direta do paciente a um '
        'cuidador e SolicitacaoVinculo para o aceite. O limiar inclui referência, contexto, '
        'data de atualização e versão otimista, e passou a ter restrição de unicidade do par '
        'paciente/tipo no banco; o registro de sinal vital ganhou o atributo statusAvaliacao, '
        'que distingue a medição comparada com um limiar daquela que nunca foi avaliada. '
        'O histórico completo de vigências do limiar permanece como evolução.')

    substituir(
        doc,
        'Na implementação atual, o cadastro utiliza DTO de entrada',
        'Na implementação atual, o cadastro utiliza DTO de entrada, armazena a senha como hash '
        'e retorna HTTP 201 com token e dados da sessão. O paciente possui cadastro próprio em '
        '/auth/cadastro/paciente. A associação por solicitação é efetivada após aceite. A '
        'Figura 3 foi redesenhada a partir do código: o cadastro de cuidador é transacional e '
        'não cria paciente nem limiares em cascata, de modo que a figura não deve ser lida como '
        'comprovação de cadastro conjunto nesse endpoint.')

    substituir(
        doc,
        'UC04 e UC09 detalham o registro',
        'UC04 e UC09 detalham o registro, a avaliação e as notificações; UC05 descreve a '
        'correção de medições sem reavaliação automática. As Figuras 2 a 12 foram regeradas a '
        'partir da versão avaliada em 09/11/2026 e corrigida em 01/12/2026 (tag v1.1.1-tcc1): '
        'a Figura 5 mostra a recusa da substituição silenciosa de cuidador e a revogação '
        'explícita; a Figura 6, a marcação do estado de avaliação da medição; a Figura 7, o '
        'limiar único por paciente e tipo; e a Figura 8, a minimização do conteúdo da '
        'notificação. O relógio inteligente e o monitoramento contínuo representam uma '
        'proposta, sem aquisição contínua garantida. A Figura 11 deixou de ilustrar edição '
        'cadastral e passou a mostrar o fluxo de UC05 que existe no código, a correção ou a '
        'exclusão da última medição do próprio paciente, sem preservação da versão anterior '
        'nem reavaliação automática do alerta.')

    substituir(
        doc,
        'A Figura 11 organiza a solução',
        'A Figura 12 organiza a solução em apresentação, servidor de aplicação e dados. A '
        'interface Flutter troca JSON com o backend Spring Boot e sinaliza na tela a medição '
        'ainda não avaliada. Controllers recebem requisições; serviços coordenam regras, e '
        'repositórios acessam PostgreSQL por Spring Data JPA/Hibernate. A avaliação de limiares '
        'cabe a MotorRegrasService, que grava no registro o estado da avaliação. HTTPS '
        'permanece requisito para publicação e uso real.')

    substituir(
        doc,
        'A figura preserva as entidades e tabelas da arquitetura original',
        'A figura corresponde às entidades e tabelas da versão corrigida. A associação utiliza '
        'cuidador_id em tb_paciente, enquanto SolicitacaoVinculo controla o pedido e o aceite; '
        'tb_limiar_seguranca passou a ter a restrição única uk_limiar_paciente_tipo e '
        'tb_registro_sinal_vital, a coluna status_avaliacao. O backend também possui serviços '
        'de medicamentos, bem-estar e SOS. Não há worker de outbox persistente; '
        'NotificacaoService aciona os canais disponíveis em melhor esforço.')

    doc.save(str(ARQUIVO))
    print(f'\ngravado: {ARQUIVO}')


if __name__ == '__main__':
    main()
