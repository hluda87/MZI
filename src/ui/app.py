"""Lokální UI server – jen stdlib http.server, bez Flasku.

Endpointy:
  GET  /                      – index.html
  GET  /api/knowledge-base    – seznam CMZI dokumentů
  GET  /api/historie          – seznam vygenerovaných přehledů
  POST /api/upload            – multipart upload projektu
  POST /api/generate          – JSON {project_id, pozadavek} → DOCX + PDF
  GET  /outputs/<soubor>      – stažení výstupu
"""
from __future__ import annotations

import cgi
import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from src.logic.chybejici_dokumentace import najdi_chybejici
from src.logic.models import Pozadavek, Project, Vystup
from src.logic.podminky import (
    prirad_podminky,
    vytahni_podminky_ze_zdroju,
    zkontroluj_kolize,
)
from src.logic.validation import validate_pozadavek, validate_project_file
from src.services import storage
from src.services.export_docx import export_docx
from src.services.export_pdf import export_pdf
from src.services.knowledge_base import (
    load_knowledge_base,
    nacti_obrazky,
    nacti_vsechny_zdroje,
)
from src.services.text_extract import extract_text, spoj_texty

UI_DIR = Path(__file__).resolve().parent
_PROJECTS: dict[str, Project] = {}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # tichý log, ať neruší
        pass

    def _send_json(self, data: dict, status: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, content_type: str):
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header(
            "Content-Disposition", f'attachment; filename="{path.name}"'
        )
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            html = (UI_DIR / "index.html").read_text(encoding="utf-8")
            body = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if parsed.path == "/api/knowledge-base":
            self._send_json(load_knowledge_base())
            return
        if parsed.path == "/api/historie":
            self._send_json(storage.nacti_historii())
            return
        if parsed.path.startswith("/outputs/"):
            name = unquote(parsed.path[len("/outputs/"):])
            target = storage.OUTPUTS_DIR / Path(name).name
            if target.exists():
                ct = (
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                    if target.suffix == ".docx"
                    else "application/pdf"
                )
                self._send_file(target, ct)
                return
            self._send_json({"chyba": "Soubor nenalezen."}, status=404)
            return
        self._send_json({"chyba": "Neznámá cesta."}, status=404)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/upload":
            self._handle_upload()
            return
        if parsed.path == "/api/generate":
            self._handle_generate()
            return
        self._send_json({"chyba": "Neznámá cesta."}, status=404)

    def _handle_upload(self):
        form = cgi.FieldStorage(
            fp=self.rfile,
            headers=self.headers,
            environ={
                "REQUEST_METHOD": "POST",
                "CONTENT_TYPE": self.headers.get("Content-Type", ""),
            },
        )
        # Pozor: form.getlist() vrací jen hodnoty (.value), u souborů
        # tedy bytes bez filename – proto form["soubor"], který při
        # více souborech vrací list FieldStorage objektů.
        field = form["soubor"] if "soubor" in form else None
        if field is None:
            pole = []
        elif isinstance(field, list):
            pole = field
        else:
            pole = [field]
        pole = [f for f in pole if getattr(f, "filename", None)]
        if not pole:
            self._send_json({"chyba": "Žádný soubor."}, status=400)
            return
        nazvy = []
        for field in pole:
            nazev = Path(field.filename).name
            try:
                validate_project_file(nazev)
            except ValueError as e:
                self._send_json({"chyba": str(e)}, status=400)
                return
            nazvy.append(nazev)
        project = Project(nazev=nazvy[0])
        if len(nazvy) > 1:
            project.nazev += " (+" + str(len(nazvy) - 1) + (
                " soubor)" if len(nazvy) == 2 else " soubory)")
        casti = []
        prvni_soubor = None
        for field, nazev in zip(pole, nazvy):
            data = field.file.read()
            saved = storage.save_upload(data, nazev, project.id)
            if prvni_soubor is None:
                prvni_soubor = saved
            casti.append((nazev, extract_text(saved)))
        project.soubor = str(prvni_soubor)
        project.text = spoj_texty(casti)
        _PROJECTS[project.id] = project
        storage.append_project_to_index(project.to_dict())
        self._send_json({
            "id": project.id,
            "nazev": project.nazev,
            "pocet_souboru": len(nazvy),
            "soubory": nazvy,
        })

    def _handle_generate(self):
        length = int(self.headers.get("Content-Length") or 0)
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._send_json({"chyba": "Neplatný JSON."}, status=400)
            return
        project = _PROJECTS.get(payload.get("project_id", ""))
        if project is None:
            self._send_json(
                {"chyba": "Projekt nenalezen. Nejdřív ho nahraj."}, status=400
            )
            return
        try:
            pozadavek_text = validate_pozadavek(payload.get("pozadavek", ""))
        except ValueError as e:
            self._send_json({"chyba": str(e)}, status=400)
            return
        pozadavek = Pozadavek(project_id=project.id, text=pozadavek_text)
        # Fáze 3: aplikace sama vytáhne podmínky ze všech zdrojů,
        # přiřadí je k požadavku (požadavek + text projektu), zkontroluje
        # kolize, připojí obrázky a zapíše záznam do historie.
        zdroje = nacti_vsechny_zdroje()
        vsechny_podminky = vytahni_podminky_ze_zdroju(zdroje)
        pocty_zdroju = [
            (nazev, len([p for p in vsechny_podminky
                         if p.zdroj_dokument == nazev]))
            for nazev, _ in zdroje
        ]
        prirazene_top, prirazene_vse = prirad_podminky(
            vsechny_podminky, pozadavek_text, project.text
        )
        kolize = zkontroluj_kolize(prirazene_vse)
        chybejici = najdi_chybejici(project.text, vsechny_podminky)
        obrazky = nacti_obrazky()
        vystup = Vystup(project_id=project.id)
        docx_path = storage.OUTPUTS_DIR / f"{vystup.id}_prehled.docx"
        pdf_path = storage.OUTPUTS_DIR / f"{vystup.id}_prehled.pdf"
        export_docx(
            project, pozadavek, podminky=prirazene_top, kolize=kolize,
            chybejici=chybejici,
            target=docx_path, celkem_podminek=len(vsechny_podminky),
            obrazky=obrazky, pocty_zdroju=pocty_zdroju,
        )
        export_pdf(
            project, pozadavek, podminky=prirazene_top, kolize=kolize,
            chybejici=chybejici,
            target=pdf_path, celkem_podminek=len(vsechny_podminky),
            obrazky=obrazky, pocty_zdroju=pocty_zdroju,
        )
        vystup.docx_cesta = str(docx_path)
        vystup.pdf_cesta = str(pdf_path)
        prirazene_podle_zdroje = {
            nazev: len([p for p in prirazene_top
                        if p.zdroj_dokument == nazev])
            for nazev, _ in zdroje
        }
        storage.pridej_do_historie({
            "projekt": project.nazev,
            "pozadavek": pozadavek_text,
            "datum": datetime.now(timezone.utc).isoformat(),
            "podminky": len(prirazene_top),
            "kolize": len(kolize),
            "chybejici": len(chybejici),
            "docx": docx_path.name,
            "pdf": pdf_path.name,
        })
        self._send_json(
            {
                "id": vystup.id,
                "docx_url": f"/outputs/{docx_path.name}",
                "pdf_url": f"/outputs/{pdf_path.name}",
                "podminky_celkem": len(vsechny_podminky),
                "podminky_prirazeno": len(prirazene_top),
                "podminky_podle_zdroje": prirazene_podle_zdroje,
                "kolize": len(kolize),
                "chybejici": {
                    "pocet": len(chybejici),
                    "polozky": [p.to_dict() for p in chybejici],
                },
            }
        )


def run(port: int = 8000) -> None:
    storage.ensure_dirs()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"MZI běží na http://127.0.0.1:{port}  (Ctrl+C pro ukončení)")
    server.serve_forever()
