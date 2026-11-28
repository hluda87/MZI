"""Export do DOCX – primární výstup. Fáze 2: naplněná tabulka podmínek
(vytažených ze standardu), shrnutí a kolize. Stejný obsah jako PDF."""
from __future__ import annotations

from pathlib import Path

from src.logic.models import Project, Pozadavek
from src.logic.podminky import ZDROJ_DOKUMENT, hlavni_temata


def _zdroj_text(p) -> str:
    zdroj = p.zdroj_dokument or ZDROJ_DOKUMENT
    if p.kapitola:
        zdroj += f", kap. {p.kapitola}"
    if p.zdroj_strana:
        zdroj += f", str. {p.zdroj_strana}"
    return zdroj


def export_docx(
    project: Project,
    pozadavek: Pozadavek,
    podminky: list | None = None,
    kolize: list | None = None,
    target: Path | None = None,
    celkem_podminek: int = 0,
) -> Path:
    from docx import Document

    podminky = podminky or []
    kolize = kolize or []

    doc = Document()
    doc.add_heading("Přehled technických podmínek – MZI", level=0)
    doc.add_paragraph(f"Projekt: {project.nazev}")
    doc.add_paragraph(f"Požadavek: {pozadavek.text}")
    doc.add_paragraph(
        "Poznámka: Fáze 2 – podmínky vytahuje aplikace sama z textu "
        f"{ZDROJ_DOKUMENT} (strany PDF, kapitoly). Každá podmínka je "
        "doslovná věta ze standardu, nic se nevymýšlí."
    )

    doc.add_heading("Shrnutí", level=1)
    if podminky:
        temata = hlavni_temata(podminky)
        doc.add_paragraph(
            f"Nalezeno {len(podminky)} podmínek k požadavku "
            f"(ze {celkem_podminek} vytěžených ze standardu). "
            f"Hlavní témata: {'; '.join(temata)}. "
            f"Kolizí nalezeno: {len(kolize)}."
        )
    else:
        doc.add_paragraph(
            "Žádné podmínky se k požadavku nepřiřadily. Zkuste požadavek "
            "upřesnit, nebo zkontrolujte, že nahraný projekt obsahuje text."
        )

    doc.add_heading("Přehled technických podmínek", level=1)
    table = doc.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    headers = ["Požadavek", "Podmínka", "Zdroj (CMZI)", "Platí pro projekt"]
    for i, h in enumerate(headers):
        table.rows[0].cells[i].text = h
    for p in podminky:
        row = table.add_row().cells
        row[0].text = pozadavek.text
        row[1].text = p.text
        if p.shoda_slova:
            row[1].add_paragraph("Shoda: " + ", ".join(p.shoda_slova))
        row[2].text = _zdroj_text(p)
        row[3].text = "ano" if p.plati_pro_projekt else "ne"
    if not podminky:
        doc.add_paragraph("Žádné podmínky zatím nebyly nalezeny.")

    doc.add_heading("Kolize s jinými standardy", level=1)
    if not kolize:
        doc.add_paragraph("Žádné kolize zatím nebyly nalezeny.")
    else:
        for k in kolize:
            doc.add_paragraph(
                f"{k.nazev or 'Kolize'} (závažnost: {k.zavaznost})", style="List Bullet")
            doc.add_paragraph(f"Strana A: {k.podminka_a}")
            doc.add_paragraph(f"Strana B: {k.podminka_b}")
            doc.add_paragraph(k.popis)

    doc.add_heading("Zdroje", level=1)
    doc.add_paragraph("CMZI – Metodické dokumenty: https://www.cmzi.cz/metodick%C3%A9-dokumenty")
    doc.add_paragraph(
        f"{ZDROJ_DOKUMENT} – lokální text data/cmzi/mestsky-standard.txt "
        f"({celkem_podminek} vytěžených podmínek)."
    )

    doc.add_heading("Obrázky", level=1)
    doc.add_paragraph("Ve Fázi 2 žádné obrázky. Hledání obrázků je Fáze 3.")

    if target is None:
        raise ValueError("target je povinný – cesta k výstupnímu DOCX.")
    target.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(target))
    return target
