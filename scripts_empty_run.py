"""Prázdný běh bez serveru – ověření Fáze 1 z příkazové řádky.

Načte ukázkový projekt, vytvoří požadavek, vygeneruje DOCX + PDF
do data/outputs/ a vypíše cesty. Podmínky jsou záměrně prázdné.
"""
from pathlib import Path

from src.logic.models import Pozadavek, Project
from src.logic.validation import validate_pozadavek
from src.services import storage
from src.services.export_docx import export_docx
from src.services.export_pdf import export_pdf
from src.services.knowledge_base import load_knowledge_base
from src.services.text_extract import extract_text

ROOT = Path(__file__).resolve().parent

if __name__ == "__main__":
    storage.ensure_dirs()
    sample = ROOT / "data" / "sample" / "ukazkovy-projekt.txt"
    project = Project(nazev=sample.name)
    saved = storage.save_upload(sample.read_bytes(), sample.name, project.id)
    project.soubor = str(saved)
    project.text = extract_text(saved)
    storage.append_project_to_index(project.to_dict())

    pozadavek = Pozadavek(
        project_id=project.id,
        text=validate_pozadavek("výsadba uličního stromořadí, 12 stromů"),
    )
    print(f"Znalostní báze CMZI: {len(load_knowledge_base())} dokumentů")
    print(f"Text projektu (prvních 80 znaků): {project.text[:80]!r}")

    docx_path = storage.OUTPUTS_DIR / "empty-run_prehled.docx"
    pdf_path = storage.OUTPUTS_DIR / "empty-run_prehled.pdf"
    export_docx(project, pozadavek, target=docx_path)
    export_pdf(project, pozadavek, target=pdf_path)
    print(f"DOCX: {docx_path} ({docx_path.stat().st_size} B)")
    print(f"PDF: {pdf_path} ({pdf_path.stat().st_size} B)")
    print("Prázdný běh OK.")
