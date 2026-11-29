"""Extrakce textu ze vstupu – Fáze 3: PDF přes PyMuPDF (s fallbackem
na pdftotext), DOCX přes python-docx, TXT přímo.

Strany PDF se spojují form feedem (\f), aby citace stran v podmínkách
odpovídaly číslování stran PDF (stejně jako texty zdrojů).
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def _extract_pdf_pymupdf(cesta: Path) -> str:
    try:
        import pymupdf  # PyMuPDF >= 1.24 (dřív `import fitz`)
    except ImportError:
        try:
            import fitz as pymupdf  # starší API
        except ImportError:
            return ""
    try:
        doc = pymupdf.open(str(cesta))
        text = "\f".join(page.get_text() for page in doc)
        doc.close()
        return text
    except Exception:
        return ""


def _extract_pdf_pdftotext(cesta: Path) -> str:
    pdftotext = shutil.which("pdftotext")
    if not pdftotext:
        return ""
    try:
        vysledek = subprocess.run(
            [pdftotext, "-layout", str(cesta), "-"],
            capture_output=True, timeout=120,
        )
        if vysledek.returncode != 0:
            return ""
        # pdftotext odděluje strany form feedem už sám.
        return vysledek.stdout.decode("utf-8", errors="ignore")
    except Exception:
        return ""


def extract_text(cesta: Path) -> str:
    pripona = cesta.suffix.lower()
    if pripona == ".txt":
        try:
            return cesta.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return ""
    if pripona == ".docx":
        try:
            from docx import Document

            doc = Document(str(cesta))
            return "\n".join(p.text for p in doc.paragraphs)
        except Exception:
            return ""
    if pripona == ".pdf":
        text = _extract_pdf_pymupdf(cesta)
        if text.strip():
            return text
        return _extract_pdf_pdftotext(cesta)
    return ""


def spoj_texty(casti: list[tuple[str, str]]) -> str:
    """Spojení textů z více souborů: každý s hlavičkou se svým názvem.

    Stejný formát jako spojTexty() v PWA, aby se chování nelišilo.
    """
    return "\n\n".join(
        "===== " + nazev + " =====\n\n"
        + (text if text else "(text se nepodařilo vytáhnout)")
        for nazev, text in casti
    )
