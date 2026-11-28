"""Znalostní báze CMZI – index dokumentů + text Městského standardu (Fáze 2)."""
from __future__ import annotations

import json
from pathlib import Path

from .storage import CMZI_DIR

INDEX_FILE = CMZI_DIR / "index.json"
STANDARD_TEXT_FILE = CMZI_DIR / "mestsky-standard.txt"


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
