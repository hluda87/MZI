"""Požadavky na doplnění vstupní dokumentace – kontrolní seznam náležitostí.

Každá položka má fráze (seznamy kmenů). Položka je pokrytá, když je pokrytá
aspoň jedna její fráze; fráze je pokrytá, když pro každé její slovo existuje
v textu projektu slovo začínající tímto kmenem (slova nemusí sousedit).
Kmen = slovo bez koncových samohlásek, min. 4 znaky, kratší slova se berou
celá – fráze v seznamu jsou už uvedené jako kmeny. Stejná logika je
zrcadlená v JavaScriptu v pwa/index.html.
"""
from __future__ import annotations

import re

from src.logic.models import ChybejiciPolozka, Citace
from src.logic.podminky import normalizuj

UVOD = ("Následující náležitosti nebyly ve vstupní dokumentaci nalezeny – "
        "ověřte je a případně dokumentaci doplňte.")
NIC_NECHYBI = "Vstupní dokumentace obsahuje všechny sledované náležitosti."

SEZNAM = [
    {
        "nazev": "Pěstební cíl stromu",
        "co_doplnit": "Doplnit pěstební cíl: jakou funkci má strom na "
            "stanovišti plnit (stín, mikroklima, estetika apod.).",
        "fraze": [["pestebn", "cil"], ["funkc", "strom"]],
        "zdroje": ["Městský standard (IPR 2022)",
                   "Plnění očekávaných funkcí stromu (MHMP 2025)"],
    },
    {
        "nazev": "Stanovištní podmínky a průzkum stanoviště",
        "co_doplnit": "Doplnit popis stanoviště a průzkum (světlo, vítr, "
            "zasolení, zhutnění půdy apod.).",
        "fraze": [["stanovistn", "podmink"], ["pruzkum", "stanovist"],
                  ["popis", "stanovist"]],
        "zdroje": ["Městský standard (IPR 2022)"],
    },
    {
        "nazev": "Prokořenitelný prostor",
        "co_doplnit": "Doplnit objem a rozměry prokořenitelného prostoru.",
        "fraze": [["prokoreniteln"], ["korenov", "prostor"]],
        "zdroje": ["Městský standard (IPR 2022)"],
    },
    {
        "nazev": "Výsadbová jáma",
        "co_doplnit": "Doplnit rozměry a úpravu výsadbové jámy.",
        "fraze": [["vysadbov", "jam"], ["vysadbov", "mis"]],
        "zdroje": ["Městský standard (IPR 2022)"],
    },
    {
        "nazev": "Substrát / zemina",
        "co_doplnit": "Doplnit složení a objem substrátu / zeminy.",
        "fraze": [["substrat"], ["zemin"], ["slozen", "substrat"]],
        "zdroje": ["Městský standard (IPR 2022)",
                   "Standardy hospodaření se srážkovými vodami (Praha 2022)"],
    },
    {
        "nazev": "Druh a kvalita výpěstku",
        "co_doplnit": "Doplnit taxon, obvod kmene, výšku a kořenový bal "
            "výpěstku.",
        "fraze": [["obvod", "kmen"], ["vypest"], ["korenov", "bal"]],
        "zdroje": ["Manuál kvality školkařských výpěstků (TSK 2023)"],
    },
    {
        "nazev": "Technologie a termín výsadby",
        "co_doplnit": "Doplnit postup výsadby a termín (roční období).",
        "fraze": [["postup", "vysadb"], ["technologi", "vysadb"],
                  ["termin", "vysadb"]],
        "zdroje": ["Městský standard (IPR 2022)",
                   "Manuál kvality školkařských výpěstků (TSK 2023)"],
    },
    {
        "nazev": "Kotvení stromu",
        "co_doplnit": "Doplnit způsob a materiál kotvení.",
        "fraze": [["kotven"], ["uvaz"]],
        "zdroje": ["Městský standard (IPR 2022)"],
    },
    {
        "nazev": "Zálivka / závlaha po výsadbě",
        "co_doplnit": "Doplnit množství a četnost zálivky po výsadbě.",
        "fraze": [["zalivk"], ["zavlah"], ["zalev"]],
        "zdroje": ["Městský standard (IPR 2022)"],
    },
    {
        "nazev": "Ochrana stromu při stavebních pracích",
        "co_doplnit": "Doplnit ochranu kmene a kořenů při stavebních "
            "pracích.",
        "fraze": [["ochran", "stavebn"], ["ochran", "kmen"],
                  ["ochran", "koren"]],
        "zdroje": ["Městský standard (IPR 2022)"],
    },
    {
        "nazev": "Údržba a péče po výsadbě",
        "co_doplnit": "Doplnit plán údržby a péče (řez, kontrola, zálivka "
            "v dalších letech).",
        "fraze": [["udrzb"], ["pec", "strom"], ["vychovn", "rez"]],
        "zdroje": ["Městský standard (IPR 2022)",
                   "Standardy hospodaření se srážkovými vodami (Praha 2022)"],
    },
    {
        "nazev": "Hospodaření s dešťovou vodou",
        "co_doplnit": "Doplnit vsakování / retenci / odvodnění dešťové vody.",
        "fraze": [["vsakov"], ["retenc"], ["destov", "vod"], ["odvodnen"]],
        "zdroje": ["Standardy hospodaření se srážkovými vodami (Praha 2022)",
                   "Městský standard (IPR 2022)"],
    },
    {
        "nazev": "Inženýrské sítě",
        "co_doplnit": "Doplnit vyjádření správců sítí a ochranná pásma.",
        "fraze": [["ochrann", "pasm"], ["inzenyrsk", "sit"],
                  ["spravc", "sit"]],
        "zdroje": ["Městský standard (IPR 2022)",
                   "Standardy hospodaření se srážkovými vodami (Praha 2022)"],
    },
]


