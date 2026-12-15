"""Wo liegt was?

* Programmdateien: dort, wo der Nutzer Kortan installiert hat (nur lesend).
* Daten (Index, Konfiguration, Protokolle) im Datenordner:
  - Windows: vom Installer gewählt (Standard: der Installationsordner) und unter
    HKCU\\Software\\Kortan\\DataDir (Installation nur für mich) bzw.
    HKLM\\Software\\Kortan\\DataDir (für alle Benutzer) abgelegt.
    Ohne Eintrag gilt %LOCALAPPDATA%\\Kortan.
  - Linux: $XDG_DATA_HOME/kortan, also meist ~/.local/share/kortan.
  Die Umgebungsvariable KORTAN_DATA überschreibt den Ordner auf allen Systemen
  (Tests, portable Nutzung).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

REG_KEY = r"Software\Kortan"
IS_WINDOWS = sys.platform == "win32"


def resource_dir() -> Path:
    """Ordner mit mitgelieferten Dateien (Modell, Symbole)."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parents[2]


def model_dir() -> Path:
    return resource_dir() / "models" / "multilingual-e5-small"


def asset(name: str) -> Path:
    return resource_dir() / "assets" / name


def registry_value(name: str) -> str | None:
    """Wert, den der Installer unter Software\\Kortan abgelegt hat (HKCU vor HKLM)."""
    if not IS_WINDOWS:
        return None
    import winreg

    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive, REG_KEY) as key:
                value, _ = winreg.QueryValueEx(key, name)
                if value:
                    return str(value)
        except OSError:
            continue
    return None


def _registry_data_dir() -> str | None:
    return registry_value("DataDir")


def default_data_dir() -> Path:
    if IS_WINDOWS:
        local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(local) / "Kortan"
    xdg = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(xdg) / "kortan"


def data_dir() -> Path:
    raw = os.environ.get("KORTAN_DATA") or _registry_data_dir()
    base = Path(os.path.expanduser(os.path.expandvars(raw))) if raw else default_data_dir()
    base.mkdir(parents=True, exist_ok=True)
    return base


def path_key(path: str) -> str:
    """Vergleichsschlüssel für Pfade: Windows ignoriert Groß-/Kleinschreibung, Linux nicht."""
    return os.path.normcase(path) if IS_WINDOWS else path


def clean_subprocess_env() -> dict:
    """Umgebung für fremde Programme (tesseract, xdg-open).

    Das gepackte Kortan setzt unter Linux LD_LIBRARY_PATH & Co. auf seine eigenen
    Bibliotheken. Fremde Programme sollen die System-Bibliotheken nutzen, daher
    werden die von PyInstaller gesicherten Originalwerte wiederhergestellt.
    """
    env = dict(os.environ)
    if not getattr(sys, "frozen", False) or IS_WINDOWS:
        return env
    for var in ("LD_LIBRARY_PATH", "QT_PLUGIN_PATH", "QML2_IMPORT_PATH", "PYTHONHOME", "PYTHONPATH", "SSL_CERT_FILE"):
        original = env.pop(var + "_ORIG", None)
        if original is not None:
            env[var] = original
        else:
            env.pop(var, None)
    return env
