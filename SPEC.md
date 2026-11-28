# Specifikace projektu: MZI

## 1. Cíl a rozsah (MVP)
- **Typ projektu:** Lokální nástroj / skript
- **Co aplikace řeší:** Shrnout dokument a vytvořit přehled technických podmínek pro žadatele konkrétního požadavku vyplývajícího z nahraného projektu. Zaměřit se na modrozelenou infrastrukturu (MZI). Neztratit kontext s jinými standardy a upozornit na kolize.
- **Pro koho je určená:** Pro mě
- **Hlavní výstup / hodnota:** Dokumenty s obrázky
- **Platforma:** Desktopový nástroj (hlavně počítač) + PWA verze pro telefon (schváleno 27. 11. 2026 – „Preved na pwa")

### Co je V ROZSAHU (MVP)
- Tisknout pdf, docx
- Hledání obrázků na internetu
- Stahovat soubory z webu https://www.cmzi.cz/metodick%C3%A9-dokumenty
- Nahrávat dokumenty do paměti (lokálně do data/uploads + index)

### Co je MIMO ROZSAH (zatím NEIMPLEMENTOVAT)
- Cloud, Firebase, přihlášení, více uživatelů
- Volné AI shrnutí z cloudu bez citace zdroje

## 2. Obrazovky a hlavní uživatelské toky (schváleno 27. 11. 2026)
1. Nahrát projekt (PDF / DOCX / TXT)
2. Zadat konkrétní požadavek textem
3. Zkontrolovat znalostní bázi CMZI (zatím jen seznam)
4. Vygenerovat přehled
5. Náhled a stažení DOCX + PDF

**Vzhled a UX:** Jednoduchá lokální stránka v prohlížeči na localhost, jeden HTML soubor, bez build kroku.

## 3. Datový model
- `Project`: id, nazev, soubor, nahranAt, text (vytěžený, ve Fázi 1 jen stub)
- `Pozadavek`: id, projectId, text, vytvorenAt
- `TechnickaPodminka`: id, nazev, text, zdrojDokument, zdrojStrana, platiProProjekt, priorita
- `Kolize`: id, podminkaA, podminkaB, popis, zavaznost
- `Obrazek`: id, url, licence, lokalniCesta, popisek
- `Zdroj` (vlastní odkaz, doplněno 27. 11. 2026): url (povinné, jen http/https), nazev (nepovinné); duplikát se nepřidá, jde odebrat, ukládá se lokálně; propíše se do kapitoly Zdroje v DOCX i PDF
- `Vystup`: id, projectId, docxCesta, pdfCesta, vytvorenAt

## 4. Klíčová pravidla a okrajové případy
- Každá podmínka musí mít zdroj (dokument + strana). Bez zdroje se negeneruje.
- Prázdný stav: žádný projekt / žádné podmínky → výstup s nadpisy a prázdnou tabulkou + srozumitelná hláška.
- Offline / chyba sítě: výstup vznikne bez obrázků, s upozorněním. Jádro neběží na internetu.
- Validace: požadavek nesmí být prázdný, max. 2000 znaků; soubor jen PDF/DOCX/TXT.

## 5. Architektura, Tech Stack a struktura složek
- **Stack:** Python 3.12 + jeden HTML frontend, lokální server na stdlib `http.server` (bez Flasku). Export DOCX přes `python-docx`, PDF přes `reportlab` (s fallbackem bez něj). **PWA verze** (`pwa/`): jeden HTML soubor + `manifest.webmanifest` + `sw.js`, generování DOCX i PDF čistým JavaScriptem bez externích knihoven (ověřeno v prohlížeči), instalace Přidat na plochu, offline přes service worker.
- **Ukládání dat:** Soubory na disku (JSON index + složka projektu)
- **Kde poběží:** Python verze jen lokálně v počítači; PWA verze na GitHub Pages (viz Nasazení níže).
- **Zdroje dat:** CMZI metodické dokumenty (ověřeno 27. 11. 2026, 4 dokumenty na stránce); obrázky jen z volných licencí (Openverse, Wikimedia Commons)
- **Struktura:**
  - /src/ui/ – jen komponenty a vykreslování
  - /src/logic/ – čisté funkce: modely, validace
  - /src/services/ – úložiště, extrakce, znalostní báze, exporty
  - /tests/ – unit testy pro /src/logic/

## 6. Autentizace a oprávnění
- **Přihlášení:** Žádné – lokální aplikace, data jen v zařízení

## 7. Naše stálá pravidla
### 7A. Platí pro každý projekt
- Nasazení a publikování: jen lokálně, nic naostro, dokud uživatel neřekne „Zveřejni".
- „Hotovo" znamená: funguje to a je to ověřené – u Fáze 1 ručním prázdným během od nahrání po export.
- Verzování: každá zveřejněná verze prototypu dostane nové číslo verze.

### 7B. Jen pro projekty na Firebase (Blaze)
- Nepoužije se – tenhle projekt na Firebase neběží.

## 8. Fáze vývoje
- **Fáze 1 – Kostra projektu:** Struktura složek, vstupní a výstupní rozhraní, prázdný běh od začátku do konce. (právě hotovo)
- **Fáze 2 – Jádro a logika:** Zpracování – výtah podmínek s citacemi, kolize – včetně základních testů. (hotovo 28. 11. 2026, viz sekce Fáze 2 níže)
- **Fáze 3 – Napojení vstupů a výstupů:** Načítání skutečných souborů (PDF/DOCX), stažení CMZI, obrázky, zápis výsledků.
- **Fáze 4 – Ladění a doplňky:** Chybové vstupy, srozumitelné hlášky, doladění výstupu.

## Schválené předpoklady (27. 11. 2026)
1. Vstup je PDF/DOCX projektu, požadavek se zadává textem.
2. Výstup je DOCX i PDF, stejný obsah.
3. Kolize proti CMZI + startovnímu editovatelnému seznamu (ČSN 83 9011, ČSN 73 6005, vyhláška 501/2006, PSP, ČSN pro hospodaření s dešťovou vodou).
4. Ovládání je lokální web v prohlížeči, backend Python.
5. Z CMZI se stáhnou všechny metodické dokumenty, obrázky se stahují lokálně s licencí.

## Nasazení (GitHub Pages, 28. 11. 2026)
- **Repozitář:** https://github.com/hluda87/MZI (veřejný) – větev `main` = celý projekt (Python + PWA), větev `gh-pages` = PWA soubory v kořenu.
- **Živě:** https://hluda87.github.io/MZI/ – ověřeno 28. 11. 2026 (HTTP 200 pro stránku, manifest, sw.js i ikonu; manifest s relativním id, service worker v4, ikona jen SVG).
- **Commity:** GitHub `main` 04d6179 (30 textových souborů), `gh-pages` 06103e1; lokální commity 509e522, 0734053, 48edc19.
- **Jak se nasazovalo:** konektor GitHub repozitář založit neumí (403 – App token nemá oprávnění na vytvoření repozitáře); repozitář proto založen přes prohlížeč s přihlášením přes Google (účet h.luda87@gmail.com – přihlášení heslem GitHub u tohoto účtu odmítá, ověřeno živě). Push přes `github push-files` (jen UTF-8 text, PNG ikony přes konektor nahrát nejdou). `push_files` vytvoří neexistující větev z `main` – `gh-pages` proto obsahuje i soubory z `main`, PWA soubory leží v kořenu a Pages je servírují správně. Poskytovatel při pushi přidal Initial commit s README.md, snapshot ho nahradil vlastním README.md.
- **Omezení na Pages:** PWA poběží skoro celá (nahrání TXT/DOCX, požadavek, zdroje, DOCX/PDF, instalace, offline po prvním načtení); text z PDF potřebuje pdf.js z internetu, iPhone může promazávat cache. Python verze na Pages neběží vůbec.

## Fáze 2 (28. 11. 2026) – hotovo, jen lokálně (nenasazeno)
**Co bylo postaveno:** Aplikace SAMA vytahuje technické podmínky ze zdroje a přiřazuje je k požadavku, bez ručně psaných podmínek a bez cloud AI. Vše lokálně v prohlížeči (PWA) i v Pythonu, stejná logika na obou stranách.

**Zdroj:** Městský standard (IPR 2022). PDF staženo z IPR (`data/cmzi/mestsky-standard-stromoradi-ipr-2022.pdf`, 42 stran; na cmzi.cz samotném PDF ke stažení nejsou, jen obrázky obálek). Text s oddělovači stránek (form feed): `data/cmzi/mestsky-standard.txt` (125 kB), kopie pro PWA `pwa/standard.txt` (v cache service workeru, verze cache zvednuta z `mzi-pwa-v4` na `mzi-pwa-v5`).

**Jak to funguje:**
- **Rozdělení na kapitoly** podle nadpisů (A.1, B.2.1, C.1.2, i 4úrovňové). Nadpisy jsou v těle dvojího druhu: `KÓD Název` v řádku, nebo holý kód (záhlaví stránky / nadpis sekce), po kterém následují řádky názvu. Názvy kapitol se berou z obsahu (strana s prvním řádkem `obsah`); tělo před prvním nadpisem (titul, tiráž, obsah, úvod, rejstřík) se přeskočí. Strana PDF = pořadí části po rozdělení podle form feed.
- **Výtah normativních vět:** věta = podmínka, doslovně. Silné vzory (bez diakritiky, testováno na normalizované větě, aby se Python a JS chovaly stejně): musí, nesmí, je nutné, je třeba, má být, musí být, minimálně, nejméně, nejvýše, doporučuje se, je zakázáno, je nutno, je povinné/povinnost, měl/měla/mělo/měli/měly by, požaduje se, je požadováno, je nezbytné, je potřebné. Volné `požadav*` se záměrně nepoužívá – v textu se vyskytuje i v popisných větách. Věty kratší než 25 znaků, delší než 800, bez koncové interpunkce zakončené dvojtečkou / spojkou a duplicity se vynechají. Věty zalomené přes stránku se spojují, odrážky a řádky podnadpisů se odstraňují.
- **Každá podmínka:** {text, zdroj: "Městský standard (IPR 2022)", kapitola, strana PDF}.
- **Přiřazení k požadavku:** normalizace (malá písmena, bez diakritiky), kmeny slov (první 4 znaky – sjednotí výsadba/výsadbu/výsadbový, stromu/stromy/stromořadí), česká stop-slova, IDF přes všechny podmínky. Skóre = součet přes sdílené kmeny: váha dotazu (požadavek 10, text projektu 0,1) × váha v podmínce (text 1, název kapitoly 2) × IDF. Práh 10, nejvýš 20 podmínek seřazených podle skóre. U každé je vidět, která slova sedla (Shoda: …).
- **Kolize:** startovní seznam 4 párů v aplikaci (ochranné pásmo inženýrských sítí × výsadba; kořenový prostor × inženýrské sítě / zpevněné plochy; vsakování srážkové vody × základy / podsklepení; ochrana stromů při stavebních pracích × stavební činnost v zóně kořenového prostoru). Kolize vznikne, když dvě RŮZNÉ přiřazené podmínky (nad prahem) obsahují klíčová slova z obou stran páru; vypíše se s vysvětlením a s oběma podmínkami i s jejich zdroji.
- **Výstup:** tabulka podmínek naplněná (Požadavek – Podmínka – Zdroj – Platí pro projekt), shrnutí (počet podmínek, hlavní témata, počet kolizí), kapitola Kolize. DOCX i PDF stejný obsah. PDF je dál bez diakritiky (font až Fáze 4), DOCX diakritiku má.

**Soubory:** `src/logic/podminky.py` (nové – celá logika Fáze 2), `src/logic/models.py` (TechnickaPodminka + kapitola/skore/shodaSlova, Kolize + nazev), `src/services/knowledge_base.py` (load_standard_text), `src/services/export_docx.py` a `export_pdf.py` (naplněný výstup, PDF vícestránkové se zalomením řádků), `src/ui/app.py` (pipeline v /api/generate), `tests/test_logic.py` (TestPodminky, TestKolize), `pwa/index.html` (zrcadlo logiky v JS, načítání standard.txt, naplněné DOCX/PDF), `pwa/sw.js` (v5, standard.txt v cache), `data/cmzi/index.json` (standard: staženo).

**Ověření (28. 11. 2026):**
- Ze standardu se vytáhlo **143 podmínek**.
- Test (litoměřická práce + požadavek „Výsadba stromů na Lodním náměstí v Litoměřicích"): přiřazeno **20 podmínek** (124 nad prahem), všechny z kapitol C.1.1, C.1.2 a B.2.2.2.2 (výsadba, materiál, substráty); **4 kolize** (všechny 4 ze startovního seznamu). Python unit testy 13/13 OK. PWA ověřena v Playwright/Firefox proti lokálnímu serveru: DOCX 21 řádků tabulky se zdroji a shodou, PDF validní, 5 stran, žádné chyby stránky. Výstupy: `data/outputs/litomerice-faze2-prehled.docx/pdf`.
- JS a Python dávají shodné výsledky (ověřeno v Node.js: 143 podmínek, top 20, 124 nad prahem, 4 kolize, stejná top podmínka).

**Zatím omezené / otevřené:**
- Podmínky jen z Městského standardu; ostatní 3 dokumenty CMZI zatím nejsou stažené (Fáze 3).
- Asi 13 ze 143 vět je useknutých (zalomení přes tabulku/obrázek, vzorce typu Výpočet SVKT/KKZ) – jsou doslovné, ale neúplné.
- Kolize se hlídají jen nad přiřazenými podmínkami (nad prahem), ne nad celým standardem; seznam kolizí je startovní, ručně daný.
- PDF bez diakritiky; v DOCX je tabulka se 4 sloupci (shoda je druhý odstavec v buňce Podmínka).
- Python verze neumí vytáhnout text z PDF (PyMuPDF není nainstalovaný) – přiřazení tam běží jen z požadavku, když je projekt PDF. PWA text z PDF vytáhne přes pdf.js (potřebuje internet).