def _slova(text: str) -> list[str]:
    """Normalizovaná slova textu (malá písmena, bez diakritiky)."""
    return re.findall(r"[a-z0-9]+", normalizuj(text))


def _fraze_pokryta(fraze: list[str], slova: list[str]) -> bool:
    return all(any(s.startswith(kmen) for s in slova) for kmen in fraze)


def _kmeny_polozky(polozka: dict) -> list[str]:
    out: list[str] = []
    for fraze in polozka["fraze"]:
        for kmen in fraze:
            if kmen not in out:
                out.append(kmen)
    return out


def _citace_pro_polozku(
    polozka: dict, vsechny_podminky: list
) -> list[Citace]:
    """Nejvýš 2 nejrelevantnější podmínky, jejichž text obsahuje aspoň
    jeden kmen položky. Pořadí: nejdřív podmínky s nejvíc shodnými kmeny,
    pak s nejdelším shodným kmenem, pak v pořadí zdrojů. (Krátké kmeny
    jako „uvaz" nebo „sit" by jinak vytáhly nesouvisející věty –
    např. „je nutné uvažovat" nebo „v této situaci" – místo vět
    o kotvení či sítích.)
    """
    kmeny = _kmeny_polozky(polozka)
    kandidati = []
    for idx, p in enumerate(vsechny_podminky or []):
        slova = _slova(p.text or "")
        shoda = {k for k in kmeny if any(s.startswith(k) for s in slova)}
        if shoda:
            kandidati.append((len(shoda), max(len(k) for k in shoda), idx, p))
    kandidati.sort(key=lambda t: (-t[0], -t[1], t[2]))
    return [
        Citace(
            text=p.text,
            dokument=p.zdroj_dokument or "",
            kapitola=p.kapitola or "",
            strana=p.zdroj_strana,
        )
        for _, _, _, p in kandidati[:2]
    ]


def najdi_chybejici(
    text_projektu: str, vsechny_podminky: list
) -> list[ChybejiciPolozka]:
    """Vrátí položky kontrolního seznamu, které v textu projektu chybí.

    Detekce běží jen nad textem projektu (spojený text ze všech nahraných
    souborů), ne nad požadavkem. Položka je pokrytá, když je pokrytá
    aspoň jedna její fráze; jinak je chybějící a dostane citace
    podmínek, které ji vyžadují (nejvýš 2).
    """
    slova = _slova(text_projektu)
    vysledky: list[ChybejiciPolozka] = []
    for polozka in SEZNAM:
        if any(_fraze_pokryta(f, slova) for f in polozka["fraze"]):
            continue
        vysledky.append(ChybejiciPolozka(
            nazev=polozka["nazev"],
            co_doplnit=polozka["co_doplnit"],
            zdroje=list(polozka["zdroje"]),
            citace=_citace_pro_polozku(polozka, vsechny_podminky),
        ))
    return vysledky
