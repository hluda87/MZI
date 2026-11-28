# MZI – přehled technických podmínek

Lokální nástroj (jen v počítači, bez cloudu a bez přihlášení).
Shrne nahraný projekt a vytvoří přehled technických podmínek pro žadatele
konkrétního požadavku se zaměřením na modrozelenou infrastrukturu (MZI),
včetně upozornění na kolize s jinými standardy.

## Stav: Fáze 1 – Kostra

Fáze 1 je jen kostra: struktura složek, vstupní a výstupní rozhraní,
prázdný běh od začátku do konce. Žádné stahování z CMZI, žádné hledání
obrázků ani logika podmínek – to je Fáze 2 a 3.

## Spuštění – desktop (Python)

```bash
cd ~/workspace/mzi
python3 -m pip install -r requirements.txt   # python-docx, reportlab (volitelné – PDF má i záložní zápis bez reportlab)
python3 main.py
# otevřít http://127.0.0.1:8000
```

## Spuštění – telefon (PWA)

```bash
cd ~/workspace/mzi/pwa
python3 -m http.server 8002
# na počítači: http://127.0.0.1:8002/
# na telefonu ve stejné Wi-Fi: http://<IP-počítače>:8002/
```

Na telefonu pak: Sdílet → Přidat na plochu (iPhone) nebo Instalovat aplikaci (Android).
Detail: `pwa/README.md`. PWA je ověřená v prohlížeči (service worker aktivní,
nahrání TXT i DOCX, generování DOCX s diakritikou i PDF, žádné chyby).

Prázdný běh v UI:
1. Nahraj soubor projektu (PDF, DOCX nebo TXT).
2. Napiš konkrétní požadavek.
3. Klikni na „Vygenerovat přehled".
4. Stáhnou se DOCX i PDF s nadpisy a prázdnou tabulkou podmínek.

Nebo z příkazové řádky (bez serveru):

```bash
python3 -m tests.test_logic
python3 scripts_empty_run.py  # viz níže – vytvoří výstup z ukázkového projektu
```

## Struktura

```
main.py                 – vstupní bod, spustí lokální server
src/ui/                 – jen komponenty a vykreslování (HTML + server)
src/logic/              – čisté funkce: modely, validace (snadno se testují)
src/services/           – úložiště, extrakce textu, znalostní báze, exporty
tests/                  – unit testy pro src/logic/
data/uploads/           – nahrané projekty (lokálně)
data/cmzi/              – znalostní báze CMZI (zatím jen index, soubory až ve Fázi 3)
data/outputs/           – vygenerované DOCX a PDF
data/sample/            – ukázkový vstup pro prázdný běh
```

## Pravidla

- Vše jen lokálně. Nic se nenasazuje, dokud uživatel neřekne „Zveřejni".
- Každá technická podmínka musí mít ve Fázi 2+ zdroj (dokument CMZI + strana).
  Nic se nevymýšlí.
- Výstup je DOCX (primární) a PDF (stejný obsah).
