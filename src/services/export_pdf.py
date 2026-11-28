"""Export do PDF – stejný obsah jako DOCX (Fáze 2: podmínky, shrnutí, kolize).

Primárně přes reportlab, když je nainstalovaný. Když není, použije se
jednoduchý validní PDF zápis ze stdlib (textové řádky, více stran).
PDF je bez diakritiky (Helvetica bez vloženého fontu), DOCX diakritiku má.
Vložení fontu je Fáze 4.
"""
from __future__ import annotations

import textwrap
from pathlib import Path

from src.logic.models import Project, Pozadavek
from src.logic.podminky import ZDROJ_DOKUMENT, hlavni_temata

_SIRKA_RADKU = 90  # znaků na řádek (Helvetica 11 na A4 s okraji 50 pt)

_NAHRADY = {
    "á": "a", "č": "c", "ď": "d", "é": "e", "ě": "e", "í": "i",
    "ň": "n", "ó": "o", "ř": "r", "š": "s", "ť": "t", "ú": "u",
    "ů": "u", "ý": "y", "ž": "z", "Á": "A", "Č": "C", "Ď": "D",
    "É": "E", "Ě": "E", "Í": "I", "Ň": "N", "Ó": "O", "Ř": "R",
    "Š": "S", "Ť": "T", "Ú": "U", "Ů": "U", "Ý": "Y", "Ž": "Z",
    "–": "-", "—": "-", "„": '"', "“": '"', "×": "x", "≥": ">=",
    "≤": "<=", "•": "-", "−": "-",
}


def _bez_diakritiky(text: str) -> str:
    return "".join(_NAHRADY.get(c, c) for c in text)


def _radky_obsahu(
    project: Project,
    pozadavek: Pozadavek,
    podminky: list,
    kolize: list,
    celkem_podminek: int,
) -> list[tuple[str, bool]]:
    """Seznam (text, je_nadpis) – zalomený na řádky, stejný pro oba výstupy."""
    out: list[tuple[str, bool]] = []

    def pridej(text: str, nadpis: bool = False):
        for radek in textwrap.wrap(
            text, width=_SIRKA_RADKU, break_long_words=False,
            break_on_hyphens=False,
        ) or [""]:
            out.append((radek, nadpis))

    pridej("Prehled technickych podminek – MZI", nadpis=True)
    out.append(("", False))
    pridej(f"Projekt: {project.nazev}")
    pridej(f"Pozadavek: {pozadavek.text}")
    out.append(("", False))
    pridej(
        "Faze 2 – podminky vytahuje aplikace sama z textu "
        f"{ZDROJ_DOKUMENT} (strany PDF, kapitoly). Kazda podminka je "
        "doslovna veta ze standardu, nic se nevymysli."
    )
    out.append(("", False))
    pridej("Shrnuti", nadpis=True)
    if podminky:
        temata = hlavni_temata(podminky)
        pridej(
            f"Nalezeno {len(podminky)} podminek k pozadavku "
            f"(ze {celkem_podminek} vytezenych ze standardu). "
            f"Hlavni temata: {'; '.join(temata)}. "
            f"Kolizi nalezeno: {len(kolize)}."
        )
    else:
        pridej(
            "Zadne podminky se k pozadavku nepriradily. Zkuste pozadavek "
            "upresnit, nebo zkontrolujte, ze nahrany projekt obsahuje text."
        )
    out.append(("", False))
    pridej("Prehled technickych podminek", nadpis=True)
    if not podminky:
        pridej("Zadne podminky zatim nebyly nalezeny.")
    for i, p in enumerate(podminky, start=1):
        zdroj = p.zdroj_dokument or ZDROJ_DOKUMENT
        if p.kapitola:
            zdroj += f", kap. {p.kapitola}"
        if p.zdroj_strana:
            zdroj += f", str. {p.zdroj_strana}"
        pridej(f"{i}. [{zdroj}] {p.text}")
        if p.shoda_slova:
            pridej("   Shoda: " + ", ".join(p.shoda_slova))
        out.append(("", False))
    pridej("Kolize s jinymi standardy", nadpis=True)
    if not kolize:
        pridej("Zadne kolize zatim nebyly nalezeny.")
    else:
        for k in kolize:
            pridej(f"- {k.nazev or 'Kolize'} (zavaznost: {k.zavaznost})")
            pridej(f"  Strana A: {k.podminka_a}")
            pridej(f"  Strana B: {k.podminka_b}")
            pridej(f"  {k.popis}")
            out.append(("", False))
    pridej("Zdroje", nadpis=True)
    pridej("CMZI – Metodicke dokumenty: https://www.cmzi.cz/metodicke-dokumenty")
    pridej(
        f"{ZDROJ_DOKUMENT} – lokalni text data/cmzi/mestsky-standard.txt "
        f"({celkem_podminek} vytezenych podminek)."
    )
    out.append(("", False))
    pridej("Obrazky", nadpis=True)
    pridej("Ve Fazi 2 zadne obrazky. Hledani obrazku je Faze 3.")
    return [(radek, nadpis) for radek, nadpis in out]


