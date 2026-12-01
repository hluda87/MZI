"""Export do PDF – stejný obsah jako DOCX (Fáze 3: podmínky, shrnutí,
kolize, obrázky).

Primárně přes reportlab, když je nainstalovaný. Když není, použije se
jednoduchý validní PDF zápis ze stdlib (textové řádky, více stran).
PDF je bez diakritiky (Helvetica bez vloženého fontu), DOCX diakritiku má.
Vložení fontu je Fáze 4. Obrázky (JPEG) se vkládají jako XObject –
v obou cestách, jeden obrázek na stránku, s popiskem a licencí.
"""
from __future__ import annotations

import textwrap
from pathlib import Path

from src.logic.chybejici_dokumentace import NIC_NECHYBI, UVOD
from src.logic.models import Project, Pozadavek
from src.logic.podminky import ZDROJ_DOKUMENT, hlavni_temata
from src.logic.uvod import sestav_uvod
from src.services.export_docx import _popisek_obrazku
from src.services.storage import PROJECT_ROOT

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


def jpeg_rozmery(data: bytes) -> tuple[int, int]:
    """Rozměry JPEG (šířka, výška) ze SOF markeru, bez externí knihovny."""
    i = 2
    while i < len(data) - 1:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0/1/2
            vyska = int.from_bytes(data[i + 5:i + 7], "big")
            sirka = int.from_bytes(data[i + 7:i + 9], "big")
            return sirka, vyska
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        delka = int.from_bytes(data[i + 2:i + 4], "big")
        i += 2 + delka
    raise ValueError("Rozměry JPEG se nepodařilo zjistit.")


def _nacti_obrazky(obrazky: list | None) -> list[dict]:
    """Z evidence obrázků vrátí jen ty, jejichž soubor existuje,
    s načtenými bajty a rozměry."""
    out = []
    for obrazek in obrazky or []:
        cesta = PROJECT_ROOT / obrazek.get("soubor", "")
        if not cesta.exists():
            continue
        try:
            data = cesta.read_bytes()
            sirka, vyska = jpeg_rozmery(data)
        except (OSError, ValueError):
            continue
        out.append({
            "cesta": cesta, "data": data, "sirka": sirka, "vyska": vyska,
            "popisek": _popisek_obrazku(obrazek),
        })
    return out


def _citace_text(c) -> str:
    zdroj = c.dokument or ""
    if c.kapitola:
        zdroj += f", kap. {c.kapitola}"
    if c.strana:
        zdroj += f", str. {c.strana}"
    return zdroj


