"""Fáze 2 + 3 – jádro a logika: výtah podmínek ze zdrojů, přiřazení
k požadavku a kolize. Čisté funkce, žádná I/O logika.

Aplikace SAMA vytahuje podmínky z textů zdrojů (Městský standard,
Plnění funkcí stromu, Manuál kvality výpěstků, Standardy HDV):
rozdělí text na kapitoly, najde normativní věty (musí, nesmí, je nutné…),
každou doslovně, s citací (dokument + kapitola + strana PDF). Nic se
nevymýšlí. Stejná logika je zrcadlená v JavaScriptu v pwa/index.html.
"""
from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

from src.logic.models import Kolize, TechnickaPodminka

ZDROJ_DOKUMENT = "Městský standard (IPR 2022)"

# --- laděné konstanty (ověřeno na testovacím případu) ---
PRAH = 10.0  # minimální skóre, aby se podmínka vůbec přiřadila
LIMIT = 20  # nejvýš tolik podmínek ve výstupu (seřazených podle skóre)
VAHA_POZADAVEK = 10.0  # požadavek určuje téma
VAHA_PROJEKT = 0.1  # text projektu jen doladí pořadí
VAHA_TEXT = 1
VAHA_KAPITOLA = 2

NADPIS = re.compile(r"^\s*([A-D](?:\.\d+){1,4})\s+(.+?)\s*$")
HOLY_KOD = re.compile(r"^\s*([A-D](?:\.\d+){1,4})\.?\s*$", re.I)

# Obecný nadpis pro dokumenty bez písmenných kódů (HDV, manuál):
# číslovaný nadpis "3.2 Název" nebo holý číslovaný kód "5.1.1" s názvem
# na dalším řádku. Názvy kapitol se berou z obsahu (strana s prvním
# řádkem "obsah"), stejně jako u písmenných kódů.
CISLOVANY_NADPIS = re.compile(r"^\s*(\d+(?:\.\d+){0,3})\.?\s+(\S.{2,90})$")
HOLY_CISLO = re.compile(r"^\s*(\d+\.\d+(?:\.\d+){0,2})\.?\s*$")

# Normativní věty – jen silné vzory. Volné "požadav*" se záměrně
# nepoužívá: v textu standardu se vyskytuje i v popisných větách.
# Vzory jsou bez diakritiky a testují se na normalizované větě, aby se
# chovaly stejně v Pythonu i v JavaScriptu (PWA).
NORMATIVNI = [
    r"\bmusi\b", r"\bnesmi\b", r"\bje nutne\b", r"\bje treba\b",
    r"\bma byt\b", r"\bmusi byt\b", r"\bminimalne\b",
    r"\bnejmene\b", r"\bnejvyse\b", r"\bdoporucuje se\b", r"\bje zakazano\b",
    r"\bje nutno\b", r"\bje povin\w*\b", r"\bpovinnost\b",
    r"\bmel by\b", r"\bmela by\b", r"\bmelo by\b", r"\bmeli by\b",
    r"\bmely by\b", r"\bpozaduje se\b", r"\bje pozadovano\b",
    r"\bje nezbytne\b", r"\bje potrebne\b",
]
NORM_RE = re.compile("|".join(NORMATIVNI))

ZKRATKY = ["např", "tzv", "č", "čl", "str", "obr", "tab", "odst", "ing",
           "mgr", "ph", "csc", "dr", "prof", "doc", "atd", "apod", "min",
           "max", "tj", "tzn", "příp", "pozn", "vyd", "roč", "sv", "cca",
           "aj", "mj", "vs", "m", "mm", "cm", "km", "ha", "kg", "ks", "l"]