def _export_pdf_fallback(
    project: Project,
    pozadavek: Pozadavek,
    podminky: list,
    kolize: list,
    celkem_podminek: int,
    target: Path,
) -> Path:
    radky = _radky_obsahu(project, pozadavek, podminky, kolize, celkem_podminek)
    # Rozdělení na strany (A4, okraje 50 pt, řádek 18 pt).
    strany: list[list[str]] = [[]]
    y = 750
    for text, _nadpis in radky:
        if y < 60:
            strany.append([])
            y = 750
        strany[-1].append((y, text))
        y -= 18
    # Objekty: 1 katalog, 2 stránky, 3 font, pak pro každou stranu
    # stránka (4+2i) a obsah (5+2i).
    n = len(strany)
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(n))
    objekty: list[bytes] = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {n} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    for i, strana in enumerate(strany):
        objekty.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R >> >> "
            f"/Contents {5 + 2 * i} 0 R >>".encode()
        )
        obsah = []
        for yy, text in strana:
            safe = _bez_diakritiky(text).replace("\\", "").replace("(", "[").replace(")", "]")
            safe = safe.encode("latin-1", errors="ignore").decode("latin-1")
            obsah.append(f"BT /F1 11 Tf 50 {yy} Td ({safe}) Tj ET")
        stream = "\n".join(obsah).encode("latin-1", errors="ignore")
        objekty.append(
            b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
            + stream + b"\nendstream"
        )
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objekty, start=1):
        offsets.append(len(pdf))
        pdf += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref_pos = len(pdf)
    pdf += f"xref\n0 {len(objekty) + 1}\n".encode()
    pdf += b"0000000000 65535 f \n"
    for off in offsets:
        pdf += f"{off:010d} 00000 n \n".encode()
    pdf += (
        f"trailer\n<< /Size {len(objekty) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    ).encode()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(bytes(pdf))
    return target


def export_pdf(
    project: Project,
    pozadavek: Pozadavek,
    podminky: list | None = None,
    kolize: list | None = None,
    target: Path | None = None,
    celkem_podminek: int = 0,
) -> Path:
    if target is None:
        raise ValueError("target je povinný – cesta k výstupnímu PDF.")
    podminky = podminky or []
    kolize = kolize or []
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas

        target.parent.mkdir(parents=True, exist_ok=True)
        c = canvas.Canvas(str(target), pagesize=A4)
        y = 800
        for text, nadpis in _radky_obsahu(
            project, pozadavek, podminky, kolize, celkem_podminek
        ):
            if y < 50:
                c.showPage()
                y = 800
            c.setFont("Helvetica-Bold" if nadpis else "Helvetica",
                      14 if nadpis else 11)
            c.drawString(50, y, _bez_diakritiky(text))
            y -= 20 if nadpis else 16
        c.showPage()
        c.save()
        return target
    except ImportError:
        return _export_pdf_fallback(
            project, pozadavek, podminky, kolize, celkem_podminek, target
        )
