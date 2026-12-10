"""Hintergrund-Threads, damit die Oberfläche nie einfriert."""
from __future__ import annotations

import logging

from PySide6.QtCore import QObject, QRunnable, QThread, Signal

log = logging.getLogger(__name__)


class ScanThread(QThread):
    progress = Signal(str, int, int, str)
    done = Signal(object)  # ScanReport oder Exception

    def __init__(self, indexer, parent=None):
        super().__init__(parent)
        self.indexer = indexer
        self._stop = False

    def stop(self) -> None:
        self._stop = True

    def run(self) -> None:
        try:
            report = self.indexer.scan(
                progress=lambda *a: self.progress.emit(*a), should_stop=lambda: self._stop
            )
            self.done.emit(report)
        except Exception as exc:  # noqa: BLE001
            log.exception("Scan abgebrochen")
            self.done.emit(exc)


class _SearchSignals(QObject):
    done = Signal(int, object)  # Anfrage-Nr., Trefferliste oder Exception


class SearchTask(QRunnable):
    def __init__(self, request_id: int, searcher, query: str, exact: bool):
        super().__init__()
        self.signals = _SearchSignals()
        self.request_id, self.searcher, self.query, self.exact = request_id, searcher, query, exact

    def run(self) -> None:
        try:
            hits = self.searcher.search(self.query, exact_only=self.exact)
        except Exception as exc:  # noqa: BLE001
            log.exception("Suche fehlgeschlagen")
            hits = exc
        self.signals.done.emit(self.request_id, hits)


class WarmupTask(QRunnable):
    """Lädt das KI-Modell vor, damit die erste Suche sofort antwortet."""

    def __init__(self, factory):
        super().__init__()
        self.factory = factory

    def run(self) -> None:
        try:
            self.factory()
        except Exception:  # noqa: BLE001
            log.exception("Modell konnte nicht geladen werden")
