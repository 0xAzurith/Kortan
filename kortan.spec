# -*- mode: python ; coding: utf-8 -*-
# PyInstaller-Bauplan für Kortan (Ordner-Build).
# Windows: danach von Inno Setup verpackt (bauen.ps1).
# Linux:   danach als AppImage verpackt (packaging/linux/bauen-linux.sh).
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules, copy_metadata

WINDOWS = sys.platform == "win32"

ROOT = Path(SPECPATH)
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
nums = tuple(int(x) for x in (VERSION.split("-")[0].split(".") + ["0"] * 4)[:4])

datas = [
    (str(ROOT / "models" / "multilingual-e5-small"), "models/multilingual-e5-small"),
    (str(ROOT / "assets" / "kortan.ico"), "assets"),
    (str(ROOT / "assets" / "kortan.png"), "assets"),
    (str(ROOT / "assets" / "ui"), "assets/ui"),
]
binaries = []
hiddenimports = collect_submodules("winrt") if WINDOWS else []

if not WINDOWS:
    # Qt braucht für X11 einige xcb-Bibliotheken, die auf schlanken Systemen
    # fehlen (v. a. libxcb-cursor0) – sie werden mitgeliefert.
    # Die Grundbibliotheken (libxcb, libX11) kommen immer vom System.
    for lib in ("libxcb-cursor.so.0", "libxcb-icccm.so.4", "libxcb-image.so.0", "libxcb-keysyms.so.1",
                "libxcb-render-util.so.0", "libxcb-util.so.1", "libxcb-shape.so.0", "libxcb-xinerama.so.0",
                "libxcb-xkb.so.1", "libxcb-xinput.so.0", "libxkbcommon-x11.so.0"):
        for libdir in ("/usr/lib/x86_64-linux-gnu", "/usr/lib64", "/usr/lib"):
            candidate = Path(libdir) / lib
            if candidate.exists():
                binaries.append((str(candidate), "."))
                break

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

version_info = None
if WINDOWS:
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo,
    )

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

# DPI-Verhalten fest im Manifest: Windows vergrößert das Fenster nicht unscharf,
# sondern Kortan zeichnet bei 125/150/175 % selbst in voller Auflösung.
MANIFEST = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1">
    <application>
      <supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/>
    </application>
  </compatibility>
  <application xmlns="urn:schemas-microsoft-com:asm.v3">
    <windowsSettings>
      <dpiAware xmlns="http://schemas.microsoft.com/SMI/2005/WindowsSettings">true/pm</dpiAware>
      <dpiAwareness xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">PerMonitorV2, PerMonitor</dpiAwareness>
      <longPathAware xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">true</longPathAware>
    </windowsSettings>
  </application>
</assembly>
"""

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
DROP = ("opengl32sw.dll", "arrow_flight.dll", "arrow_python_flight.dll", "libarrow_flight",
        "libarrow_python_flight", "_avif.", "hf_xet")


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
    icon=str(ROOT / "assets" / "kortan.ico") if WINDOWS else None,
    version=version_info,
    manifest=MANIFEST if WINDOWS else None,
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Kortan", upx=False)
