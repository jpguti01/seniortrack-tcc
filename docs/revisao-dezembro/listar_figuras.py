# -*- coding: utf-8 -*-
"""Lista as figuras de um .docx: legenda, relId da imagem e arquivo em word/media."""
import sys
import zipfile
from docx import Document
from docx.oxml.ns import qn


def listar(caminho):
    doc = Document(caminho)
    print("=" * 70)
    print(caminho)
    print("=" * 70)
    pendentes = []
    for i, p in enumerate(doc.paragraphs):
        blips = p._p.findall('.//' + qn('a:blip'))
        for b in blips:
            rid = b.get(qn('r:embed'))
            alvo = doc.part.rels[rid].target_ref if rid in doc.part.rels else '?'
            pendentes.append((i, rid, alvo))
        txt = p.text.strip()
        if txt.lower().startswith(('figura', 'quadro', 'tabela')):
            print(f"[par {i}] {txt[:110]}")
            for item in pendentes:
                print(f"         imagem par {item[0]} rid={item[1]} -> {item[2]}")
            pendentes = []
    if pendentes:
        print("imagens sem legenda logo depois:")
        for item in pendentes:
            print(f"         imagem par {item[0]} rid={item[1]} -> {item[2]}")


if __name__ == '__main__':
    for c in sys.argv[1:]:
        listar(c)
