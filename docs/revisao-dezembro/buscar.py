# -*- coding: utf-8 -*-
import re
import sys
from docx import Document

doc = Document(sys.argv[1])
padrao = re.compile(sys.argv[2], re.IGNORECASE)
for i, p in enumerate(doc.paragraphs):
    if padrao.search(p.text):
        print(f"{i:4d} ({p.style.name}) {p.text[:220]}")
for ti, t in enumerate(doc.tables):
    for ri, row in enumerate(t.rows):
        for ci, c in enumerate(row.cells):
            if padrao.search(c.text):
                print(f"tab{ti} r{ri} c{ci}: {c.text[:180]}")
