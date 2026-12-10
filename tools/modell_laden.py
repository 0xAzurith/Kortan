"""Lädt das Embedding-Modell einmalig für den Build herunter.

Kortan selbst lädt zur Laufzeit nie etwas aus dem Internet: Das Modell wird
mit diesem Skript auf dem Entwickler-PC geholt, per SHA-256 geprüft und vom
Build (PyInstaller) fest in das Programm eingepackt.

Modell: intfloat/multilingual-e5-small (MIT-Lizenz), ONNX-Export von Xenova,
int8-quantisiert (~118 MB), 384 Dimensionen, ~100 Sprachen inkl. Deutsch.

Aufruf:  .venv\\Scripts\\python.exe tools\\modell_laden.py
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

REPO = "Xenova/multilingual-e5-small"
REVISION = "main"
ZIEL = Path(__file__).resolve().parent.parent / "models" / "multilingual-e5-small"

# Datei im Repo -> (lokaler Name, erwarteter SHA-256 oder None beim ersten Abruf)
DATEIEN = {
    "onnx/model_quantized.onnx": ("model.onnx", "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193"),
    "tokenizer.json": ("tokenizer.json", "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"),
    "config.json": ("config.json", "cb99455288675345e1a4f411438d5d0adbba5fbd3a67ea4fb03c015433b996c1"),
}


def sha256(pfad: Path) -> str:
    h = hashlib.sha256()
    with pfad.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    fehler = False
    for quelle, (name, erwartet) in DATEIEN.items():
        ziel = ZIEL / name
        if not ziel.exists():
            url = f"https://huggingface.co/{REPO}/resolve/{REVISION}/{quelle}"
            print(f"Lade {url} ...")
            tmp = ziel.with_suffix(ziel.suffix + ".part")
            urllib.request.urlretrieve(url, tmp)
            tmp.replace(ziel)
        ist = sha256(ziel)
        if erwartet and ist != erwartet:
            print(f"FEHLER: Prüfsumme von {name} stimmt nicht ({ist})")
            fehler = True
        else:
            print(f"ok  {name}  {ist}")
    lizenz = ZIEL / "LICENSE.txt"
    lizenz.write_text(
        "intfloat/multilingual-e5-small – MIT License\n"
        "Copyright (c) Microsoft Corporation / intfloat\n"
        "https://huggingface.co/intfloat/multilingual-e5-small\n"
        "ONNX-Export: https://huggingface.co/Xenova/multilingual-e5-small\n",
        encoding="utf-8",
    )
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
