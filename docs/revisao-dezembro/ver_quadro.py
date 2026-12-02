# -*- coding: utf-8 -*-
"""Imprime uma tabela do .docx inteira, celula a celula."""
import sys
from docx import Document

doc = Document(sys.argv[1])
for arg in sys.argv[2:]:
    t = doc.tables[int(arg)]
    print(f"===== tabela {arg} ({len(t.rows)} linhas x {len(t.columns)} colunas) =====")
    for ri, row in enumerate(t.rows):
        for ci, c in enumerate(row.cells):
            print(f"  r{ri}c{ci}: {c.text}")
        print()
