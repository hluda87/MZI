"""Znalostní báze CMZI – ve Fázi 1 jen index, soubory až ve Fázi 3."""
from __future__ import annotations

import json
from pathlib import Path

from .storage import CMZI_DIR

INDEX_FILE = CMZI_DIR / "index.json"


def load_knowledge_base() -> list[dict]:
    """Vrátí seznam dokumentů CMZI ze data/cmzi/index.json."""
    if not INDEX_FILE.exists():
        return []
    try:
        data = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []
