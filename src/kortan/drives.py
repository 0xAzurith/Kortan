"""Laufwerke bzw. Einhängepunkte und deren Erreichbarkeit (Windows und Linux)."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass

TYPES = {2: "Wechseldatenträger", 3: "Lokales Laufwerk", 4: "Netzlaufwerk", 5: "CD/DVD", 6: "RAM-Disk"}

# Linux: Dateisysteme, die echte Daten enthalten (alles andere sind Pseudo-Dateisysteme)
LINUX_LOCAL_FS = {"ext2", "ext3", "ext4", "btrfs", "xfs", "zfs", "f2fs", "jfs", "reiserfs",
                  "vfat", "exfat", "ntfs", "ntfs3", "fuseblk", "hfsplus"}
LINUX_NETWORK_FS = {"nfs", "nfs4", "cifs", "smb3", "smbfs", "sshfs", "fuse.sshfs", "davfs", "fuse.rclone"}


@dataclass
class Drive:
    root: str
    kind: str
    label: str

    @property
    def title(self) -> str:
        if sys.platform == "win32":
            name = f"{self.label} ({self.root.rstrip(chr(92))})" if self.label else self.root
        else:
            name = f"{self.root} ({self.label})" if self.label else self.root
        from kortan.i18n import tr

        return f"{name} – {tr(self.kind)}"


def _windows_drives() -> list[Drive]:
    import ctypes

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


def _unescape(value: str) -> str:
    # /proc/mounts kodiert Leerzeichen & Co. oktal (\040)
    return value.encode("latin-1", "backslashreplace").decode("unicode_escape")


def _linux_drives() -> list[Drive]:
    drives: list[Drive] = []
    seen: set[str] = set()
    try:
        with open("/proc/mounts", encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return [Drive("/", "Dateisystem", "")]
    for line in lines:
        parts = line.split()
        if len(parts) < 3:
            continue
        device, mount, fstype = _unescape(parts[0]), _unescape(parts[1]), parts[2]
        if mount in seen or mount.startswith(("/proc", "/sys", "/dev", "/snap", "/boot", "/var/lib", "/run/user")):
            continue
        if fstype in LINUX_NETWORK_FS:
            kind = "Netzlaufwerk"
        elif fstype in LINUX_LOCAL_FS:
            kind = "Wechseldatenträger" if mount.startswith(("/media", "/run/media")) else "Lokales Laufwerk"
        else:
            continue
        seen.add(mount)
        label = "" if mount == "/" else os.path.basename(device)
        drives.append(Drive(mount, kind, label))
    home = os.path.expanduser("~")
    if home not in seen:
        drives.insert(0, Drive(home, "Persönlicher Ordner", ""))
    return drives


def list_drives() -> list[Drive]:
    return _windows_drives() if sys.platform == "win32" else _linux_drives()


def reachable(path: str) -> bool:
    try:
        return os.path.isdir(path)
    except OSError:
        return False