STOP_SLOVA = set("""a i v na se je to ze s z do o k u pro jako ale nebo po pri od za ze ve ke bez
pred nad pod mezi ktery ktera ktere kteri ten ta toto tento tato tyto tam zde tu tim
tom te ty ti on ona ono oni ony jeho jeji jejich nas vas svuj sve svoji jsem jsi
jsme jste jsou byl byla bylo byt ma maji mel meli mit muj moje taky pak jiz jen
jeste ani az tak tedy proto protoze kdyz pokud aby jak co kdo kde kam kdy proc
bude budou bylo byla byli byly muset take dle nebo at""".split())
# Obecná slova, která se vyskytují skoro v každé podmínce (bez rozlišení).
STOP_GENERICKE = {"musi", "nesmi", "byt", "je", "jsou", "bude", "budou",
                  "ma", "maji", "nutne", "nutno", "treba", "minimalne",
                  "nejmene", "nejvyse"}

USEKNUTE_KONCE = re.compile(
    r"\b(a|i|nebo|či|v|s|k|na|pro|dle|podle|včetně|jako|že|aby)$")

# Startovní seznam kolizí. Každá strana = seznam alternativ; alternativa =
# množina kmenů, podmínka stranu splňuje, když každému kmenu některé
# alternativy odpovídá slovo podmínky začínající tímto kmenem (prefix).
# Kmeny mají zpravidla 4 znaky; delší kmen odliší slova se stejným
# 4znakovým kmenem (např. „podsk" = jen podsklepení, ne „podstatně").
KOLIZE = [
    {
        "nazev": "Ochranné pásmo inženýrských sítí × výsadba",
        "a": [{"ochr", "pasm"}, {"pasm", "inze"}, {"pasm", "site"}],
        "b": [{"vysa"}],
        "vysvetleni": "Výsadba v ochranném pásmu inženýrských sítí je omezená – "
            "je třeba ověřit ochranná pásma sítí (ČSN 73 6005) a koordinovat "
            "výsadbu s jejich správci.",
        "zavaznost": "vysoká",
    },
    {
        "nazev": "Kořenový prostor × inženýrské sítě / zpevněné plochy",
        "a": [{"kore", "pros"}],
        "b": [{"inze", "site"}, {"zpev", "ploc"}],
        "vysvetleni": "Kořenový prostor stromu se nesmí dostat do konfliktu "
            "s inženýrskými sítěmi ani se zpevněnými plochami – je třeba "
            "zajistit dostatečný prokořenitelný prostor mimo sítě a zpevnění.",
        "zavaznost": "vysoká",
    },
    {
        "nazev": "Vsakování srážkové vody × základy / podsklepení",
        "a": [{"vsak"}, {"sraz", "vody"}],
        # „podsk" (5 znaků) záměrně místo „pods": 4znakový kmen „pods"
        # by sedl i na „podstatně" (ověřeno: ve zdrojích je) a kolize by
        # falešně vyskakovala na podmínkách o podstatném šíření kořenů.
        "b": [{"zakl"}, {"podsk"}],
        "vysvetleni": "Vsakování srážkové vody u stromů nesmí ohrozit základy "
            "staveb ani podsklepení – vsakovací prvky je třeba umístit "
            "v dostatečné vzdálenosti od staveb.",
        "zavaznost": "střední",
    },
    {
        "nazev": "Ochrana stromů při stavebních pracích × stavební činnost "
                 "v zóně kořenového prostoru",
        "a": [{"ochr", "stav", "prac"}],
        "b": [{"stav", "cinn"}, {"zona", "kore", "stav"}],
        "vysvetleni": "Stavební činnost v zóně ochrany kořenového prostoru "
            "je přípustná jen za podmínek ochrany stromů (kap. C.3) – je třeba "
            "dodržet ochranná opatření a přípustné činnosti podle zóny.",
        "zavaznost": "vysoká",
    },
]


def normalizuj(text: str) -> str:
    """Malá písmena, bez diakritiky."""
    s = unicodedata.normalize("NFD", (text or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def kmen(token: str) -> str:
    """Hrubý český kmen: první 4 znaky (u kratších celý token).
    Sjednotí tvary jako výsadba/výsadbu/výsadbový, stromu/stromy/stromořadí."""
    return token[:4] if len(token) >= 4 else token


def tokenizuj(text: str) -> list[str]:
    """Normalizované kmeny slov; stop-slova, obecná slova a čísla pryč."""
    out = []
    for t in re.findall(r"[a-z0-9]+", normalizuj(text)):
        if len(t) < 3 or t in STOP_SLOVA or t in STOP_GENERICKE or t.isdigit():
            continue
        out.append(kmen(t))
    return out


def _cisti_nadpis(nazev: str) -> str:
    nazev = re.sub(r"[\t ]+\d+\s*$", "", nazev.strip())
    return re.sub(r"\s+", " ", nazev)


def _muze_nadpis(radky: list[str], j: int) -> bool:
    """Nadpis smí začít jen na začátku stránky, po prázdném řádku, po větě
    s koncovou interpunkcí, po jiném nadpisu, nebo po řádku názvu (krátký,
    velkým písmenem, bez koncové interpunkce). Zabrání záměně zalomené
    věty (např. 'B.2.4.' na konci věty) za nadpis."""
    for k in range(j - 1, -1, -1):
        prev = radky[k].strip()
        if not prev:
            return True
        if re.search(r"[.!?…:;]$", prev):
            return True
        if NADPIS.match(radky[k]) or HOLY_KOD.match(radky[k]):
            return True
        if len(prev) < 55 and prev[0].isupper():
            return True  # řádek názvu předchozího nadpisu
        return False
    return True


def rozdel_na_kapitoly(text: str) -> list[dict]:
    """Rozdělí text standardu na kapitoly podle nadpisů (A.1, B.2.1, …).

    Nadpisy jsou v těle dvojího druhu: 'KÓD Název' v řádku, nebo holý kód
    (záhlaví stránky / nadpis sekce), po kterém následují řádky názvu.
    Názvy kapitol se berou z obsahu (strana s prvním řádkem 'obsah'),
    tělo před prvním nadpisem (titul, tiráž, obsah, úvod, rejstřík) se
    přeskočí. Vrací [{kod, nazev, bloky: [(strana_pdf, radek), …]}].
    Strana PDF = pořadí části po rozdělení podle form feed (včetně prázdných).
    """
    parts = text.split("\f")
    registr: dict[str, str] = {}
    toc_strana = None
    for i, p in enumerate(parts, start=1):
        radky = p.split("\n")
        # Obsah může začínat až za prázdnými řádky (zalomení stran).
        prvni = [ln.strip().lower() for ln in radky if ln.strip()][:3]
        if "obsah" in prvni:
            toc_strana = i
            for ln in radky:
                m = NADPIS.match(ln)
                if m:
                    registr[m.group(1).upper()] = _cisti_nadpis(m.group(2))
            break

    kapitoly: dict[str, dict] = {}
    poradi: list[str] = []
    aktualni = None

    def prepni(kod: str, nazev: str | None = None):
        nonlocal aktualni
        kod = kod.upper()
        if kod not in kapitoly:
            titul = registr.get(kod) or nazev or kod
            kapitoly[kod] = {"kod": kod, "nazev": titul, "bloky": []}
            poradi.append(kod)
        aktualni = kapitoly[kod]

    for i, p in enumerate(parts, start=1):
        if toc_strana and i <= toc_strana:
            continue
        radky = p.split("\n")
        j = 0
        while j < len(radky):
            ln = radky[j]
            m = NADPIS.match(ln)
            if m and _muze_nadpis(radky, j):
                kod = m.group(1).upper()
                nazev = _cisti_nadpis(m.group(2))
                # pokračování nadpisu na dalším řádku (krátký, malým písmenem)
                if j + 1 < len(radky):
                    dalsi = radky[j + 1].strip()
                    if (dalsi and len(dalsi) < 60 and dalsi[0].islower()
                            and not re.search(r"[.!?;:]$", dalsi)
                            and not NADPIS.match(dalsi)
                            and not HOLY_KOD.match(dalsi)):
                        nazev = nazev + " " + re.sub(r"\s+", " ", dalsi)
                        j += 1
                if kod in registr and len(registr[kod]) >= len(nazev):
                    nazev = registr[kod]
                prepni(kod, nazev)
                j += 1
                continue
            hm = HOLY_KOD.match(ln)
            if hm and _muze_nadpis(radky, j):
                kod = hm.group(1).upper()
                if kod in registr:
                    prepni(kod)
                    # po holém kódu následují řádky nadpisu: první musí
                    # začínat velkým písmenem, druhý může být pokračování
                    k = j + 1
                    spotrebovano = 0
                    while k < len(radky) and spotrebovano < 2:
                        dalsi = radky[k].strip()
                        if not dalsi:
                            k += 1
                            continue
                        prvni = spotrebovano == 0
                        if (len(dalsi) < 55
                                and (dalsi[0].isupper() or not prvni)
                                and not re.search(r"[.!?;:]$", dalsi)
                                and not HOLY_KOD.match(dalsi)
                                and not NADPIS.match(dalsi)
                                and not dalsi.startswith("•")):
                            spotrebovano += 1
                            k += 1
                            continue
                        break
                    j = k
                    continue
                j += 1
                continue
            if aktualni is not None:
                aktualni["bloky"].append((i, ln))
            j += 1
    return [kapitoly[k] for k in poradi]


def rozdel_na_kapitoly_obecne(text: str) -> list[dict]:
    """Obecný náhradní postup pro dokumenty bez písmenných kódů
    (Standardy HDV, Manuál kvality výpěstků).

    Názvy kapitol se sbírají z obsahu (strany od prvního řádku "obsah";
    strana obsahu je ta, jejíž řádky jsou jen názvy a čísla stran –
    žádný řádek delší než 120 znaků a žádný nekončí větou). V těle se
    kapitola pozná podle: (a) řádku přesně rovného názvu z obsahu,
    (b) číslovaného nadpisu "3.2 Název" (jméno nesmí obsahovat
    normativní sloveso a další řádek nesmí pokračovat malým písmenem,
    jinak je to číslovaná věta, ne nadpis), (c) holého číslovaného
    kódu s názvem na dalším řádku. Když se nic nenajde, vrátí [].
    """
    parts = text.split("\f")
    toc_idx = None
    for i, p in enumerate(parts):
        prvni = [ln.strip().lower() for ln in p.split("\n") if ln.strip()][:3]
        if "obsah" in prvni:
            toc_idx = i
            break
    if toc_idx is None:
        return []
    nazvy: list[tuple[str, str]] = []
    videne: set[str] = set()
    j = toc_idx
    while j < len(parts):
        radky = parts[j].split("\n")
        if any(len(ln) > 120 for ln in radky):
            break
        if any(ln.strip() and re.search(r"[.!?]$", ln.strip()) for ln in radky):
            break  # tělo, ne obsah
        for ln in radky:
            s = ln.strip()
            if not s or s.lower() == "obsah":
                continue
            if re.fullmatch(r"\d+", s):
                continue  # číslo strany v obsahu
            if len(s) > 100:
                continue
            m = CISLOVANY_NADPIS.match(s)
            nazev = m.group(2).strip() if m else s
            if len(nazev) < 3:
                continue
            klic = normalizuj(nazev)
            if klic not in videne:
                videne.add(klic)
                nazvy.append((klic, nazev))
        j += 1
    if not nazvy:
        return []
    mapa = dict(nazvy)
    kapitoly: dict[str, dict] = {}
    poradi: list[str] = []
    aktualni = None

    def prepni(klic: str, kod: str, nazev: str):
        nonlocal aktualni
        if klic not in kapitoly:
            kapitoly[klic] = {"kod": kod, "nazev": nazev, "bloky": []}
            poradi.append(klic)
        aktualni = kapitoly[klic]

    for i in range(j, len(parts)):
        strana = i + 1
        radky = parts[i].split("\n")
        k = 0
        while k < len(radky):
            ln = radky[k]
            s = ln.strip()
            if not s:
                k += 1
                continue
            # (a) řádek přesně rovný názvu z obsahu
            klic = normalizuj(s)
            if klic in mapa and len(s) <= 100:
                prepni(klic, "", mapa[klic])
                k += 1
                continue
            # (b) číslovaný nadpis "3.2 Název"
            m = CISLOVANY_NADPIS.match(ln)
            if m:
                nazev = m.group(2).strip()
                if (nazev and nazev[0].isupper()
                        and not re.search(r"[.!?…:;]$", nazev)
                        and not NORM_RE.search(normalizuj(nazev))):
                    dalsi = ""
                    for t in radky[k + 1:]:
                        if t.strip():
                            dalsi = t.strip()
                            break
                    if not dalsi or not dalsi[0].islower():
                        prepni(m.group(1), m.group(1), nazev)
                        k += 1
                        continue
            # (c) holý číslovaný kód + název na dalším řádku
            hm = HOLY_CISLO.match(ln)
            if hm and k + 1 < len(radky):
                dalsi = radky[k + 1].strip()
                if (dalsi and len(dalsi) < 60 and dalsi[0].isupper()
                        and not re.search(r"[.!?;:]$", dalsi)
                        and not NORM_RE.search(normalizuj(dalsi))):
                    kod = hm.group(1)
                    prepni(kod, kod, dalsi)
                    k += 2
                    continue
            if aktualni is not None:
                aktualni["bloky"].append((strana, ln))
            k += 1
    return [kapitoly[x] for x in poradi]


def spoj_odstavce(bloky: list) -> list:
    """Z řádků kapitoly složí odstavce (prázdný řádek = předěl).

    Odstraní odrážky '•' a řádky podnadpisů (krátký řádek bez koncové
    interpunkce, za ním věta velkým písmenem). Odstavec bez koncové
    interpunkce se spojí s dalším, když začíná malým písmenem (věta
    zalomená přes stránku / obrázek).
    """
    odstavce = []
    buf = []
    radky = [(s, r.strip()) for s, r in bloky]
    for idx, (strana, r) in enumerate(radky):
        r = re.sub(r"\s+", " ", r.replace("•", " ").strip())
        if not r:
            if buf:
                odstavce.append((buf[0][0], " ".join(x[1] for x in buf)))
                buf = []
            continue
        if re.fullmatch(r"\d+", r):
            continue  # osamocené číslo strany
        if (len(r) < 55 and not re.search(r"[.!?…:;]$", r)
                and idx + 1 < len(radky)):
            dalsi = re.sub(r"\s+", " ", radky[idx + 1][1].replace("•", " ").strip())
            pred = buf[-1][1] if buf else ""
            if (dalsi and dalsi[0].isupper()
                    and (not buf or re.search(r"[.!?…:;]$", pred))):
                continue  # podnadpis, ne věta
        buf.append((strana, r))
    if buf:
        odstavce.append((buf[0][0], " ".join(x[1] for x in buf)))
    vysledek = []
    for strana, txt in odstavce:
        if (vysledek and not re.search(r"[.!?…\"”\)\]]\s*$", vysledek[-1][1])
                and txt and txt[0].islower()):
            ps, pt = vysledek[-1]
            vysledek[-1] = (ps, pt + " " + txt)
        else:
            vysledek.append((strana, txt))
    return vysledek


def rozdel_vety(odstavec: str) -> list[str]:
    """Rozdělí odstavec na věty; zkratky (např., tzv., č.) se nerozdělují."""
    t = odstavec
    for z in ZKRATKY:
        t = re.sub(r"\b" + z + r"\.", z + "\x00", t, flags=re.I)
    t = re.sub(r"\s+", " ", t)
    casti = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"„\(\[])", t)
    vety = []
    for c in casti:
        c = c.replace("\x00", ".").strip()
        c = re.sub(r"\s+", " ", c)
        if c:
            vety.append(c)
    return vety


def vytahni_podminky(
    text_standardu: str,
    zdroj_dokument: str = ZDROJ_DOKUMENT,
) -> list[TechnickaPodminka]:
    """Vytáhne ze zdroje všechny normativní věty jako podmínky.

    Každá podmínka je doslovná věta s citací (dokument, kapitola, strana
    PDF). Věty kratší než 25 znaků, delší než 800 znaků, bez koncové
    interpunkce zakončené dvojtečkou / spojkou a duplicity se vynechají.
    Kapitoly se hledají nejdřív písmennými kódy (Městský standard),
    pak obecným postupem (HDV, manuál); když se nenajde nic, bere se
    celý dokument jako jedna kapitola "Celý dokument".
    """
    kapitoly = rozdel_na_kapitoly(text_standardu)
    if not kapitoly:
        kapitoly = rozdel_na_kapitoly_obecne(text_standardu)
    if not kapitoly:
        bloky = [
            (i + 1, ln)
            for i, p in enumerate(text_standardu.split("\f"))
            for ln in p.split("\n")
        ]
        kapitoly = [{"kod": "", "nazev": "Celý dokument", "bloky": bloky}]
    podminky: list[TechnickaPodminka] = []
    videne: set[str] = set()
    for kap in kapitoly:
        nazev_kap = f"{kap['kod']} {kap['nazev']}".strip()
        for strana, odst in spoj_odstavce(kap["bloky"]):
            for v in rozdel_vety(odst):
                v = re.sub(r"[\s•]+$", "", v)
                if len(v) < 25 or len(v) > 800:
                    continue
                if v.endswith(":"):
                    continue  # úvod k seznamu, ne samostatná podmínka
                if USEKNUTE_KONCE.search(v):
                    continue  # zjevně useknutá věta
                if not NORM_RE.search(normalizuj(v)):
                    continue
                klic = re.sub(r"\W+", "", v.lower())
                if klic in videne:
                    continue
                videne.add(klic)
                podminky.append(TechnickaPodminka(
                    nazev=nazev_kap,
                    text=v,
                    zdroj_dokument=zdroj_dokument,
                    zdroj_strana=strana,
                    kapitola=nazev_kap,
                ))
    return podminky


def vytahni_podminky_ze_zdroju(
    zdroje: list[tuple[str, str]],
) -> list[TechnickaPodminka]:
    """Vytáhne podmínky ze všech zdrojů najednou.

    zdroje = [(název dokumentu, text), …]. Stejná věta ve více zdrojích
    se vytáhne jen jednou (první zdroj vítězí).
    """
    vsechny: list[TechnickaPodminka] = []
    videne: set[str] = set()
    for nazev, text in zdroje:
        if not text:
            continue
        for p in vytahni_podminky(text, zdroj_dokument=nazev):
            klic = re.sub(r"\W+", "", p.text.lower())
            if klic in videne:
                continue
            videne.add(klic)
            vsechny.append(p)
    return vsechny


def _idf(podminky: list[TechnickaPodminka]):
    """IDF kmenů přes všechny podmínky (text + název kapitoly)."""
    n = len(podminky)
    df: Counter = Counter()
    for p in podminky:
        for t in set(tokenizuj(p.text) + tokenizuj(p.kapitola)):
            df[t] += 1

    def idf(t: str) -> float:
        return 1.0 + math.log(n / max(1, df.get(t, 1)))

    return idf


def _shoda_slova(podminka: TechnickaPodminka, dotaz_kmeny: set[str]) -> list[str]:
    """Původní slova z textu podmínky, jejichž kmen je v dotazu
    (v pořadí výskytu, nejvýš 6)."""
    out = []
    for t in re.findall(r"[a-z0-9ěščřžýáíéďťňů]+",
                        (podminka.text + " " + podminka.kapitola).lower()):
        if kmen(normalizuj(t)) in dotaz_kmeny and t not in out:
            out.append(t)
        if len(out) >= 6:
            break
    return out


def prirad_podminky(
    podminky: list[TechnickaPodminka],
    pozadavek: str,
    text_projektu: str = "",
    prah: float = PRAH,
    limit: int = LIMIT,
) -> tuple[list[TechnickaPodminka], list[TechnickaPodminka]]:
    """Přiřadí podmínky k požadavku.

    Skóre = součet přes sdílené kmeny: váha dotazu (požadavek 10, text
    projektu 0,1) × váha v podmínce (text 1, název kapitoly 2) × IDF.
    Vrátí (top N nad prahem, všechny nad prahem), seřazené podle skóre.
    """
    idf = _idf(podminky)
    dotaz: dict[str, float] = {}
    for t in tokenizuj(pozadavek):
        dotaz[t] = VAHA_POZADAVEK
    for t in set(tokenizuj(text_projektu)):
        dotaz.setdefault(t, VAHA_PROJEKT)
    dotaz_kmeny = set(dotaz)
    vysledky = []
    for p in podminky:
        tokeny: dict[str, int] = {}
        for t in tokenizuj(p.text):
            tokeny[t] = VAHA_TEXT
        for t in tokenizuj(p.kapitola):
            tokeny[t] = VAHA_KAPITOLA
        skore = 0.0
        for t, wq in dotaz.items():
            if t in tokeny:
                skore += wq * tokeny[t] * idf(t)
        if skore >= prah:
            p.skore = round(skore, 1)
            p.shoda_slova = _shoda_slova(p, dotaz_kmeny)
            vysledky.append(p)
    vysledky.sort(key=lambda x: (-x.skore, x.kapitola, x.zdroj_strana or 0))
    return vysledky[:limit], vysledky


def _slova_plna(text: str) -> list[str]:
    """Normalizovaná slova bez krácení na kmen (pro kolize: alternativy
    delší než 4 znaky se porovnávají jako prefixy celých slov)."""
    return [t for t in re.findall(r"[a-z0-9]+", normalizuj(text))
            if len(t) >= 3 and t not in STOP_SLOVA
            and t not in STOP_GENERICKE and not t.isdigit()]


def _strana_splnena(slova_podminky: set[str], alternativy: list[set[str]]) -> bool:
    """Strana je splněná, když každému kmenu některé alternativy
    odpovídá slovo podmínky začínající tímto kmenem (prefix).
    U 4znakových kmenů je to totéž co rovnost kmenů; delší kmen
    (např. „podsk") odliší „podsklepení" od „podstatně"."""
    return any(
        all(any(s.startswith(kmen) for s in slova_podminky) for kmen in alt)
        for alt in alternativy
    )


def zkontroluj_kolize(
    prirazene: list[TechnickaPodminka],
) -> list[Kolize]:
    """Zkontroluje přiřazené podmínky proti startovnímu seznamu kolizí.

    Kolize vznikne, když některá přiřazená podmínka obsahuje klíčová
    slova z jedné strany páru a (jiná nebo stejná) podmínka ze strany
    druhé. Uvede se nejvýše skórovaná podmínka z každé strany.
    """
    vysledky = []
    for par in KOLIZE:
        cond_a = [p for p in prirazene
                  if _strana_splnena(
                      set(_slova_plna(p.text) + _slova_plna(p.kapitola)), par["a"])]
        cond_b = [p for p in prirazene
                  if _strana_splnena(
                      set(_slova_plna(p.text) + _slova_plna(p.kapitola)), par["b"])]
        # Obě strany musí splňovat dvě RŮZNÉ podmínky – jedna podmínka
        # sama o sobě kolizi netvoří.
        dvojice = None
        for a in cond_a:
            for b in cond_b:
                if a is not b:
                    dvojice = (a, b)
                    break
            if dvojice:
                break
        if dvojice:
            a, b = dvojice
            vysledky.append(Kolize(
                nazev=par["nazev"],
                podminka_a=a.text,
                podminka_b=b.text,
                popis=(f"{par['nazev']}: {par['vysvetleni']} "
                       f"(strana A: {a.kapitola}, str. "
                       f"{a.zdroj_strana}; strana B: "
                       f"{b.kapitola}, str. {b.zdroj_strana}; "
                       f"dotčených podmínek: {len(cond_a)} × {len(cond_b)})"),
                zavaznost=par["zavaznost"],
            ))
    return vysledky


def hlavni_temata(prirazene: list[TechnickaPodminka], pocet: int = 3) -> list[str]:
    """Nejčastější kapitoly mezi přiřazenými podmínkami (pro shrnutí)."""
    c = Counter(p.kapitola for p in prirazene)
    return [kap for kap, _ in c.most_common(pocet)]
