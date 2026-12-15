"""Oberflächensprache: Vollständigkeit, gespeicherte Texte, Umschalten, Bildschirmgröße."""
import ast
import os
import re
from pathlib import Path

import pytest

from kortan import extract, i18n

SRC = Path(__file__).resolve().parents[1] / "src" / "kortan"


@pytest.fixture(autouse=True)
def reset_language():
    yield
    i18n.set_language("de")


def _used_texts() -> set[str]:
    """Alle festen Texte, die im Code an tr()/show_notice()/show_empty() gehen."""
    found = set()
    for file in SRC.rglob("*.py"):
        if file.name == "i18n.py":
            continue
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            name = getattr(node.func, "id", getattr(node.func, "attr", ""))
            if name in ("tr", "show_notice", "show_empty"):
                for const in ast.walk(node.args[0]):
                    if isinstance(const, ast.Constant) and isinstance(const.value, str) and len(const.value) > 2:
                        found.add(const.value)
    return found


def _stored_messages() -> set[str]:
    """Gründe und Scan-Phasen, die außerhalb der Oberfläche entstehen (f-Strings mit Beispielwert)."""
    found = set()
    for name in ("extract.py", "indexer.py"):
        for node in ast.walk(ast.parse((SRC / name).read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            func = getattr(node.func, "id", getattr(node.func, "attr", ""))
            values = [k.value for k in node.keywords if k.arg == "message"]
            if func in ("progress", "Section") and node.args:
                values.append(node.args[0])
            for value in values:
                if isinstance(value, ast.Constant) and value.value:
                    found.add(value.value)
                elif isinstance(value, ast.JoinedStr):
                    found.add("".join(v.value if isinstance(v, ast.Constant) else "7" for v in value.values))
    return found


def test_every_ui_text_has_a_translation():
    ignore = {".", "win32"}
    missing = [t for t in i18n.missing(_used_texts() - ignore) if re.search(r"[A-Za-zÄÖÜäöü]{3}", t)]
    assert missing == []
    assert i18n.missing(extract.STATUS_LABELS.values()) == []


def test_placeholders_match():
    for de, en in i18n.EN.items():
        assert set(re.findall(r"\{\w+\}", de)) == set(re.findall(r"\{\w+\}", en)), de


def test_stored_messages_are_translated():
    i18n.set_language("en")
    messages = _stored_messages()
    assert len(messages) > 15
    assert [m for m in messages if i18n.tr_stored(m) == m] == []
    assert i18n.tr_stored("Seite 3") == "Page 3"
    assert i18n.tr_stored("Tabelle Kunden 2026") == "Sheet Kunden 2026"
    assert i18n.tr_stored("PDF konnte nicht geöffnet werden: {x}\nZeile 2") == "The PDF could not be opened: {x}\nZeile 2"


def test_german_stays_unchanged():
    assert i18n.tr_stored("Seite 3") == "Seite 3"
    assert i18n.num(1234567) == "1.234.567"
    i18n.set_language("en")
    assert i18n.num(1234567) == "1,234,567"


def test_configured_language_wins(monkeypatch):
    monkeypatch.setattr("kortan.paths.registry_value", lambda name: "de")
    assert i18n.detect("en") == "en"
    assert i18n.detect("") == "de"


@pytest.fixture(scope="module")
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def test_switching_language_is_instant_and_saved(app, tmp_path):
    from kortan.config import Config
    from kortan.store import Store
    from kortan.ui import theme
    from kortan.ui.main_window import MainWindow

    theme.apply(app)
    win = MainWindow(Config(first_run_done=True), Store(tmp_path / "data"), lambda: None)
    assert win.settings_btn.text() == "Einstellungen"
    win.mode.setCurrentIndex(1)
    win.toggle_language()
    assert win.settings_btn.text() == "Settings"
    assert win.mode.currentText() == "Exact words only"  # Auswahl bleibt erhalten
    assert win.mode.currentData() is True
    assert Config.load().ui_language == "en"
    win.toggle_language()
    assert win.settings_btn.text() == "Einstellungen"
    assert Config.load().ui_language == "de"


@pytest.mark.parametrize("lang", ["de", "en"])
def test_settings_buttons_always_fit_on_screen(app, lang):
    """Regression: bei 150/175 % Skalierung lagen die Knöpfe unterhalb des Bildschirms."""
    from PySide6.QtWidgets import QDialogButtonBox

    from kortan.config import Config
    from kortan.ui.settings_dialog import SettingsDialog

    i18n.set_language(lang)
    dlg = SettingsDialog(Config(), first_run=True)
    dlg.show()
    app.processEvents()
    save = dlg.findChild(QDialogButtonBox).button(QDialogButtonBox.Save)
    assert dlg.height() <= app.primaryScreen().availableGeometry().height()
    assert dlg.rect().contains(save.mapTo(dlg, save.rect().bottomRight()))
    dlg.close()
