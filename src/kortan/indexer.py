"""Durchsucht die freigegebenen Ordner und hält den Index aktuell.

Inkrementell: Nur neue oder geänderte Dateien (Größe/Änderungsdatum) werden
neu gelesen, gelöschte Dateien fliegen aus dem Index. Ist ein Ordner oder
Netzlaufwerk gerade nicht erreichbar, bleibt sein Index unangetastet.
"""
from __future__ import annotations

import logging
import os
import re
import stat
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from kortan import extract
from kortan.config import Config
from kortan.store import Chunk, Store

log = logging.getLogger(__name__)

CHUNK_SIZE = 900
CHUNK_OVERLAP = 150


def norm(path: str) -> str:
    p = os.path.normpath(os.path.expandvars(path.strip().strip('"')))
    if re.fullmatch(r"[A-Za-z]:", p):
        p += "\\"
    return p


def system_dirs() -> set[str]:
    """Windows- und Programmordner, die nie gescannt werden."""
    out = set()
    for var in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "ProgramData"):
        value = os.environ.get(var)
        if value:
            out.add(os.path.normcase(os.path.normpath(value)))
    return out


def effective_roots(roots: list[str]) -> list[str]:
    """Entfernt doppelte und verschachtelte Ordner (D:\\ deckt D:\\Akten ab)."""
    cleaned = sorted({norm(r) for r in roots if r.strip()}, key=lambda r: len(r))
    result: list[str] = []
    for root in cleaned:
        key = os.path.normcase(root).rstrip("\\") + "\\"
        if not any(key.startswith(os.path.normcase(r).rstrip("\\") + "\\") for r in result):
            result.append(root)
    return result


_ws = re.compile(r"[ \t\u00a0]+")
_nl = re.compile(r"\n{3,}")


def clean_text(text: str) -> str:
    return _nl.sub("\n\n", _ws.sub(" ", text)).strip()


def chunk_sections(sections: list[extract.Section]) -> list[Chunk]:
    chunks: list[Chunk] = []
    for section in sections:
        text = clean_text(section.text)
        start = 0
        while start < len(text):
            end = min(start + CHUNK_SIZE, len(text))
            if end < len(text):
                window = text[start:end]
                cut = max(window.rfind("\n\n"), window.rfind(". "), window.rfind("\n"))
                if cut > CHUNK_SIZE * 0.5:
                    end = start + cut + 1
            piece = text[start:end].strip()
            if len(piece) >= 3:
                chunks.append(Chunk(len(chunks), section.location, piece))
            if end >= len(text):
                break
            start = max(end - CHUNK_OVERLAP, start + 1)
    return chunks


@dataclass
class ScanReport:
    scanned: int = 0
    indexed: int = 0
    removed: int = 0
    problems: int = 0
    unreachable: list[str] = field(default_factory=list)
    cancelled: bool = False
    seconds: float = 0.0


ProgressFn = Callable[[str, int, int, str], None]


class Indexer:
    def __init__(self, store: Store, config: Config, embedder_factory: Callable):
        self.store = store
        self.config = config
        self._embedder_factory = embedder_factory
        self._embedder = None

    @property
    def embedder(self):
        if self._embedder is None:
            self._embedder = self._embedder_factory()
        return self._embedder

    # ------------------------------------------------------------ Dateien finden
    def _walk(self, root: str, should_stop) -> list[os.DirEntry]:
        excludes = {e.lower() for e in self.config.excludes}
        extensions = {e.lower() for e in self.config.extensions}
        blocked = system_dirs()
        found: list[os.DirEntry] = []
        stack = [root]
        while stack:
            if should_stop():
                break
            current = stack.pop()
            try:
                with os.scandir(current) as it:
                    entries = list(it)
            except OSError as exc:
                log.info("Ordner übersprungen: %s (%s)", current, exc.strerror or exc)
                continue
            for entry in entries:
                try:
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name.lower() in excludes:
                            continue
                        if os.path.normcase(entry.path) in blocked:
                            continue
                        attrs = getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0)
                        if attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                            continue  # Verknüpfungen/Junctions: keine Endlosschleifen
                        stack.append(entry.path)
                    elif entry.is_file(follow_symlinks=False):
                        name = entry.name
                        if name.startswith("~$"):
                            continue  # Office-Sperrdateien
                        if os.path.splitext(name)[1].lower() in extensions:
                            found.append(entry)
                except OSError:
                    continue
        return found

    # ------------------------------------------------------------ Scan
    def scan(self, progress: ProgressFn = lambda *a: None, should_stop=lambda: False) -> ScanReport:
        started = time.time()
        report = ScanReport()
        roots = effective_roots(self.config.roots)

        # Ordner, die nicht mehr freigegeben sind, aus dem Index entfernen
        for old in self.store.roots():
            if old not in roots:
                log.info("Ordner nicht mehr freigegeben, entferne aus Index: %s", old)
                self.store.remove_root(old)

        todo: list[tuple[str, os.DirEntry, os.stat_result]] = []
        for root in roots:
            if should_stop():
                break
            progress("Suche Dateien", 0, 0, root)
            if not os.path.isdir(root):
                log.warning("Nicht erreichbar: %s", root)
                report.unreachable.append(root)
                continue
            entries = self._walk(root, should_stop)
            if should_stop():
                break
            known = self.store.files_under(root)
            seen: set[str] = set()
            for entry in entries:
                key = entry.path.lower()
                seen.add(key)
                try:
                    st = entry.stat()
                except OSError:
                    continue
                old = known.get(key)
                if old is None or old.size != st.st_size or abs(old.mtime - st.st_mtime) > 1e-3:
                    todo.append((root, entry, st))
            gone = [row.id for key, row in known.items() if key not in seen]
            if gone:
                self.store.remove_files(gone)
                report.removed += len(gone)
            report.scanned += len(entries)

        total = len(todo)
        max_bytes = self.config.max_file_mb * 1024 * 1024
        for done, (root, entry, st) in enumerate(todo):
            if should_stop():
                break
            progress("Lese Dokumente", done, total, entry.path)
            path = Path(entry.path)
            if st.st_size > max_bytes:
                result = extract.Extraction(extract.TOO_LARGE, message=f"Größer als {self.config.max_file_mb} MB.")
            else:
                result = extract.extract(path, self.config.ocr_enabled, self.config.ocr_max_pages, should_stop)
            if should_stop():
                break  # halb gelesene Datei nicht speichern, kommt beim nächsten Scan dran
            chunks = chunk_sections(result.sections) if result.status in extract.SEARCHABLE else []
            vectors = None
            if chunks:
                try:
                    vectors = self.embedder.embed_passages([c.text for c in chunks])
                except Exception as exc:  # noqa: BLE001
                    log.exception("Embedding fehlgeschlagen: %s", path)
                    result = extract.Extraction(extract.UNREADABLE, message=f"Analyse fehlgeschlagen: {exc}")
                    chunks = []
            if result.status not in extract.SEARCHABLE:
                report.problems += 1
            self.store.save_file(entry.path, root, st.st_size, st.st_mtime, result.status,
                                 result.message, chunks, vectors)
            report.indexed += 1

        report.cancelled = bool(should_stop())
        if report.indexed or report.removed:
            progress("Räume auf", total, total, "")
            self.store.optimize()
        report.seconds = time.time() - started
        log.info("Scan fertig: %s", report)
        return report
