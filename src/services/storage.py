"""Ukládání na disk – projekty, index, výstupy. Žádná logika podmínek."""
from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
OUTPUTS_DIR = DATA_DIR / "outputs"
CMZI_DIR = DATA_DIR / "cmzi"
PROJECTS_INDEX = DATA_DIR / "projects.json"
HISTORIE_FILE = OUTPUTS_DIR / "historie.json"


def ensure_dirs() -> None:
    for d in (UPLOADS_DIR, OUTPUTS_DIR, CMZI_DIR, DATA_DIR / "sample"):
        d.mkdir(parents=True, exist_ok=True)


def save_upload(file_bytes: bytes, nazev_souboru: str, project_id: str) -> Path:
    """Uloží nahraný soubor do data/uploads/<project_id>_<nazev>. Vrátí cestu."""
    ensure_dirs()
    safe_name = Path(nazev_souboru).name
    target = UPLOADS_DIR / f"{project_id}_{safe_name}"
    target.write_bytes(file_bytes)
    return target


def load_projects_index() -> list:
    if not PROJECTS_INDEX.exists():
        return []
    try:
        return json.loads(PROJECTS_INDEX.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def append_project_to_index(project_dict: dict) -> None:
    ensure_dirs()
    items = load_projects_index()
    items.append(project_dict)
    PROJECTS_INDEX.write_text(
        json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def nacti_historii() -> list:
    """Vrátí seznam vygenerovaných přehledů z data/outputs/historie.json
    (jen metadata, ne soubory)."""
    if not HISTORIE_FILE.exists():
        return []
    try:
        data = json.loads(HISTORIE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def pridej_do_historie(zaznam: dict) -> None:
    """Připíše záznam o vygenerovaném přehledu do historie.json
    (uchovává se posledních 50 záznamů)."""
    ensure_dirs()
    items = nacti_historii()
    items.append(zaznam)
    HISTORIE_FILE.write_text(
        json.dumps(items[-50:], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
