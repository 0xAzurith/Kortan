"""Wo liegt was?

* Programmdateien: dort, wo der Nutzer Kortan installiert hat (nur lesend).
* Daten (Index, Konfiguration, Protokolle): getrennt davon in einem eigenen
  Datenordner. Der Installer lässt den Nutzer diesen Ordner wählen und legt
  ihn unter HKCU\\Software\\Kortan\\DataDir ab. Ohne Eintrag gilt
  %LOCALAPPDATA%\\Kortan. Für Tests und portable Nutzung kann die
  Umgebungsvariable KORTAN_DATA den Ordner überschreiben.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

REG_KEY = r"Software\Kortan"


def resource_dir() -> Path:
    """Ordner mit mitgelieferten Dateien (Modell, Symbole)."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parents[2]


def model_dir() -> Path:
    return resource_dir() / "models" / "multilingual-e5-small"


def asset(name: str) -> Path:
    return resource_dir() / "assets" / name


def _registry_data_dir() -> str | None:
    if sys.platform != "win32":
        return None
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_KEY) as key:
            value, _ = winreg.QueryValueEx(key, "DataDir")
            return str(value) if value else None
    except OSError:
        return None


def data_dir() -> Path:
    raw = os.environ.get("KORTAN_DATA") or _registry_data_dir()
    if raw:
        base = Path(os.path.expandvars(raw))
    else:
        local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        base = Path(local) / "Kortan"
    base.mkdir(parents=True, exist_ok=True)
    return base
