"""Validace vstupů – čisté funkce, snadno testovatelné."""
from __future__ import annotations

POVOLENE_PRIPONY = {".pdf", ".docx", ".txt"}
MAX_POZADEK_DELKA = 2000


def validate_pozadavek(text: str) -> str:
    """Vrátí očištěný požadavek, nebo vyhodí ValueError."""
    if text is None:
        raise ValueError("Požadavek nesmí být prázdný.")
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Požadavek nesmí být prázdný.")
    if len(cleaned) > MAX_POZADEK_DELKA:
        raise ValueError(
            f"Požadavek je moc dlouhý ({len(cleaned)} znaků, maximum je {MAX_POZADEK_DELKA})."
        )
    return cleaned


def validate_project_file(nazev_souboru: str) -> str:
    """Vrátí příponu malými písmeny, nebo vyhodí ValueError."""
    if not nazev_souboru or "." not in nazev_souboru:
        raise ValueError("Soubor projektu musí mít příponu PDF, DOCX nebo TXT.")
    pripona = "." + nazev_souboru.rsplit(".", 1)[-1].lower()
    if pripona not in POVOLENE_PRIPONY:
        raise ValueError(
            f"Nepodporovaný formát '{pripona}'. Povolené jsou: PDF, DOCX, TXT."
        )
    return pripona
