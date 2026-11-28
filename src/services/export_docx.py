"""Export do DOCX – primární výstup. Ve Fázi 1 prázdný přehled."""
from __future__ import annotations

from pathlib import Path

from src.logic.models import Project, Pozadavek


def export_docx(
    project: Project,
    pozadavek: Pozadavek,
    podminky: list | None = None,
    kolize: list | None = None,
    target: Path | None = None,
) -> Path:
    from docx import Document

    podminky = podminky or []
    kolize = kolize or []

    doc = Document()
    doc.add_heading("Přehled technických podmínek – MZI", level=0)
    doc.add_paragraph(f"Projekt: {project.nazev}")
    doc.add_paragraph(f"Požadavek: {pozadavek.text}")
    doc.add_paragraph(
        "Poznámka: Fáze 1 – kostra. Podmínky se zatím nevyplňují, "
        "výstup má jen strukturu a prázdnou tabulku."
    )

    doc.add_heading("Shrnutí", level=1)
    doc.add_paragraph(
        "Zatím žádné podmínky. Po dokončení Fáze 2 zde bude "
        "jednostránkové shrnutí s odkazem na zdroje."
    )

    doc.add_heading("Přehled technických podmínek", level=1)
    table = doc.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    headers = ["Požadavek", "Podmínka", "Zdroj (CMZI)", "Platí pro projekt"]
    for i, h in enumerate(headers):
        table.rows[0].cells[i].text = h
    for p in podminky:
        row = table.add_row().cells
        row[0].text = p.nazev
        row[1].text = p.text
        row[2].text = f"{p.zdroj_dokument} (str. {p.zdroj_strana})" if p.zdroj_strana else p.zdroj_dokument
        row[3].text = "ano" if p.plati_pro_projekt else "ne"
    if not podminky:
        doc.add_paragraph("Žádné podmínky zatím nebyly nalezeny.")

    doc.add_heading("Kolize s jinými standardy", level=1)
    if not kolize:
        doc.add_paragraph("Žádné kolize zatím nebyly nalezeny.")
    else:
        for k in kolize:
            doc.add_paragraph(f"{k.popis} (závažnost: {k.zavaznost})")

    doc.add_heading("Zdroje", level=1)
    doc.add_paragraph("CMZI – Metodické dokumenty: https://www.cmzi.cz/metodick%C3%A9-dokumenty")

    doc.add_heading("Obrázky", level=1)
    doc.add_paragraph("Ve Fázi 1 žádné obrázky. Hledání obrázků je Fáze 3.")

    if target is None:
        raise ValueError("target je povinný – cesta k výstupnímu DOCX.")
    target.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(target))
    return target
