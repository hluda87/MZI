"""Export do PDF – stejný obsah jako DOCX. Ve Fázi 1 prázdný přehled.

Primárně přes reportlab, když je nainstalovaný. Když není,
použije se jednoduchý validní PDF zápis ze stdlib (textové řádky),
aby prázdný běh fungoval i bez instalace závislostí.
"""
from __future__ import annotations

from pathlib import Path

from src.logic.models import Project, Pozadavek


def _export_pdf_fallback(project: Project, pozadavek: Pozadavek, target: Path) -> Path:
    lines = [
        "Prehled technickych podminek – MZI",
        "",
        f"Projekt: {project.nazev}",
        f"Pozadavek: {pozadavek.text}",
        "",
        "Faze 1 – kostra. Podminky se zatim nevyplnuji.",
        "Shrnuti: zatim zadne podminky.",
        "Kolize: zadne kolize zatim nebyly nalezeny.",
        "Zdroje: CMZI – Metodicke dokumenty, https://www.cmzi.cz/metodicke-dokumenty",
        "Obrazky: ve Fazi 1 zadne.",
    ]
    # Minimální validní PDF 1.4 s jedním fontem a textovými řádky.
    content_lines = []
    y = 750
    for line in lines:
        safe = line.replace("\\", "").replace("(", "[").replace(")", "]")
        # bez diakritiky ve fallbacku (PDF font Helvetica neumí česky bez embedu)
        safe = (
            safe.replace("á", "a").replace("č", "c").replace("ď", "d")
            .replace("é", "e").replace("ě", "e").replace("í", "i")
            .replace("ň", "n").replace("ó", "o").replace("ř", "r")
            .replace("š", "s").replace("ť", "t").replace("ú", "u")
            .replace("ů", "u").replace("ý", "y").replace("ž", "z")
            .replace("Á", "A").replace("Č", "C").replace("É", "E")
            .replace("Í", "I").replace("Ř", "R").replace("Š", "S")
            .replace("Ž", "Z").replace("–", "-")
        )
        content_lines.append(f"BT /F1 11 Tf 50 {y} Td ({safe}) Tj ET")
        y -= 18
    stream = "\n".join(content_lines).encode("latin-1", errors="ignore")
    objects = []
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    objects.append(
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>"
    )
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    objects.append(
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
        + stream + b"\nendstream"
    )
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref_pos = len(pdf)
    pdf += f"xref\n0 {len(objects)+1}\n".encode()
    pdf += b"0000000000 65535 f \n"
    for off in offsets:
        pdf += f"{off:010d} 00000 n \n".encode()
    pdf += (
        f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    ).encode()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(bytes(pdf))
    return target


def export_pdf(
    project: Project,
    pozadavek: Pozadavek,
    target: Path | None = None,
) -> Path:
    if target is None:
        raise ValueError("target je povinný – cesta k výstupnímu PDF.")
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas

        target.parent.mkdir(parents=True, exist_ok=True)
        c = canvas.Canvas(str(target), pagesize=A4)
        y = 800
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, y, "Přehled technických podmínek – MZI")
        y -= 30
        c.setFont("Helvetica", 11)
        for line in [
            f"Projekt: {project.nazev}",
            f"Požadavek: {pozadavek.text}",
            "",
            "Fáze 1 – kostra. Podmínky se zatím nevyplňují.",
            "Shrnutí: zatím žádné podmínky.",
            "Kolize: žádné kolize zatím nebyly nalezeny.",
            "Zdroje: CMZI – Metodické dokumenty",
            "Obrázky: ve Fázi 1 žádné.",
        ]:
            c.drawString(50, y, line)
            y -= 18
        c.showPage()
        c.save()
        return target
    except ImportError:
        return _export_pdf_fallback(project, pozadavek, target)
