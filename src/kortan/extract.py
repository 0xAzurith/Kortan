"""Text aus Dokumenten holen.

Jede Funktion gibt ein ``Extraction``-Objekt zurück und wirft nie eine
Ausnahme nach außen: Verschlüsselte oder beschädigte Dateien bekommen einen
Status, damit der Scan einfach weiterläuft.
"""
from __future__ import annotations

import logging
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from kortan import ocr

log = logging.getLogger(__name__)

# Dateistatus, wie er in der Datenbank steht
OK = "ok"
OK_OCR = "ok_ocr"
PROTECTED = "protected"
UNREADABLE = "unreadable"
EMPTY = "empty"
NO_OCR = "no_ocr"
TOO_LARGE = "too_large"

STATUS_LABELS = {
    OK: "Durchsuchbar",
    OK_OCR: "Durchsuchbar (Texterkennung)",
    PROTECTED: "Geschützt / Nicht durchsuchbar",
    UNREADABLE: "Nicht lesbar / Nicht durchsuchbar",
    EMPTY: "Kein Text gefunden",
    NO_OCR: "Bild-Dokument ohne Texterkennung",
    TOO_LARGE: "Zu groß / Übersprungen",
}
SEARCHABLE = {OK, OK_OCR}

MAX_CHARS = 3_000_000  # Obergrenze pro Datei, schützt den Arbeitsspeicher
OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"  # verschlüsselte Office-Dateien


@dataclass
class Section:
    location: str  # z. B. "Seite 3" oder "Tabelle Kunden"; leer bei Fließtext
    text: str


@dataclass
class Extraction:
    status: str
    sections: list[Section] = field(default_factory=list)
    message: str = ""

    @property
    def text_length(self) -> int:
        return sum(len(s.text) for s in self.sections)


def _finish(sections: list[Section], ocr_used: bool = False, ocr_missing: bool = False) -> Extraction:
    sections = [s for s in sections if s.text and s.text.strip()]
    if sections:
        return Extraction(OK_OCR if ocr_used else OK, sections)
    if ocr_missing:
        return Extraction(NO_OCR, message="Das Dokument enthält nur Bilder und die Texterkennung ist aus oder nicht verfügbar.")
    return Extraction(EMPTY, message="Die Datei enthält keinen auslesbaren Text.")


def _is_ole(path: Path) -> bool:
    try:
        with path.open("rb") as f:
            return f.read(8) == OLE_MAGIC
    except OSError:
        return False


# ---------------------------------------------------------------- PDF

def extract_pdf(path: Path, ocr_enabled: bool = True, ocr_max_pages: int = 200,
                should_stop: Callable[[], bool] = lambda: False,
                ocr_languages: list[str] | None = None) -> Extraction:
    import pypdfium2 as pdfium

    try:
        pdf = pdfium.PdfDocument(str(path))
    except pdfium.PdfiumError as exc:
        msg = str(exc)
        if "password" in msg.lower():
            return Extraction(PROTECTED, message="Die PDF-Datei ist mit einem Passwort geschützt.")
        if "security" in msg.lower():
            return Extraction(PROTECTED, message="Die PDF-Datei verwendet eine nicht unterstützte Verschlüsselung.")
        log.info("PDF nicht lesbar: %s (%s)", path, msg)
        return Extraction(UNREADABLE, message="Die PDF-Datei ist beschädigt oder kein gültiges PDF.")
    except Exception as exc:  # noqa: BLE001
        return Extraction(UNREADABLE, message=f"PDF konnte nicht geöffnet werden: {exc}")

    sections: list[Section] = []
    ocr_used = ocr_missing = False
    ocr_pages = 0
    total = 0
    can_ocr = ocr_enabled and ocr.available()
    try:
        for index in range(len(pdf)):
            if should_stop() or total > MAX_CHARS:
                break
            page = pdf[index]
            try:
                textpage = page.get_textpage()
                try:
                    text = textpage.get_text_bounded() or ""
                finally:
                    textpage.close()
                text = text.replace("\r\n", "\n").replace("\x00", "")
                if len(text.strip()) < 25:
                    if can_ocr and ocr_pages < ocr_max_pages:
                        ocr_pages += 1
                        bitmap = page.render(scale=200 / 72)
                        try:
                            ocr_text = ocr.recognize(bitmap.to_pil(), ocr_languages)
                        finally:
                            bitmap.close()
                        if len(ocr_text.strip()) > len(text.strip()):
                            text = ocr_text
                            ocr_used = True
                    elif not can_ocr:
                        ocr_missing = True
            except Exception:  # noqa: BLE001 - einzelne kaputte Seite überspringen
                log.warning("Seite %d in %s nicht lesbar", index + 1, path, exc_info=True)
                text = ""
            finally:
                page.close()
            total += len(text)
            sections.append(Section(f"Seite {index + 1}", text))
    finally:
        pdf.close()
    return _finish(sections, ocr_used, ocr_missing)


