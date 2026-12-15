"""Dateien öffnen und im Dateimanager zeigen (Windows und Linux)."""
from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QMessageBox

from kortan.i18n import tr
from kortan.paths import clean_subprocess_env

log = logging.getLogger(__name__)


def _warn(text: str) -> None:
    QMessageBox.warning(QApplication.activeWindow(), "Kortan", text)


def _open_linux(target: str) -> bool:
    opener = shutil.which("xdg-open") or shutil.which("gio")
    if opener is None:
        return QDesktopServices.openUrl(QUrl.fromLocalFile(target))
    args = [opener, target] if opener.endswith("xdg-open") else [opener, "open", target]
    try:
        subprocess.Popen(args, env=clean_subprocess_env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        return True
    except OSError:
        return False


def open_file(path: str) -> None:
    if not os.path.exists(path):
        _warn(tr("Die Datei ist nicht mehr vorhanden oder das Laufwerk ist nicht erreichbar:\n{path}", path=path))
        return
    try:
        if sys.platform == "win32":
            os.startfile(path)  # öffnet mit dem in Windows eingestellten Programm
        elif not _open_linux(path):
            raise OSError(tr("Kein Programm zum Öffnen gefunden (xdg-open fehlt)."))
    except OSError as exc:
        log.warning("Öffnen fehlgeschlagen: %s", path, exc_info=True)
        _warn(tr("Die Datei konnte nicht geöffnet werden:\n{path}\n\n{error}", path=path, error=exc.strerror or exc))


def show_in_folder(path: str) -> None:
    folder = os.path.dirname(path)
    if sys.platform == "win32":
        if os.path.exists(path):
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
        elif os.path.isdir(folder):
            os.startfile(folder)
        else:
            _warn(tr("Der Ordner ist nicht erreichbar:\n{path}", path=folder))
        return
    if not os.path.isdir(folder):
        _warn(tr("Der Ordner ist nicht erreichbar:\n{path}", path=folder))
        return
    # Linux: Datei im Dateimanager markieren (freedesktop-Schnittstelle), sonst Ordner öffnen
    dbus = shutil.which("dbus-send")
    if dbus and os.path.exists(path):
        uri = QUrl.fromLocalFile(path).toString()
        try:
            done = subprocess.run(
                [dbus, "--session", "--print-reply", "--dest=org.freedesktop.FileManager1",
                 "/org/freedesktop/FileManager1", "org.freedesktop.FileManager1.ShowItems",
                 f"array:string:{uri}", "string:"],
                env=clean_subprocess_env(), capture_output=True, timeout=5,
            )
            if done.returncode == 0:
                return
        except (OSError, subprocess.SubprocessError):
            pass
    _open_linux(folder)
