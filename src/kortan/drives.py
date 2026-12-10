"""Laufwerke und deren Erreichbarkeit (Windows)."""
from __future__ import annotations

import ctypes
import os
from dataclasses import dataclass

TYPES = {2: "Wechseldatenträger", 3: "Lokales Laufwerk", 4: "Netzlaufwerk", 5: "CD/DVD", 6: "RAM-Disk"}


@dataclass
class Drive:
    root: str
    kind: str
    label: str

    @property
    def title(self) -> str:
        name = f"{self.label} ({self.root.rstrip(chr(92))})" if self.label else self.root
        return f"{name} – {self.kind}"


def list_drives() -> list[Drive]:
    if os.name != "nt":
        return []
    kernel = ctypes.windll.kernel32
    buf = ctypes.create_unicode_buffer(1024)
    kernel.GetLogicalDriveStringsW(len(buf), buf)
    drives: list[Drive] = []
    for root in buf[:].split("\0"):
        if not root:
            continue
        kind = kernel.GetDriveTypeW(root)
        if kind == 5:  # optische Laufwerke weglassen
            continue
        label = ctypes.create_unicode_buffer(261)
        old_mode = kernel.SetErrorMode(1)  # keine "Kein Datenträger"-Meldungen
        try:
            kernel.GetVolumeInformationW(root, label, len(label), None, None, None, None, 0)
        finally:
            kernel.SetErrorMode(old_mode)
        drives.append(Drive(root, TYPES.get(kind, "Laufwerk"), label.value))
    return drives


def reachable(path: str) -> bool:
    try:
        return os.path.isdir(path)
    except OSError:
        return False
