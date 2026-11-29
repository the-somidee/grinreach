"""Builds the Word and PDF copies of the Impact Assessment from its Markdown source.
Tables get grey borders, a shaded bold header row and 8.5 pt text so the document stays compact.
Needs pandoc, LibreOffice (soffice) and python-docx (only for this step, not for the analysis).
Run from the submission folder: python3 "Analysis/Build Report Files.py" """
import subprocess
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

md = "Report/Impact Assessment.md"
out = "Report/Impact Assessment.docx"
subprocess.run(["pandoc", md, "-o", out], check=True)

doc = Document(out)
for table in doc.tables:
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{side}")
        b.set(qn("w:val"), "single"); b.set(qn("w:sz"), "4"); b.set(qn("w:color"), "999999")
        borders.append(b)
    table._tbl.tblPr.append(borders)
    for i, row in enumerate(table.rows):
        for cell in row.cells:
            if i == 0:
                shd = OxmlElement("w:shd")
                shd.set(qn("w:val"), "clear"); shd.set(qn("w:fill"), "EFEFEF")
                cell._tc.get_or_add_tcPr().append(shd)
            for p in cell.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(8.5)
                    if i == 0:
                        r.font.bold = True
doc.save(out)
subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", "Report", out],
               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("Wrote", out, "and Report/Impact Assessment.pdf")
