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
- **Kde poběží:** Jen lokálně v počítači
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
- **Fáze 2 – Jádro a logika:** Zpracování – výtah podmínek s citacemi, kolize – včetně základních testů.
- **Fáze 3 – Napojení vstupů a výstupů:** Načítání skutečných souborů (PDF/DOCX), stažení CMZI, obrázky, zápis výsledků.
- **Fáze 4 – Ladění a doplňky:** Chybové vstupy, srozumitelné hlášky, doladění výstupu.

## Schválené předpoklady (27. 11. 2026)
1. Vstup je PDF/DOCX projektu, požadavek se zadává textem.
2. Výstup je DOCX i PDF, stejný obsah.
3. Kolize proti CMZI + startovnímu editovatelnému seznamu (ČSN 83 9011, ČSN 73 6005, vyhláška 501/2006, PSP, ČSN pro hospodaření s dešťovou vodou).
4. Ovládání je lokální web v prohlížeči, backend Python.
5. Z CMZI se stáhnou všechny metodické dokumenty, obrázky se stahují lokálně s licencí.
