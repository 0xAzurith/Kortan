"""Sprache der Oberfläche: Deutsch (Quelltext) und Englisch.

Die deutschen Texte im Code sind gleichzeitig die Schlüssel. ``tr()`` liefert
in der englischen Oberfläche die Übersetzung aus ``EN``; fehlt ein Eintrag,
bleibt der deutsche Text stehen (``missing()`` findet solche Lücken, ein Test
prüft das).

Texte, die beim Scannen im Index gespeichert werden (Fundstellen wie
"Seite 3", Gründe wie "Größer als 200 MB."), bleiben deutsch gespeichert und
werden erst bei der Anzeige mit ``tr_stored()`` übersetzt – so wirkt ein
Sprachwechsel sofort, ohne neuen Scan.
"""
from __future__ import annotations

import locale
import os
import re

LANGUAGES = {"de": "Deutsch", "en": "English"}
_lang = "de"


def language() -> str:
    return _lang


def set_language(code: str) -> str:
    global _lang
    _lang = code if code in LANGUAGES else "en"
    return _lang


def detect(configured: str = "") -> str:
    """Gewählte Sprache, sonst die Sprache aus dem Installer, sonst die Systemsprache."""
    if configured in LANGUAGES:
        return configured
    from kortan import paths

    installer = (paths.registry_value("Language") or "").lower()
    if installer in LANGUAGES:
        return installer
    system = ""
    try:
        from PySide6.QtCore import QLocale

        system = QLocale.system().name()
    except Exception:  # noqa: BLE001
        system = locale.getlocale()[0] or os.environ.get("LANG", "")
    return "de" if system.lower().startswith("de") else "en"


def tr(text: str, **kwargs) -> str:
    out = EN.get(text, text) if _lang == "en" else text
    return out.format(**kwargs) if kwargs else out


def num(value: int) -> str:
    """Tausendertrennzeichen passend zur Sprache: 1.234 bzw. 1,234."""
    s = f"{value:,}"
    return s.replace(",", ".") if _lang == "de" else s


# ---------------------------------------------------------------- gespeicherte Texte
_patterns: list[tuple[re.Pattern, str]] | None = None


def _compile() -> list[tuple[re.Pattern, str]]:
    out = []
    for de, en in EN.items():
        if "{" not in de:
            continue
        parts = re.split(r"(\{\w+\})", de)
        regex = "".join(f"(?P<{p[1:-1]}>.+?)" if re.fullmatch(r"\{\w+\}", p) else re.escape(p) for p in parts)
        out.append((re.compile(f"^{regex}$", re.S), en))
    return out


def tr_stored(text: str) -> str:
    """Übersetzt einen beim Scannen gespeicherten deutschen Text (auch mit Platzhaltern)."""
    global _patterns
    if _lang == "de" or not text:
        return text
    if text in EN:
        return EN[text]
    if _patterns is None:
        _patterns = _compile()
    for regex, en in _patterns:
        m = regex.match(text)
        if m:
            return en.format(**m.groupdict())
    return text


def missing(texts) -> list[str]:
    return [t for t in texts if t not in EN]


