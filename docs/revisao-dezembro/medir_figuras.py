# -*- coding: utf-8 -*-
"""Mostra o extent (cm) de cada imagem do .docx e a dimensao real do PNG."""
import sys
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Emu
from PIL import Image
import io

EMU_CM = 360000


def main(caminho):
    doc = Document(caminho)
    for i, p in enumerate(doc.paragraphs):
        for b in p._p.findall('.//' + qn('a:blip')):
            rid = b.get(qn('r:embed'))
            parte = doc.part.rels[rid].target_part
            img = Image.open(io.BytesIO(parte.blob))
            ext = p._p.find('.//' + qn('wp:extent'))
            cx = int(ext.get('cx')); cy = int(ext.get('cy'))
            print(f"par {i:4d} rid={rid:6s} {parte.partname} px={img.size} "
                  f"extent={cx/EMU_CM:.2f}x{cy/EMU_CM:.2f} cm")


if __name__ == '__main__':
    main(sys.argv[1])
