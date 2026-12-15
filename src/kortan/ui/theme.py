"""Hell/Dunkel-Design passend zur Projekt-Webseite (folgt dem System)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette
from PySide6.QtWidgets import QComboBox, QStyledItemDelegate, QWidget

from kortan import paths

DARK = {
    "bg": "#0d1117", "bg_alt": "#11161d", "surface": "#161c24", "border": "#2a3441",
    "text": "#e6edf3", "muted": "#9aa8b6", "accent": "#2fd4bf", "accent_strong": "#5fe3d1",
    "accent_text": "#062521", "warn": "#f3c35b", "warn_bg": "#2a2414", "hover": "#1c2430",
    "mark": "#24524c", "item_hover": "#263241", "item_selected": "#1f4d47",
}
LIGHT = {
    "bg": "#f7f9fb", "bg_alt": "#eef2f6", "surface": "#ffffff", "border": "#d6dde5",
    "text": "#16202b", "muted": "#566372", "accent": "#0b766a", "accent_strong": "#085c53",
    "accent_text": "#ffffff", "warn": "#8a5a00", "warn_bg": "#fdf1d8", "hover": "#eef6f5",
    "mark": "#c9efe9", "item_hover": "#e3ebf2", "item_selected": "#c9efe9",
}

current = DARK


def is_dark() -> bool:
    try:
        return QGuiApplication.styleHints().colorScheme() != Qt.ColorScheme.Light
    except AttributeError:
        return True


def _icon(name: str) -> str:
    """Pfad für url() in Stylesheets (immer mit /)."""
    return paths.asset(f"ui/{name}").as_posix()


def setup_combo(combo: QComboBox) -> QComboBox:
    """Ohne eigenen Delegate ignoriert Qt die ::item-Regeln im Aufklappmenü."""
    combo.setItemDelegate(QStyledItemDelegate(combo))
    return combo


def fit_to_screen(window: QWidget, width: int, height: int, share: float = 0.92) -> None:
    """Fenstergröße auf den sichtbaren Bildschirmbereich begrenzen.

    Bei 150 %/175 % Anzeigeskalierung bleibt von einem Full-HD-Bildschirm nur
    ca. 1100 × 600 logische Pixel übrig – größere Fenster würden abgeschnitten.
    """
    screen = window.screen() or QGuiApplication.primaryScreen()
    if screen is None:
        window.resize(width, height)
        return
    area = screen.availableGeometry()
    window.resize(min(width, int(area.width() * share)), min(height, int(area.height() * share)))


_qt_translator = None


def install_qt_translation(app) -> None:
    """Qt-eigene Texte (Kontextmenüs, Standard-Dialoge) in der Oberflächensprache."""
    global _qt_translator
    from PySide6.QtCore import QLibraryInfo, QTranslator

    from kortan import i18n

    if _qt_translator is not None:
        app.removeTranslator(_qt_translator)
        _qt_translator = None
    if i18n.language() == "en":
        return  # Qt ist von Haus aus englisch
    translator = QTranslator(app)
    if translator.load(f"qtbase_{i18n.language()}", QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        app.installTranslator(translator)
        _qt_translator = translator


def apply(app) -> dict:
    global current
    current = DARK if is_dark() else LIGHT
    c = current
    variant = "dark" if current is DARK else "light"
    arrow_up = _icon(f"chevron-up-{variant}.svg")
    arrow, arrow_active = _icon(f"chevron-{variant}.svg"), _icon(f"chevron-accent-{variant}.svg")
    app.setStyle("Fusion")
    pal = QPalette()
    pal.setColor(QPalette.Window, QColor(c["bg"]))
    pal.setColor(QPalette.WindowText, QColor(c["text"]))
    pal.setColor(QPalette.Base, QColor(c["surface"]))
    pal.setColor(QPalette.AlternateBase, QColor(c["bg_alt"]))
    pal.setColor(QPalette.Text, QColor(c["text"]))
    pal.setColor(QPalette.Button, QColor(c["surface"]))
    pal.setColor(QPalette.ButtonText, QColor(c["text"]))
    pal.setColor(QPalette.Highlight, QColor(c["accent"]))
    pal.setColor(QPalette.HighlightedText, QColor(c["accent_text"]))
    pal.setColor(QPalette.ToolTipBase, QColor(c["surface"]))
    pal.setColor(QPalette.ToolTipText, QColor(c["text"]))
    pal.setColor(QPalette.PlaceholderText, QColor(c["muted"]))
    pal.setColor(QPalette.Link, QColor(c["accent"]))
    app.setPalette(pal)
    app.setStyleSheet(
        f"""
        * {{ font-family: "Segoe UI Variable Text", "Segoe UI", "Noto Sans", "Cantarell", "DejaVu Sans", sans-serif; font-size: 10pt; }}
        QMainWindow, QDialog {{ background: {c['bg']}; }}
        QLabel#title {{ font-size: 30pt; font-weight: 600; }}
        QLabel#subtitle, QLabel.muted, QLabel#status {{ color: {c['muted']}; }}
        QLineEdit#search {{
            font-size: 14pt; padding: 12px 18px; border-radius: 24px;
            border: 1px solid {c['border']}; background: {c['surface']};
        }}
        QLineEdit#search:focus {{ border: 2px solid {c['accent']}; padding: 11px 17px; }}
        QLineEdit, QSpinBox, QComboBox {{
            padding: 6px 10px; border-radius: 8px; border: 1px solid {c['border']}; background: {c['surface']};
        }}
        /* Auswahlfeld: Platz rechts für den Pfeil, Pfeil mit Abstand zum Rand */
        QComboBox {{ padding: 6px 36px 6px 12px; min-height: 20px; color: {c['text']}; combobox-popup: 0; }}
        QComboBox:hover, QComboBox:focus, QComboBox:on {{ border-color: {c['accent']}; }}
        QComboBox::drop-down {{
            subcontrol-origin: border; subcontrol-position: center right;
            width: 30px; border: none; background: transparent; margin-right: 4px;
        }}
        QComboBox::down-arrow {{ image: url("{arrow}"); width: 12px; height: 12px; }}
        QComboBox::down-arrow:hover, QComboBox::down-arrow:on {{ image: url("{arrow_active}"); }}
        QSpinBox {{ padding-right: 28px; min-height: 20px; }}
        QSpinBox::up-button, QSpinBox::down-button {{
            subcontrol-origin: border; width: 22px; border: none; background: transparent; margin-right: 3px;
        }}
        QSpinBox::up-button {{ subcontrol-position: top right; margin-top: 3px; }}
        QSpinBox::down-button {{ subcontrol-position: bottom right; margin-bottom: 3px; }}
        QSpinBox::up-button:hover, QSpinBox::down-button:hover {{ background: {c['item_hover']}; border-radius: 4px; }}
        QSpinBox::up-arrow {{ image: url("{arrow_up}"); width: 10px; height: 10px; }}
        QSpinBox::down-arrow {{ image: url("{arrow}"); width: 10px; height: 10px; }}
        QComboBox QAbstractItemView {{
            background: {c['surface']}; color: {c['text']}; border: 1px solid {c['border']};
            padding: 4px; outline: 0;
            selection-background-color: {c['item_selected']}; selection-color: {c['text']};
        }}
        QComboBox QAbstractItemView::item {{
            min-height: 26px; padding: 4px 12px; border-radius: 6px; color: {c['text']};
        }}
        QComboBox QAbstractItemView::item:hover {{ background: {c['item_hover']}; color: {c['text']}; }}
        QComboBox QAbstractItemView::item:selected {{
            background: {c['item_selected']}; color: {c['text']}; font-weight: 600;
        }}
        QPushButton {{
            padding: 7px 14px; border-radius: 8px; border: 1px solid {c['border']}; background: {c['surface']};
        }}
        QPushButton:hover {{ background: {c['hover']}; border-color: {c['accent']}; }}
        QPushButton:disabled {{ color: {c['muted']}; }}
        QPushButton#primary {{
            background: {c['accent']}; color: {c['accent_text']}; border: none; font-weight: 600;
        }}
        QPushButton#primary:hover {{ background: {c['accent_strong']}; }}
        QPushButton#lang {{ padding: 7px 10px; color: {c['muted']}; background: transparent; }}
        QPushButton#lang:hover {{ color: {c['text']}; background: {c['hover']}; }}
        QPushButton#link {{ border: none; background: transparent; color: {c['accent']}; padding: 2px 4px; }}
        QPushButton#link:hover {{ text-decoration: underline; }}
        QListWidget#results {{ border: none; background: transparent; outline: none; }}
        QListWidget#results::item {{ border: none; padding: 0; margin: 0; }}
        QListWidget#results::item:selected, QListWidget#results::item:hover {{ background: transparent; }}
        QFrame#card {{ background: {c['surface']}; border: 1px solid {c['border']}; border-radius: 12px; }}
        QFrame#card:hover, QFrame#card[selected="true"] {{ border-color: {c['accent']}; background: {c['hover']}; }}
        QLabel#hitTitle {{ font-size: 12pt; font-weight: 600; color: {c['accent']}; }}
        QLabel#hitPath {{ color: {c['muted']}; font-size: 9pt; }}
        QLabel#badge {{
            color: {c['muted']}; border: 1px solid {c['border']}; border-radius: 6px; padding: 1px 6px; font-size: 8pt;
        }}
        QFrame#scanbar {{ background: {c['bg_alt']}; border-top: 1px solid {c['border']}; }}
        QProgressBar {{ border: none; background: {c['border']}; border-radius: 3px; max-height: 6px; }}
        QProgressBar::chunk {{ background: {c['accent']}; border-radius: 3px; }}
        QFrame#notice {{ background: {c['warn_bg']}; border-radius: 8px; }}
        QFrame#notice QLabel {{ color: {c['warn']}; }}
        QListWidget, QTableWidget {{
            background: {c['surface']}; border: 1px solid {c['border']}; border-radius: 8px;
        }}
        QHeaderView::section {{
            background: {c['bg_alt']}; color: {c['muted']}; border: none; padding: 6px; font-weight: 600;
        }}
        QGroupBox {{ border: 1px solid {c['border']}; border-radius: 10px; margin-top: 14px; padding: 12px; }}
        QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 4px; color: {c['muted']}; }}
        QToolTip {{ border: 1px solid {c['border']}; padding: 4px; }}
        QScrollArea#settingsScroll, QWidget#settingsBody {{ background: transparent; border: none; }}
        QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
        QScrollBar::handle:vertical {{ background: {c['border']}; border-radius: 4px; min-height: 32px; }}
        QScrollBar::handle:vertical:hover {{ background: {c['muted']}; }}
        QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
        QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
        """
    )
    return c
