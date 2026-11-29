"""Datový model MZI – čisté datové třídy, žádná I/O logika."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Optional
import uuid


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


@dataclass
class Project:
    id: str = field(default_factory=_new_id)
    nazev: str = ""
    soubor: str = ""  # cesta k uloženému souboru v data/uploads
    nahran_at: str = field(default_factory=_now)
    text: str = ""  # vytěžený text; ve Fázi 1 jen stub / prázdný

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Pozadavek:
    id: str = field(default_factory=_new_id)
    project_id: str = ""
    text: str = ""
    vytvoren_at: str = field(default_factory=_now)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class TechnickaPodminka:
    id: str = field(default_factory=_new_id)
    nazev: str = ""
    text: str = ""
    zdroj_dokument: str = ""
    zdroj_strana: Optional[int] = None
    plati_pro_projekt: bool = True
    priorita: str = "střední"  # nízká / střední / vysoká
    # Fáze 2: kapitola standardu ("C.1.2 Požadavky na výsadbu…"),
    # skóre přiřazení k požadavku a slova, která sedí (proč se přiřadila).
    kapitola: str = ""
    skore: float = 0.0
    shoda_slova: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Kolize:
    id: str = field(default_factory=_new_id)
    nazev: str = ""  # Fáze 2: jméno páru, např. "Kořenový prostor × sítě"
    podminka_a: str = ""
    podminka_b: str = ""
    popis: str = ""
    zavaznost: str = "střední"  # nízká / střední / vysoká

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Citace:
    """Citace jedné podmínky ze zdroje (u chybějící náležitosti)."""
    text: str = ""
    dokument: str = ""
    kapitola: str = ""
    strana: Optional[int] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ChybejiciPolozka:
    """Náležitost vstupní dokumentace, která v projektu nebyla nalezena."""
    id: str = field(default_factory=_new_id)
    nazev: str = ""
    co_doplnit: str = ""
    zdroje: list = field(default_factory=list)
    citace: list = field(default_factory=list)  # list[Citace], nejvýš 2

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Obrazek:
    id: str = field(default_factory=_new_id)
    url: str = ""
    licence: str = ""
    lokalni_cesta: str = ""
    popisek: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Vystup:
    id: str = field(default_factory=_new_id)
    project_id: str = ""
    docx_cesta: str = ""
    pdf_cesta: str = ""
    vytvoren_at: str = field(default_factory=_now)

    def to_dict(self) -> dict:
        return asdict(self)
