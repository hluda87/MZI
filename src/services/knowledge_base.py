"""Znalostní báze CMZI – index dokumentů + texty zdrojů (Fáze 2 + 3).

Fáze 3: čtyři zdroje podmínek – Městský standard, Plnění očekávaných
funkcí stromu, Manuál kvality školkařských výpěstků a Standardy
hospodaření se srážkovými vodami (HDV). Metodika tvorby pěstebních
cílů se jako stažitelné PDF nepodařilo dohledat (viz SPEC.md).
"""
from __future__ import annotations

import json
from pathlib import Path

from .storage import CMZI_DIR, DATA_DIR

INDEX_FILE = CMZI_DIR / "index.json"
STANDARD_TEXT_FILE = CMZI_DIR / "mestsky-standard.txt"
HDV_TEXT_FILE = DATA_DIR / "hdv.txt"
OBRAZKY_FILE = CMZI_DIR / "obrazky.json"

# (zobrazovaný název zdroje, soubor s textem)
ZDROJE = [
    ("Městský standard (IPR 2022)", CMZI_DIR / "mestsky-standard.txt"),
    ("Plnění očekávaných funkcí stromu (MHMP 2025)",
     CMZI_DIR / "funkce.txt"),
    ("Manuál kvality školkařských výpěstků (TSK 2023)",
     CMZI_DIR / "manual.txt"),
    ("Standardy hospodaření se srážkovými vodami (Praha 2022)",
     DATA_DIR / "hdv.txt"),
]


def load_knowledge_base() -> list[dict]:
    """Vrátí seznam dokumentů CMZI ze data/cmzi/index.json."""
    if not INDEX_FILE.exists():
        return []
    try:
        data = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def load_standard_text() -> str:
    """Vrátí text Městského standardu (data/cmzi/mestsky-standard.txt),
    strany oddělené form feed. Prázdný řetězec, když soubor chybí."""
    try:
        return STANDARD_TEXT_FILE.read_text(encoding="utf-8")
    except OSError:
        return ""


def nacti_vsechny_zdroje() -> list[tuple[str, str]]:
    """Vrátí [(název zdroje, text), …] pro všechny dostupné zdroje
    podmínek. Chybějící soubor se přeskočí (zdroj pak není ve výstupu)."""
    out: list[tuple[str, str]] = []
    for nazev, cesta in ZDROJE:
        try:
            text = cesta.read_text(encoding="utf-8")
        except OSError:
            continue
        if text.strip():
            out.append((nazev, text))
    return out


def nacti_obrazky() -> list[dict]:
    """Vrátí evidenci obrázků z data/cmzi/obrazky.json
    (soubor, popisek, zdroj, licence, autor, URL)."""
    if not OBRAZKY_FILE.exists():
        return []
    try:
        data = json.loads(OBRAZKY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []
