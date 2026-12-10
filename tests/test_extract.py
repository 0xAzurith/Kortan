import sys

import pytest

from kortan import extract, ocr
from kortan.indexer import chunk_sections, effective_roots


def test_text_pdf(sample_dir):
    r = extract.extract(sample_dir / "Verträge" / "Mietvertrag Bürofläche Hauptstraße.pdf")
    assert r.status == extract.OK
    assert len(r.sections) == 2
    assert "Kündigung" in r.sections[1].text
    assert r.sections[1].location == "Seite 2"


def test_scanned_pdf_uses_ocr(sample_dir):
    r = extract.extract(sample_dir / "Rechnung Elektro Schmidt (Scan).pdf")
    if not ocr.available():
        assert r.status == extract.NO_OCR
        return
    assert r.status == extract.OK_OCR
    assert "Sicherungskasten" in r.sections[0].text


def test_encrypted_pdf_is_protected(sample_dir):
    r = extract.extract(sample_dir / "Gehaltsabrechnung (geschützt).pdf")
    assert r.status == extract.PROTECTED
    assert "Passwort" in r.message


def test_broken_pdf_does_not_raise(sample_dir):
    r = extract.extract(sample_dir / "Defekt.pdf")
    assert r.status == extract.UNREADABLE


def test_encrypted_docx(sample_dir):
    assert extract.extract(sample_dir / "Passwortgeschützt.docx").status == extract.PROTECTED


def test_docx_and_xlsx(sample_dir):
    d = extract.extract(sample_dir / "Protokoll Teamsitzung Oktober.docx")
    assert d.status == extract.OK and "Urlaubsplanung" in d.sections[0].text
    x = extract.extract(sample_dir / "Inventarliste Büro.xlsx")
    assert x.status == extract.OK
    assert [s.location for s in x.sections] == ["Tabelle Inventar", "Tabelle Lieferanten"]
    assert "Beamer | Besprechungsraum" in x.sections[0].text


def test_chunking_overlaps_and_keeps_location():
    text = ("Satz Nummer eins. " * 200).strip()
    chunks = chunk_sections([extract.Section("Seite 7", text)])
    assert len(chunks) > 3
    assert all(len(c.text) <= 900 for c in chunks)
    assert all(c.location == "Seite 7" for c in chunks)
    assert [c.chunk_no for c in chunks] == list(range(len(chunks)))


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-Pfade")
def test_effective_roots_removes_nested_windows():
    roots = effective_roots(["D:\\Akten", "d:\\", "D:\\Akten\\2026", "\\\\server\\freigabe"])
    assert roots == ["d:\\", "\\\\server\\freigabe"]


@pytest.mark.skipif(sys.platform == "win32", reason="Linux-Pfade")
def test_effective_roots_removes_nested_linux():
    roots = effective_roots(["/home/a/Akten", "/home/a", "/home/a/Akten/2026", "/mnt/server", "/home/A"])
    assert roots == ["/home/A", "/home/a", "/mnt/server"]  # Linux: Groß-/Kleinschreibung zählt


def test_ocr_languages_are_selectable():
    langs = [l.code for l in ocr.languages()]
    if not langs:
        pytest.skip("keine Texterkennung installiert")
    assert ocr.resolve(["gibt-es-nicht"]) == ocr.resolve([])  # Unbekanntes -> automatisch
    assert ocr.resolve([langs[0]]) == [langs[0]]
    assert ocr.signature(False, []) == "aus"
    assert ocr.signature(True, [langs[0]]) != "aus"


def test_ocr_quality_prefers_real_words():
    assert ocr.quality("Rechnung Nr 4711 Sicherungskasten") > ocr.quality("R3 ch | ~ ,, 4711")


@pytest.mark.skipif(sys.platform == "win32", reason="Linux-Einhängepunkte")
def test_linux_drives_list_home():
    import os

    from kortan import drives

    roots = [d.root for d in drives.list_drives()]
    assert os.path.expanduser("~") in roots or "/" in roots
