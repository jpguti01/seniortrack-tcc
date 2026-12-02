# -*- coding: utf-8 -*-
"""Aponta paragrafos com estilo de titulo cujo texto nao parece um titulo
(muito longo ou terminando em ponto final)."""
import sys
from docx import Document

for caminho in sys.argv[1:]:
    print('=' * 70)
    print(caminho)
    doc = Document(caminho)
    for i, p in enumerate(doc.paragraphs):
        estilo = p.style.name
        if not estilo.lower().startswith(('heading', 'título', 'titulo')):
            continue
        texto = p.text.strip()
        if len(texto) > 90 or texto.endswith('.'):
            print(f"  par {i:4d} ({estilo}) {texto[:120]}")
