# -*- coding: utf-8 -*-
import sys
from docx import Document

doc = Document(sys.argv[1])
for arg in sys.argv[2:]:
    i = int(arg)
    print(f"--- {i} ({doc.paragraphs[i].style.name}) ---")
    print(doc.paragraphs[i].text)
    print()
