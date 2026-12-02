# -*- coding: utf-8 -*-
import sys
from docx import Document
from docx.oxml.ns import qn

doc = Document(sys.argv[1])
ini, fim = int(sys.argv[2]), int(sys.argv[3])
for i in range(ini, min(fim, len(doc.paragraphs))):
    p = doc.paragraphs[i]
    tem_img = bool(p._p.findall('.//' + qn('a:blip')))
    marca = '[IMG]' if tem_img else '     '
    print(f"{i:4d} {marca} ({p.style.name}) {p.text[:140]}")
