"""Extrakce textu ze vstupu – ve Fázi 1 jen stub.

Fáze 2/3: PDF přes PyMuPDF, DOCX přes python-docx.
Ve Fázi 1: TXT se přečte, ostatní formáty vrátí prázdný text
s poznámkou (soubor je uložený, obsah se zatím nečte).
"""
from __future__ import annotations

from pathlib import Path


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
        try:
            import fitz  # PyMuPDF, volitelné ve Fázi 1

            doc = fitz.open(str(cesta))
            return "\n".join(page.get_text() for page in doc)
        except Exception:
            # Fáze 1: PDF se jen uloží, text se neextrahuje.
            return ""
    return ""
