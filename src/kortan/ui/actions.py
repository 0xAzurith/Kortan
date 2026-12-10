"""Dateien öffnen und im Explorer zeigen."""
from __future__ import annotations

import logging
import os
import subprocess

from PySide6.QtWidgets import QApplication, QMessageBox

log = logging.getLogger(__name__)


def _warn(text: str) -> None:
    QMessageBox.warning(QApplication.activeWindow(), "Kortan", text)


def open_file(path: str) -> None:
    if not os.path.exists(path):
        _warn(f"Die Datei ist nicht mehr vorhanden oder das Laufwerk ist nicht erreichbar:\n{path}")
        return
    try:
        os.startfile(path)  # öffnet mit dem in Windows eingestellten Programm
    except OSError as exc:
        log.warning("Öffnen fehlgeschlagen: %s", path, exc_info=True)
        _warn(f"Die Datei konnte nicht geöffnet werden:\n{path}\n\n{exc.strerror or exc}")


def show_in_folder(path: str) -> None:
    if os.path.exists(path):
        subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
    elif os.path.isdir(os.path.dirname(path)):
        os.startfile(os.path.dirname(path))
    else:
        _warn(f"Der Ordner ist nicht erreichbar:\n{os.path.dirname(path)}")
