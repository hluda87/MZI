"""Export do DOCX – primární výstup. Fáze 3: naplněná tabulka podmínek
(vytažených ze všech zdrojů), shrnutí, kolize, obrázky s licencí.
Stejný obsah jako PDF."""
from __future__ import annotations

from pathlib import Path

from src.logic.chybejici_dokumentace import NIC_NECHYBI, UVOD
from src.logic.models import Project, Pozadavek
from src.logic.podminky import ZDROJ_DOKUMENT, hlavni_temata
from src.logic.uvod import sestav_uvod
from src.services.storage import PROJECT_ROOT


def _zdroj_text(p) -> str:
    zdroj = p.zdroj_dokument or ZDROJ_DOKUMENT
    if p.kapitola:
        zdroj += f", kap. {p.kapitola}"
    if p.zdroj_strana:
        zdroj += f", str. {p.zdroj_strana}"
    return zdroj


def _citace_text(c) -> str:
    zdroj = c.dokument or ""
    if c.kapitola:
        zdroj += f", kap. {c.kapitola}"
    if c.strana:
        zdroj += f", str. {c.strana}"
    return zdroj


def _popisek_obrazku(obrazek: dict) -> str:
    casti = [obrazek.get("popisek", "Obrázek")]
    autor = obrazek.get("autor", "")
    licence = obrazek.get("licence", "")
    if autor:
        casti.append(f"Autor: {autor}")
    if licence:
        casti.append(f"Licence: {licence}")
    zdroj = obrazek.get("stranka_zdroje", "")
    if zdroj:
        casti.append(f"Zdroj: {zdroj}")
    return " – ".join(casti)


def export_docx(
    project: Project,
    pozadavek: Pozadavek,
    podminky: list | None = None,
    kolize: list | None = None,
    chybejici: list | None = None,
    target: Path | None = None,
    celkem_podminek: int = 0,
    obrazky: list | None = None,
    pocty_zdroju: list | None = None,
) -> Path:
    from docx import Document
    from docx.shared import Cm

    podminky = podminky or []
    kolize = kolize or []
    chybejici = chybejici or []
    obrazky = obrazky or []
    pocty_zdroju = pocty_zdroju or []

    doc = Document()
    doc.add_heading("Přehled technických podmínek – MZI", level=0)
    doc.add_paragraph(f"Projekt: {project.nazev}")
    doc.add_paragraph(f"Požadavek: {pozadavek.text}")
    if pocty_zdroju:
        zdroje_text = "; ".join(f"{n} ({p})" for n, p in pocty_zdroju)
        doc.add_paragraph(
            "Poznámka: Fáze 3 – podmínky vytahuje aplikace sama z textů "
            f"zdrojů ({zdroje_text}). Každá podmínka je doslovná věta "
            "ze zdroje, nic se nevymýšlí."
        )
    else:
        doc.add_paragraph(
            "Poznámka: Fáze 3 – podmínky vytahuje aplikace sama z textů "
            f"zdrojů ({ZDROJ_DOKUMENT} a další). Každá podmínka je "
            "doslovná věta ze zdroje, nic se nevymýšlí."
        )

    doc.add_heading("Úvod", level=1)
    for odstavec in sestav_uvod(
        project.nazev, pozadavek.text, len(podminky),
        len(pocty_zdroju) if pocty_zdroju else 1,
        len(kolize), len(chybejici),
    ):
        doc.add_paragraph(odstavec)

    doc.add_heading("Shrnutí", level=1)
    if podminky:
        temata = hlavni_temata(podminky)
        doc.add_paragraph(
            f"Nalezeno {len(podminky)} podmínek k požadavku "
            f"(ze {celkem_podminek} vytěžených ze zdrojů). "
            f"Hlavní témata: {'; '.join(temata)}. "
            f"Kolizí nalezeno: {len(kolize)}. "
            f"Chybí doplnit: {len(chybejici)} náležitostí."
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

    doc.add_heading("Požadavky na doplnění vstupní dokumentace", level=1)
    doc.add_paragraph(UVOD)
    if not chybejici:
        doc.add_paragraph(NIC_NECHYBI)
    else:
        for pol in chybejici:
            doc.add_paragraph(pol.nazev, style="List Bullet")
            doc.add_paragraph(pol.co_doplnit)
            if pol.citace:
                for c in pol.citace:
                    doc.add_paragraph(
                        f"Vyžaduje např.: „{c.text}“ "
                        f"({_citace_text(c)})"
                    )
            else:
                doc.add_paragraph("Zdroj: " + "; ".join(pol.zdroje) + ".")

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
    for nazev, pocet in pocty_zdroju:
        doc.add_paragraph(f"{nazev} ({pocet} vytěžených podmínek).")
    if not pocty_zdroju:
        doc.add_paragraph(
            f"{ZDROJ_DOKUMENT} – lokální text data/cmzi/mestsky-standard.txt "
            f"({celkem_podminek} vytěžených podmínek)."
        )

    doc.add_heading("Obrázky", level=1)
    if not obrazky:
        doc.add_paragraph("K tomuto přehledu nebyly připojeny žádné obrázky.")
    for obrazek in obrazky:
        cesta = PROJECT_ROOT / obrazek.get("soubor", "")
        if cesta.exists():
            doc.add_picture(str(cesta), width=Cm(12))
        doc.add_paragraph(_popisek_obrazku(obrazek))

    if target is None:
        raise ValueError("target je povinný – cesta k výstupnímu DOCX.")
    target.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(target))
    return target