def _radky_obsahu(
    project: Project,
    pozadavek: Pozadavek,
    podminky: list,
    kolize: list,
    celkem_podminek: int,
    pocty_zdroju: list | None = None,
    obrazky: list | None = None,
    chybejici: list | None = None,
) -> list[tuple[str, bool]]:
    """Seznam (text, je_nadpis) – zalomený na řádky, stejný pro oba výstupy."""
    out: list[tuple[str, bool]] = []
    pocty_zdroju = pocty_zdroju or []
    obrazky = obrazky or []
    chybejici = chybejici or []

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
    if pocty_zdroju:
        zdroje_text = "; ".join(f"{n} ({p})" for n, p in pocty_zdroju)
        pridej(
            "Faze 3 – podminky vytahuje aplikace sama z textu zdroju "
            f"({zdroje_text}). Kazda podminka je doslovna veta ze zdroje, "
            "nic se nevymysli."
        )
    else:
        pridej(
            "Faze 3 – podminky vytahuje aplikace sama z textu "
            f"{ZDROJ_DOKUMENT} a dalsich zdroju. Kazda podminka je "
            "doslovna veta ze zdroje, nic se nevymysli."
        )
    out.append(("", False))
    pridej("Uvod", nadpis=True)
    for odstavec in sestav_uvod(
        project.nazev, pozadavek.text, len(podminky),
        len(pocty_zdroju) if pocty_zdroju else 1,
        len(kolize), len(chybejici),
    ):
        pridej(_bez_diakritiky(odstavec))
    out.append(("", False))
    pridej("Shrnuti", nadpis=True)
    if podminky:
        temata = hlavni_temata(podminky)
        pridej(
            f"Nalezeno {len(podminky)} podminek k pozadavku "
            f"(ze {celkem_podminek} vytezenych ze zdroju). "
            f"Hlavni temata: {'; '.join(temata)}. "
            f"Kolizi nalezeno: {len(kolize)}. "
            f"Chybi doplnit: {len(chybejici)} nalezitosti."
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
    pridej("Pozadavky na doplneni vstupni dokumentace", nadpis=True)
    pridej(_bez_diakritiky(UVOD))
    if not chybejici:
        pridej(_bez_diakritiky(NIC_NECHYBI))
    else:
        for pol in chybejici:
            pridej("- " + _bez_diakritiky(pol.nazev))
            pridej("  " + _bez_diakritiky(pol.co_doplnit))
            if pol.citace:
                for c in pol.citace:
                    pridej(
                        "  Vyzaduje napr.: \"" + _bez_diakritiky(c.text)
                        + "\" [" + _bez_diakritiky(_citace_text(c)) + "]"
                    )
            else:
                pridej(
                    "  Zdroj: " + _bez_diakritiky("; ".join(pol.zdroje)) + "."
                )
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
    for nazev, pocet in pocty_zdroju:
        pridej(f"{nazev} ({pocet} vytezenych podminek).")
    if not pocty_zdroju:
        pridej(
            f"{ZDROJ_DOKUMENT} – lokalni text data/cmzi/mestsky-standard.txt "
            f"({celkem_podminek} vytezenych podminek)."
        )
    out.append(("", False))
    pridej("Obrazky", nadpis=True)
    if not obrazky:
        pridej("K tomuto prehledu nebyly pripojeny zadne obrazky.")
    else:
        pridej(
            f"Obrazky ({len(obrazky)}) jsou na nasledujicich stranach, "
            "kazdy s popiskem a licenci."
        )
        for obrazek in obrazky:
            pridej(_popisek_obrazku(obrazek))
    return [(radek, nadpis) for radek, nadpis in out]


def _rozmery_obrazku_na_stranku(sirka: int, vyska: int) -> tuple[float, float]:
    """Vejde se na A4 s okraji 50 pt, popisek nahoře (max 495 × 650 pt)."""
    w = min(495.0, 650.0 * sirka / vyska)
    return w, w * vyska / sirka


def _export_pdf_fallback(
    project: Project,
    pozadavek: Pozadavek,
    podminky: list,
    kolize: list,
    celkem_podminek: int,
    target: Path,
    pocty_zdroju: list | None = None,
    obrazky: list | None = None,
    chybejici: list | None = None,
) -> Path:
    radky = _radky_obsahu(
        project, pozadavek, podminky, kolize, celkem_podminek,
        pocty_zdroju=pocty_zdroju, obrazky=obrazky, chybejici=chybejici,
    )
    # Rozdělení textu na strany (A4, okraje 50 pt, řádek 18 pt).
    strany: list[list[tuple[int, str]]] = [[]]
    y = 750
    for text, _nadpis in radky:
        if y < 60:
            strany.append([])
            y = 750
        strany[-1].append((y, text))
        y -= 18
    imgs = _nacti_obrazky(obrazky)
    # Objekty: 1 katalog, 2 stránky, 3 font; pak pro každou textovou
    # stranu stránka + obsah; pak pro každý obrázek XObject + stránka
    # + obsah. Čísla objektů se počítají průběžně.
    objekty: list[bytes] = []
    cislo_stranky: list[int] = []
    idx = 1
    objekty.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    idx += 1
    idx_stranek = idx  # objekt 2 = Pages, doplní se až po známosti stran
    objekty.append(b"")  # placeholder
    idx += 1
    objekty.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    idx += 1
    for strana in strany:
        cislo_stranky.append(idx)
        obsah = []
        for yy, text in strana:
            safe = _bez_diakritiky(text).replace("\\", "").replace("(", "[").replace(")", "]")
            safe = safe.encode("latin-1", errors="ignore").decode("latin-1")
            obsah.append(f"BT /F1 11 Tf 50 {yy} Td ({safe}) Tj ET")
        stream = "\n".join(obsah).encode("latin-1", errors="ignore")
        cislo_obsahu = idx + 1
        objekty.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R >> >> "
            f"/Contents {cislo_obsahu} 0 R >>".encode()
        )
        idx += 1
        objekty.append(
            b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
            + stream + b"\nendstream"
        )
        idx += 1
    for j, img in enumerate(imgs):
        cislo_img = idx
        w_pt, h_pt = _rozmery_obrazku_na_stranku(img["sirka"], img["vyska"])
        x = (595 - w_pt) / 2
        y_img = 770 - h_pt
        popisek = _bez_diakritiky(img["popisek"])
        radky_popisku = textwrap.wrap(
            popisek, width=_SIRKA_RADKU, break_long_words=False,
            break_on_hyphens=False,
        ) or [""]
        obsah = []
        yy = 800
        for radek in radky_popisku[:2]:
            safe = radek.replace("\\", "").replace("(", "[").replace(")", "]")
            safe = safe.encode("latin-1", errors="ignore").decode("latin-1")
            obsah.append(f"BT /F1 11 Tf 50 {yy} Td ({safe}) Tj ET")
            yy -= 18
        obsah.append(
            f"q {w_pt:.1f} 0 0 {h_pt:.1f} {x:.1f} {y_img:.1f} cm "
            f"/Im{j + 1} Do Q"
        )
        stream = "\n".join(obsah).encode("latin-1", errors="ignore")
        cislo_stranky.append(idx + 1)
        cislo_obsahu = idx + 2
        objekty.append(
            b"<< /Type /XObject /Subtype /Image /Width "
            + str(img["sirka"]).encode()
            + b" /Height " + str(img["vyska"]).encode()
            + b" /ColorSpace /DeviceRGB /BitsPerComponent 8 "
            b"/Filter /DCTDecode /Length " + str(len(img["data"])).encode()
            + b" >>\nstream\n" + img["data"] + b"\nendstream"
        )
        idx += 1
        objekty.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R >> "
            f"/XObject << /Im{j + 1} {cislo_img} 0 R >> >> "
            f"/Contents {cislo_obsahu} 0 R >>".encode()
        )
        idx += 1
        objekty.append(
            b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
            + stream + b"\nendstream"
        )
        idx += 1
    kids = " ".join(f"{c} 0 R" for c in cislo_stranky)
    objekty[idx_stranek - 1] = (
        f"<< /Type /Pages /Kids [{kids}] /Count {len(cislo_stranky)} >>"
    ).encode()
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
    pocty_zdroju: list | None = None,
    obrazky: list | None = None,
    chybejici: list | None = None,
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
            project, pozadavek, podminky, kolize, celkem_podminek,
            pocty_zdroju=pocty_zdroju, obrazky=obrazky, chybejici=chybejici,
        ):
            if y < 50:
                c.showPage()
                y = 800
            c.setFont("Helvetica-Bold" if nadpis else "Helvetica",
                      14 if nadpis else 11)
            c.drawString(50, y, _bez_diakritiky(text))
            y -= 20 if nadpis else 16
        for img in _nacti_obrazky(obrazky):
            c.showPage()
            w_pt, h_pt = _rozmery_obrazku_na_stranku(img["sirka"], img["vyska"])
            x = (595 - w_pt) / 2
            y_img = 770 - h_pt
            c.setFont("Helvetica", 11)
            yy = 800
            for radek in textwrap.wrap(
                _bez_diakritiky(img["popisek"]), width=_SIRKA_RADKU,
                break_long_words=False, break_on_hyphens=False,
            )[:2]:
                c.drawString(50, yy, radek)
                yy -= 18
            c.drawImage(str(img["cesta"]), x, y_img,
                        width=w_pt, height=h_pt)
        c.showPage()
        c.save()
        return target
    except ImportError:
        return _export_pdf_fallback(
            project, pozadavek, podminky, kolize, celkem_podminek, target,
            pocty_zdroju=pocty_zdroju, obrazky=obrazky, chybejici=chybejici,
        )
