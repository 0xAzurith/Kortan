# -*- mode: python ; coding: utf-8 -*-
# PyInstaller-Bauplan für Kortan (Ordner-Build, wird danach von Inno Setup verpackt).
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules, copy_metadata
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo,
)

ROOT = Path(SPECPATH)
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
nums = tuple(int(x) for x in (VERSION.split("-")[0].split(".") + ["0"] * 4)[:4])

datas = [
    (str(ROOT / "models" / "multilingual-e5-small"), "models/multilingual-e5-small"),
    (str(ROOT / "assets" / "kortan.ico"), "assets"),
    (str(ROOT / "assets" / "kortan.png"), "assets"),
]
binaries = []
hiddenimports = collect_submodules("winrt")

for pkg in ("lancedb", "lance_namespace", "lance_namespace_urllib3_client"):
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
    except Exception:
        pass
for pkg in ("lancedb", "pyarrow", "pydantic", "tokenizers", "onnxruntime"):
    try:
        datas += copy_metadata(pkg)
    except Exception:
        pass

version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=nums, prodvers=nums),
    kids=[
        StringFileInfo([StringTable("040704B0", [
            StringStruct("ProductName", "Kortan"),
            StringStruct("FileDescription", "Kortan – lokale Dokumentensuche"),
            StringStruct("FileVersion", VERSION),
            StringStruct("ProductVersion", VERSION),
            StringStruct("OriginalFilename", "Kortan.exe"),
            StringStruct("InternalName", "Kortan"),
            StringStruct("CompanyName", "0xAzurith"),
            StringStruct("LegalCopyright", "Copyright (C) 2026 0xAzurith - GNU GPLv3"),
        ])]),
        VarFileInfo([VarStruct("Translation", [0x0407, 1200])]),
    ],
)

a = Analysis(
    [str(ROOT / "src" / "kortan" / "__main__.py")],
    pathex=[str(ROOT / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=[
        "tkinter", "matplotlib", "pandas", "IPython", "pytest", "pypdf", "PyInstaller",
        "huggingface_hub", "hf_xet", "pyarrow.flight",
        "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtNetwork", "PySide6.QtSql", "PySide6.QtTest",
        "PySide6.QtOpenGL", "PySide6.QtPdf", "PySide6.QtMultimedia", "PySide6.QtWebEngineCore",
    ],
    noarchive=False,
)

# Ballast, den Kortan nicht braucht (spart ~60 MB)
DROP = ("opengl32sw.dll", "arrow_flight.dll", "arrow_python_flight.dll", "_avif.", "hf_xet")


def keep(entry):
    name = entry[0].replace("\\", "/").lower()
    return not (name.endswith(".lib") or any(d.lower() in name for d in DROP))


a.binaries = [b for b in a.binaries if keep(b)]
a.datas = [d for d in a.datas if keep(d)]
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Kortan",
    icon=str(ROOT / "assets" / "kortan.ico"),
    version=version_info,
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Kortan", upx=False)