# ---------------------------------------------------------------- Word

def extract_docx(path: Path) -> Extraction:
    if _is_ole(path):
        return Extraction(PROTECTED, message="Das Word-Dokument ist mit einem Passwort geschützt.")
    try:
        import docx

        document = docx.Document(str(path))
    except (zipfile.BadZipFile, KeyError, ValueError) as exc:
        return Extraction(UNREADABLE, message=f"Word-Datei ist beschädigt oder kein gültiges .docx: {exc}")
    except Exception as exc:  # noqa: BLE001
        return Extraction(UNREADABLE, message=f"Word-Datei konnte nicht gelesen werden: {exc}")

    parts: list[str] = [p.text for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            seen: list[str] = []
            for cell in row.cells:
                value = cell.text.strip()
                if value and value not in seen:  # verbundene Zellen nur einmal
                    seen.append(value)
            if seen:
                parts.append(" | ".join(seen))
    for section in document.sections:
        for container in (section.header, section.footer):
            try:
                parts.extend(p.text for p in container.paragraphs if p.text.strip())
            except Exception:  # noqa: BLE001
                pass
    return _finish([Section("", "\n".join(parts)[:MAX_CHARS])])


# ---------------------------------------------------------------- Excel

def extract_xlsx(path: Path) -> Extraction:
    if _is_ole(path):
        return Extraction(PROTECTED, message="Die Excel-Datei ist mit einem Passwort geschützt.")
    try:
        import openpyxl

        workbook = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
    except (zipfile.BadZipFile, KeyError, ValueError) as exc:
        return Extraction(UNREADABLE, message=f"Excel-Datei ist beschädigt oder kein gültiges .xlsx: {exc}")
    except Exception as exc:  # noqa: BLE001
        return Extraction(UNREADABLE, message=f"Excel-Datei konnte nicht gelesen werden: {exc}")

    sections: list[Section] = []
    total = 0
    try:
        for sheet in workbook.worksheets:
            lines: list[str] = []
            for row in sheet.iter_rows(values_only=True):
                cells = [str(v).strip() for v in row if v is not None and str(v).strip()]
                if cells:
                    line = " | ".join(cells)
                    lines.append(line)
                    total += len(line)
                if total > MAX_CHARS:
                    break
            sections.append(Section(f"Tabelle {sheet.title}", "\n".join(lines)))
            if total > MAX_CHARS:
                break
    finally:
        workbook.close()
    return _finish(sections)


# ---------------------------------------------------------------- Text

def extract_text(path: Path) -> Extraction:
    try:
        raw = path.read_bytes()[: MAX_CHARS * 2]
    except OSError as exc:
        return Extraction(UNREADABLE, message=str(exc))
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return _finish([Section("", raw.decode(encoding))])
        except UnicodeDecodeError:
            continue
    return Extraction(UNREADABLE, message="Unbekannte Zeichenkodierung.")


def extract(path: Path, ocr_enabled: bool = True, ocr_max_pages: int = 200,
            should_stop: Callable[[], bool] = lambda: False,
            ocr_languages: list[str] | None = None) -> Extraction:
    ext = path.suffix.lower()
    try:
        if ext == ".pdf":
            return extract_pdf(path, ocr_enabled, ocr_max_pages, should_stop, ocr_languages)
        if ext == ".docx":
            return extract_docx(path)
        if ext == ".xlsx":
            return extract_xlsx(path)
        return extract_text(path)
    except PermissionError:
        return Extraction(UNREADABLE, message="Keine Leseberechtigung oder Datei ist gerade geöffnet.")
    except Exception as exc:  # noqa: BLE001 - der Scan darf nie abbrechen
        log.exception("Unerwarteter Fehler bei %s", path)
        return Extraction(UNREADABLE, message=f"Unerwarteter Fehler: {exc}")
