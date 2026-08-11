"""
Turns tailored resume JSON (see tailor.py output schema) into a clean .docx.
"""
from docx import Document
from docx.shared import Pt


def build_resume_docx(candidate_name: str, contact_line: str, tailored: dict, out_path: str):
    doc = Document()

    name = doc.add_heading(candidate_name, level=0)
    contact = doc.add_paragraph(contact_line)
    contact.runs[0].font.size = Pt(10)

    doc.add_heading("Summary", level=1)
    doc.add_paragraph(tailored["summary"])

    for section in tailored["sections"]:
        doc.add_heading(section["heading"], level=1)
        for bullet in section["bullets"]:
            doc.add_paragraph(bullet, style="List Bullet")

    doc.save(out_path)
    return out_path
