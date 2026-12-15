"""Einstellungen als config.json im Datenordner."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from kortan import paths

DEFAULT_EXTENSIONS = [".pdf", ".docx", ".xlsx", ".txt", ".md"]

# Ordnernamen, die nie durchsucht werden (Groß-/Kleinschreibung egal).
# Systemordner wie C:\Windows oder C:\Program Files schließt der Scanner
# zusätzlich über ihren vollen Pfad aus (siehe indexer.system_dirs).
DEFAULT_EXCLUDES = [
    "$Recycle.Bin",
    "System Volume Information",
    "AppData",
    "node_modules",
    ".git",
    ".venv",
    "__pycache__",
]


@dataclass
class Config:
    roots: list[str] = field(default_factory=list)
    excludes: list[str] = field(default_factory=lambda: list(DEFAULT_EXCLUDES))
    extensions: list[str] = field(default_factory=lambda: list(DEFAULT_EXTENSIONS))
    scan_on_start: bool = True
    ocr_enabled: bool = True
    ocr_languages: list[str] = field(default_factory=list)  # leer = automatisch
    ocr_max_pages: int = 200
    max_file_mb: int = 200
    first_run_done: bool = False
    ui_language: str = ""  # "de", "en" oder leer = automatisch (Installer-Sprache bzw. Systemsprache)

    @property
    def path(self) -> Path:
        return paths.data_dir() / "config.json"

    @classmethod
    def load(cls) -> "Config":
        cfg = cls()
        try:
            raw = json.loads(cfg.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cfg
        for key, value in raw.items():
            if key in cls.__dataclass_fields__:
                setattr(cfg, key, value)
        cfg.extensions = [e.lower() if e.startswith(".") else "." + e.lower() for e in cfg.extensions]
        return cfg

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)
