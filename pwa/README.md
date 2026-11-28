# MZI – PWA verze (telefon)

PWA verze nástroje MZI. Stejný tok jako Python verze (Fáze 1 – kostra):
nahraj projekt → zadej požadavek → vygeneruj DOCX + PDF.
Vše běží v prohlížeči v telefonu, data zůstávají v telefonu.

## Soubory

- `index.html` – celá aplikace (UI + logika)
- `manifest.webmanifest` – jméno, ikony, barvy, standalone
- `sw.js` – service worker, cache app shellu i knihoven z CDN
- `icons/` – icon-192.png, icon-512.png, apple-touch-icon.png, icon.svg

## Spuštění lokálně (test)

```bash
cd ~/workspace/mzi/pwa
python3 -m http.server 8002
# na počítači: http://127.0.0.1:8002/
# na telefonu ve stejné Wi-Fi: http://<IP-počítače>:8002/
```

Service worker a instalace fungují na localhostu a na HTTPS.
Na čistém HTTP na cizí IP se service worker nezaregistruje
(prohlížeč to vyžaduje z bezpečnosti) – na telefonu pak funguje
stránka, ale ne instalace ani offline cache.

## Přidání na plochu telefonu

- iPhone (Safari): Sdílet → Přidat na plochu.
- Android (Chrome): menu → Instalovat aplikaci / Přidat na plochu.

## Poznámky k Fázi 1

- TXT se čte celé, DOCX se čte nativně (ZIP + DecompressionStream,
  bez knihovny). PDF potřebuje volitelně pdf.js z internetu, bez něj
  se jen uloží a text se nevytáhne.
- Generování DOCX i PDF je čistý JavaScript bez externích knihoven,
  takže funguje i plně offline (ověřeno 27. 11. 2026 v prohlížeči:
  DOCX 4 393 B s diakritikou a tabulkou, PDF 1 160 B, žádné chyby).
- DOCX má českou diakritiku. PDF je ve Fázi 1 bez diakritiky
  (Helvetica bez vloženého fontu) – vložení fontu je Fáze 4.
  Záloha je tlačítko „Tisk do PDF".
- Podmínky a kolize jsou zatím prázdné – to je Fáze 2.
- Vlastní zdroje (27. 11. 2026): do přehledu jde vložit libovolný odkaz
  jako zdroj – pole URL + nepovinný název, validace (jen http/https),
  ochrana proti duplikátu, odebrání, uložení v telefonu (localStorage).
  Odkazy se propíšou do kapitoly Zdroje v DOCX i PDF.
- Python verze v `~/workspace/mzi/` zůstává jako desktopová verze.