# ---------------------------------------------------------------- Englisch
EN: dict[str, str] = {
    # Hauptfenster
    "Finde Dokumente nach ihrem Inhalt – lokal auf deinem PC, ohne Cloud.":
        "Find documents by what's inside them – locally on your PC, no cloud.",
    "Wonach suchst du? z. B. „Kündigungsfrist Mietvertrag Büro“":
        "What are you looking for? e.g. “notice period office lease”",
    "⟳  Neu scannen": "⟳  Rescan",
    "■  Scan abbrechen": "■  Stop scan",
    "Freigegebene Ordner jetzt nach neuen, geänderten und gelöschten Dateien durchsuchen (F5)":
        "Check the selected folders for new, changed and deleted files now (F5)",
    "Scan anhalten – bereits gelesene Dateien bleiben im Index":
        "Stop the scan – files read so far stay in the index",
    "Einstellungen": "Settings",
    "Intelligent": "Smart",
    "Nur exakte Wörter": "Exact words only",
    "Intelligent: findet auch inhaltlich passende Dokumente mit anderen Formulierungen.\n"
    "Nur exakte Wörter: zeigt nur Dokumente, die die Suchwörter enthalten.":
        "Smart: also finds documents that match in meaning but use different wording.\n"
        "Exact words only: shows only documents that contain the search words.",
    "English": "Deutsch",
    "Switch to English": "Auf Deutsch umstellen",
    "Noch keine Dokumente im Index.": "No documents in the index yet.",
    "{n} Dokumente durchsuchbar": "{n} documents searchable",
    "· {n} nicht durchsuchbar – anzeigen": "· {n} not searchable – show",
    "Suche …": "Searching …",
    "Die Suche ist fehlgeschlagen: {error}": "The search failed: {error}",
    "Keine passenden Dokumente gefunden.": "No matching documents found.",
    "Der Index ist noch leer. Warte, bis der Scan fertig ist, oder füge unter Einstellungen Ordner hinzu.":
        "The index is still empty. Wait for the scan to finish, or add folders in Settings.",
    "{n} Treffer": "{n} results",
    "Scan startet …": "Scan starting …",
    "Wird angehalten …": "Stopping …",
    "Wird beendet …": "Closing …",
    "{phase}: {done} von {total} – {current}": "{phase}: {done} of {total} – {current}",
    "Der Scan wurde wegen eines Fehlers abgebrochen: {error}. Details stehen im Protokoll im Datenordner.":
        "The scan stopped because of an error: {error}. Details are in the log in the data folder.",
    "Nicht erreichbar (der bisherige Index bleibt erhalten): {paths}":
        "Not reachable (the existing index is kept): {paths}",
    "Scan angehalten um {when}.": "Scan stopped at {when}.",
    "Scan fertig um {when}: {indexed} neu gelesen, {removed} entfernt.":
        "Scan finished at {when}: {indexed} read, {removed} removed.",
    "Die neuen Einstellungen gelten ab dem nächsten Scan.": "The new settings apply from the next scan.",
    "{path}\nKlicken zum Öffnen": "{path}\nClick to open",
    "Öffnen": "Open",
    "Ordner": "Folder",
    "Im Explorer anzeigen": "Show in Explorer",
    "Im Dateimanager anzeigen": "Show in file manager",
    "Wortgenau": "Exact match",
    "Inhaltlich passend": "Related content",
    "Teilweise passend": "Partial match",
    "Text": "Text",
    "v{version} · Freeware · GPLv3": "v{version} · Freeware · GPLv3",
    "Kortan – Copyright (C) 2026 0xAzurith\n"
    "Freie Software unter der GNU General Public License v3. Ohne jede Gewährleistung.\n"
    "Lizenztext: LICENSE.txt im Installationsordner.\n"
    "Quelltext: https://github.com/0xAzurith/Kortan":
        "Kortan – Copyright (C) 2026 0xAzurith\n"
        "Free software under the GNU General Public License v3. Without any warranty.\n"
        "License text: LICENSE.txt in the installation folder.\n"
        "Source code: https://github.com/0xAzurith/Kortan",
    # Scan-Phasen
    "Suche Dateien": "Finding files",
    "Lese Dokumente": "Reading documents",
    "Räume auf": "Cleaning up",
    # Einstellungen
    "Willkommen bei Kortan": "Welcome to Kortan",
    "<h2>Willkommen bei Kortan</h2>"
    "Wähle aus, welche Ordner oder Laufwerke Kortan durchsuchen darf. Kortan liest nur dort, "
    "speichert den Suchindex auf diesem PC und sendet nichts ins Internet.<br>"
    "Du kannst die Auswahl später jederzeit unter <b>Einstellungen</b> ändern.":
        "<h2>Welcome to Kortan</h2>"
        "Choose which folders or drives Kortan may search. Kortan only reads there, "
        "keeps the search index on this PC and sends nothing to the internet.<br>"
        "You can change your choice at any time under <b>Settings</b>.",
    "Sprache": "Language",
    "Sprache der Oberfläche:": "Interface language:",
    "Automatisch (Systemsprache)": "Automatic (system language)",
    "Durchsuchte Orte": "Searched locations",
    "Ordner hinzufügen …": "Add folder …",
    "Laufwerk hinzufügen": "Add drive",
    "Netzwerkpfad …": "Network path …",
    "Entfernen": "Remove",
    "Unterordner werden automatisch mit durchsucht. Systemordner {system} und Kortans eigene Ordner werden immer übersprungen.":
        "Subfolders are searched automatically. System folders {system} and Kortan's own folders are always skipped.",
    "(Windows, Programme)": "(Windows, Program Files)",
    "Verhalten": "Behavior",
    "Beim Programmstart automatisch nach neuen und geänderten Dateien suchen":
        "Look for new and changed files automatically when Kortan starts",
    "Dateitypen:": "File types:",
    "Dateien überspringen, die größer sind als": "Skip files larger than",
    "Ordnernamen, die nie durchsucht werden (mit Komma getrennt):": "Folder names that are never searched (comma-separated):",
    "Texterkennung (OCR) für eingescannte PDFs": "Text recognition (OCR) for scanned PDFs",
    "Eingescannte Seiten ohne Textebene per Texterkennung lesen": "Read scanned pages without a text layer using text recognition",
    "Sprachen der Dokumente ({backend}) – mehrere möglich:": "Languages of your documents ({backend}) – choose one or more:",
    "Keine Texterkennung verfügbar. ": "No text recognition available. ",
    "In Windows ist keine Sprache mit Texterkennung installiert.": "No language with text recognition is installed in Windows.",
    "Bitte Tesseract installieren, z. B. „sudo apt install tesseract-ocr tesseract-ocr-deu“, und Kortan neu starten.":
        "Please install Tesseract, e.g. “sudo apt install tesseract-ocr tesseract-ocr-eng”, and restart Kortan.",
    "Weitere Sprachen: Windows-Einstellungen → Zeit und Sprache → Sprache & Region → "
    "Sprache hinzufügen (mit „Optische Zeichenerkennung“). Danach Kortan neu starten.":
        "More languages: Windows Settings → Time & language → Language & region → "
        "Add a language (with “Optical character recognition”). Then restart Kortan.",
    "Weitere Sprachen über die Paketverwaltung installieren, z. B. „sudo apt install tesseract-ocr-fra“. Danach Kortan neu starten.":
        "Install more languages with your package manager, e.g. “sudo apt install tesseract-ocr-fra”. Then restart Kortan.",
    "Index und Einstellungen liegen in: <b>{path}</b>": "Index and settings are stored in: <b>{path}</b>",
    "Speichern und scannen": "Save and scan",
    "Speichern": "Save",
    "Abbrechen": "Cancel",
    "   (zurzeit nicht erreichbar)": "   (currently not reachable)",
    "Erreichbar": "Reachable",
    "Nicht erreichbar – der vorhandene Index bleibt erhalten.": "Not reachable – the existing index is kept.",
    "Ordner auswählen": "Choose folder",
    "Keine Laufwerke gefunden": "No drives found",
    "Netzwerkpfad": "Network path",
    "Pfad zur Freigabe bzw. zum eingehängten Netzlaufwerk, z. B. {example}:":
        "Path to the share or mounted network drive, e.g. {example}:",
    "/mnt/server oder /run/user/1000/gvfs/…": "/mnt/server or /run/user/1000/gvfs/…",
    "\\\\server\\dokumente": "\\\\server\\documents",
    "Bitte einen vollständigen Pfad angeben, z. B. {example}.": "Please enter a full path, e.g. {example}.",
    "Bitte mindestens einen Ordner oder ein Laufwerk hinzufügen.": "Please add at least one folder or drive.",
    "Bitte mindestens einen Dateityp auswählen.": "Please select at least one file type.",
    "Bitte mindestens eine Sprache für die Texterkennung auswählen oder die Texterkennung ausschalten.":
        "Please select at least one language for text recognition, or turn text recognition off.",
    # Laufwerke
    "Wechseldatenträger": "Removable drive",
    "Lokales Laufwerk": "Local drive",
    "Netzlaufwerk": "Network drive",
    "CD/DVD": "CD/DVD",
    "RAM-Disk": "RAM disk",
    "Laufwerk": "Drive",
    "Dateisystem": "File system",
    "Persönlicher Ordner": "Home folder",
    # Liste nicht durchsuchbarer Dateien
    "Nicht durchsuchbare Dateien": "Files that can't be searched",
    "Diese Dateien hat Kortan gefunden, kann ihren Inhalt aber nicht durchsuchen – zum Beispiel, weil sie "
    "mit einem Passwort geschützt oder beschädigt sind. Sie werden beim nächsten Scan erneut geprüft, "
    "sobald sie sich ändern.":
        "Kortan found these files but can't search their content – for example because they are "
        "password-protected or damaged. They are checked again in the next scan as soon as they change.",
    "Anzeigen:": "Show:",
    "Alle ({n})": "All ({n})",
    "Datei": "File",
    "Status": "Status",
    "Grund": "Reason",
    "Datei öffnen": "Open file",
    "Im Ordner zeigen": "Show in folder",
    "Schließen": "Close",
    # Dateistatus
    "Durchsuchbar": "Searchable",
    "Durchsuchbar (Texterkennung)": "Searchable (text recognition)",
    "Geschützt / Nicht durchsuchbar": "Protected / not searchable",
    "Nicht lesbar / Nicht durchsuchbar": "Unreadable / not searchable",
    "Kein Text gefunden": "No text found",
    "Bild-Dokument ohne Texterkennung": "Image document without text recognition",
    "Zu groß / Übersprungen": "Too large / skipped",
    # Gründe (im Index gespeichert, Anzeige über tr_stored)
    "Das Dokument enthält nur Bilder und die Texterkennung ist aus oder nicht verfügbar.":
        "The document contains only images and text recognition is off or not available.",
    "Die Datei enthält keinen auslesbaren Text.": "The file contains no readable text.",
    "Die PDF-Datei ist mit einem Passwort geschützt.": "The PDF file is password-protected.",
    "Die PDF-Datei verwendet eine nicht unterstützte Verschlüsselung.": "The PDF file uses an unsupported encryption.",
    "Die PDF-Datei ist beschädigt oder kein gültiges PDF.": "The PDF file is damaged or not a valid PDF.",
    "PDF konnte nicht geöffnet werden: {error}": "The PDF could not be opened: {error}",
    "Das Word-Dokument ist mit einem Passwort geschützt.": "The Word document is password-protected.",
    "Word-Datei ist beschädigt oder kein gültiges .docx: {error}": "The Word file is damaged or not a valid .docx: {error}",
    "Word-Datei konnte nicht gelesen werden: {error}": "The Word file could not be read: {error}",
    "Die Excel-Datei ist mit einem Passwort geschützt.": "The Excel file is password-protected.",
    "Excel-Datei ist beschädigt oder kein gültiges .xlsx: {error}": "The Excel file is damaged or not a valid .xlsx: {error}",
    "Excel-Datei konnte nicht gelesen werden: {error}": "The Excel file could not be read: {error}",
    "Unbekannte Zeichenkodierung.": "Unknown character encoding.",
    "Keine Leseberechtigung oder Datei ist gerade geöffnet.": "No read permission, or the file is currently open.",
    "Unerwarteter Fehler: {error}": "Unexpected error: {error}",
    "Größer als {mb} MB.": "Larger than {mb} MB.",
    "Analyse fehlgeschlagen: {error}": "Analysis failed: {error}",
    # Fundstellen (im Index gespeichert)
    "Seite {page}": "Page {page}",
    "Tabelle {sheet}": "Sheet {sheet}",
    # Texterkennung
    "Windows-Texterkennung": "Windows text recognition",
    "Deutsch": "German", "Englisch": "English", "Französisch": "French", "Italienisch": "Italian",
    "Spanisch": "Spanish", "Niederländisch": "Dutch", "Polnisch": "Polish", "Portugiesisch": "Portuguese",
    "Tschechisch": "Czech", "Dänisch": "Danish", "Schwedisch": "Swedish", "Norwegisch": "Norwegian",
    "Finnisch": "Finnish", "Türkisch": "Turkish", "Russisch": "Russian", "Ukrainisch": "Ukrainian",
    "Ungarisch": "Hungarian", "Rumänisch": "Romanian", "Kroatisch": "Croatian", "Deutsch (Fraktur)": "German (Fraktur)",
    # Öffnen / Programmstart
    "Die Datei ist nicht mehr vorhanden oder das Laufwerk ist nicht erreichbar:\n{path}":
        "The file no longer exists or the drive is not reachable:\n{path}",
    "Die Datei konnte nicht geöffnet werden:\n{path}\n\n{error}": "The file could not be opened:\n{path}\n\n{error}",
    "Kein Programm zum Öffnen gefunden (xdg-open fehlt).": "No program found to open it (xdg-open is missing).",
    "Der Ordner ist nicht erreichbar:\n{path}": "The folder is not reachable:\n{path}",
    "Kortan läuft bereits.": "Kortan is already running.",
    "Der Suchindex in {path} konnte nicht geöffnet werden:\n{error}": "The search index in {path} could not be opened:\n{error}",
}
