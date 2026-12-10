"""Hell/Dunkel-Design passend zur Projekt-Webseite (folgt dem System)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette

DARK = {
    "bg": "#0d1117", "bg_alt": "#11161d", "surface": "#161c24", "border": "#2a3441",
    "text": "#e6edf3", "muted": "#9aa8b6", "accent": "#2fd4bf", "accent_strong": "#5fe3d1",
    "accent_text": "#062521", "warn": "#f3c35b", "warn_bg": "#2a2414", "hover": "#1c2430",
    "mark": "#24524c",
}
LIGHT = {
    "bg": "#f7f9fb", "bg_alt": "#eef2f6", "surface": "#ffffff", "border": "#d6dde5",
    "text": "#16202b", "muted": "#566372", "accent": "#0b766a", "accent_strong": "#085c53",
    "accent_text": "#ffffff", "warn": "#8a5a00", "warn_bg": "#fdf1d8", "hover": "#eef6f5",
    "mark": "#c9efe9",
}

current = DARK


def is_dark() -> bool:
    try:
        return QGuiApplication.styleHints().colorScheme() != Qt.ColorScheme.Light
    except AttributeError:
        return True


def apply(app) -> dict:
    global current
    current = DARK if is_dark() else LIGHT
    c = current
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
        QPushButton {{
            padding: 7px 14px; border-radius: 8px; border: 1px solid {c['border']}; background: {c['surface']};
        }}
        QPushButton:hover {{ background: {c['hover']}; border-color: {c['accent']}; }}
        QPushButton:disabled {{ color: {c['muted']}; }}
        QPushButton#primary {{
            background: {c['accent']}; color: {c['accent_text']}; border: none; font-weight: 600;
        }}
        QPushButton#primary:hover {{ background: {c['accent_strong']}; }}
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
        """
    )
    return c
