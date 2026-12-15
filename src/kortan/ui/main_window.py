"""Hauptfenster: Suchzeile, Ergebnisliste, Scan-Status."""
from __future__ import annotations

import html
import logging
import os
import re
import sys
import time

from PySide6.QtCore import QSize, Qt, QThreadPool, QTimer
from PySide6.QtGui import QIcon, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
    QMessageBox, QProgressBar, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from kortan import APP_NAME, __version__, i18n, paths
from kortan.config import Config
from kortan.indexer import Indexer, ScanReport
from kortan.search import Hit, Searcher
from kortan.i18n import num, tr, tr_stored
from kortan.store import Store
from kortan.ui import theme
from kortan.ui.actions import open_file, show_in_folder
from kortan.ui.problems_dialog import ProblemsDialog
from kortan.ui.settings_dialog import SettingsDialog
from kortan.ui.workers import ScanThread, SearchTask, WarmupTask

log = logging.getLogger(__name__)

KIND = {".pdf": "PDF", ".docx": "Word", ".xlsx": "Excel", ".txt": "Text", ".md": "Markdown"}
SHOW_IN_FOLDER = "Im Explorer anzeigen" if sys.platform == "win32" else "Im Dateimanager anzeigen"


def highlight(text: str, terms: list[str]) -> str:
    escaped = html.escape(text)
    if not terms:
        return escaped
    # nur am Wortanfang markieren: "Büro" in "Bürofläche", aber nicht "ich" in "monatlich"
    pattern = re.compile(r"(?<![\w&])(" + "|".join(re.escape(html.escape(t)) for t in sorted(terms, key=len, reverse=True))
                         + ")", re.IGNORECASE)
    color = theme.current["mark"]
    return pattern.sub(lambda m: f'<span style="background:{color}; font-weight:600">{m.group(1)}</span>', escaped)


class ResultCard(QFrame):
    def __init__(self, hit: Hit, parent=None):
        super().__init__(parent)
        self.hit = hit
        self.setObjectName("card")
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tr("{path}\nKlicken zum Öffnen", path=hit.path))
        outer = QHBoxLayout(self)
        outer.setContentsMargins(16, 12, 12, 12)
        outer.setSpacing(12)

        body = QVBoxLayout()
        body.setSpacing(3)
        head = QHBoxLayout()
        head.setSpacing(8)
        title = QLabel(html.escape(hit.name))
        title.setObjectName("hitTitle")
        title.setTextFormat(Qt.RichText)
        head.addWidget(title)
        ext = os.path.splitext(hit.name)[1].lower()
        match = "Wortgenau" if hit.keyword else ("Inhaltlich passend" if hit.similarity is not None else "Teilweise passend")
        for text in filter(None, [tr(KIND.get(ext, ext.upper().strip("."))), tr_stored(hit.location), tr(match)]):
            badge = QLabel(text)
            badge.setObjectName("badge")
            head.addWidget(badge)
        head.addStretch()
        body.addLayout(head)

        path = QLabel(hit.folder)
        path.setObjectName("hitPath")
        path.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        body.addWidget(path)

        snippet = QLabel(highlight(hit.snippet, hit.terms))
        snippet.setTextFormat(Qt.RichText)
        snippet.setWordWrap(True)
        snippet.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        body.addWidget(snippet)
        outer.addLayout(body, 1)

        buttons = QVBoxLayout()
        open_btn = QPushButton(tr("Öffnen"))
        open_btn.clicked.connect(lambda: open_file(hit.path))
        folder_btn = QPushButton(tr("Ordner"))
        folder_btn.setToolTip(tr(SHOW_IN_FOLDER))
        folder_btn.clicked.connect(lambda: show_in_folder(hit.path))
        buttons.addWidget(open_btn)
        buttons.addWidget(folder_btn)
        buttons.addStretch()
        outer.addLayout(buttons)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            open_file(self.hit.path)
        super().mouseReleaseEvent(event)


class MainWindow(QMainWindow):
    def __init__(self, config: Config, store: Store, embedder_factory):
        super().__init__()
        self.config = config
        self.store = store
        self.embedder_factory = embedder_factory
        self.indexer = Indexer(store, config, embedder_factory)
        self.searcher = Searcher(store, embedder_factory)
        self.pool = QThreadPool.globalInstance()
        self.scan_thread: ScanThread | None = None
        self.request_id = 0
        self.last_report: ScanReport | None = None
        self._notice: tuple[str, dict] | None = None  # (Text, Platzhalter) – für Sprachwechsel
        self._empty: tuple[str, dict] | None = None

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(str(paths.asset("kortan.ico" if sys.platform == "win32" else "kortan.png"))))
        theme.fit_to_screen(self, 1040, 760, share=0.9)
        self.setMinimumSize(640, 460)
        self._build()
        self.retranslate()

        self.debounce = QTimer(self, singleShot=True, interval=450)
        self.debounce.timeout.connect(self.run_search)
        QShortcut(QKeySequence("Ctrl+F"), self, activated=lambda: (self.search.setFocus(), self.search.selectAll()))
        QShortcut(QKeySequence("F5"), self, activated=self.toggle_scan)
        QShortcut(QKeySequence("Escape"), self, activated=self.clear_search)
        self.refresh_stats()

    # ------------------------------------------------------------ Aufbau
    def _build(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QHBoxLayout()
        header.setContentsMargins(20, 14, 20, 6)
        header.setSpacing(8)
        self.brand = QLabel()
        self.brand.setPixmap(QPixmap(str(paths.asset("kortan.png"))).scaled(28, 28, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.brand_text = QLabel(f"<b>{APP_NAME}</b>")
        self.brand_text.setStyleSheet("font-size: 13pt")
        header.addWidget(self.brand)
        header.addWidget(self.brand_text)
        header.addStretch()
        self.rescan_btn = QPushButton()
        self.rescan_btn.setObjectName("primary")
        self.rescan_btn.clicked.connect(self.toggle_scan)
        self.settings_btn = QPushButton()
        self.settings_btn.clicked.connect(self.open_settings)
        # Sprachumschalter: zeigt jeweils die andere Sprache an ("English" bzw. "Deutsch")
        self.lang_btn = QPushButton()
        self.lang_btn.setObjectName("lang")
        self.lang_btn.setCursor(Qt.PointingHandCursor)
        self.lang_btn.clicked.connect(self.toggle_language)
        header.addWidget(self.rescan_btn)
        header.addWidget(self.settings_btn)
        header.addWidget(self.lang_btn)
        layout.addLayout(header)

        content = QVBoxLayout()
        content.setContentsMargins(40, 0, 40, 12)
        content.setSpacing(10)
        self.top_space = QWidget()
        self.top_space.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        content.addWidget(self.top_space, 2)

        self.hero = QWidget()
        hero = QVBoxLayout(self.hero)
        hero.setAlignment(Qt.AlignHCenter)
        logo = QLabel()
        logo.setPixmap(QPixmap(str(paths.asset("kortan.png"))).scaled(84, 84, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        logo.setAlignment(Qt.AlignHCenter)
        title = QLabel(APP_NAME)
        title.setObjectName("title")
        title.setAlignment(Qt.AlignHCenter)
        self.subtitle = QLabel()
        self.subtitle.setObjectName("subtitle")
        self.subtitle.setAlignment(Qt.AlignHCenter)
        self.subtitle.setWordWrap(True)
        hero.addWidget(logo)
        hero.addWidget(title)
        hero.addWidget(self.subtitle)
        content.addWidget(self.hero)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.search = QLineEdit()
        self.search.setObjectName("search")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._text_changed)
        self.search.returnPressed.connect(self.run_search)
        self.search.installEventFilter(self)
        bar.addWidget(self.search, 1)
        self.mode = theme.setup_combo(QComboBox())
        self.mode.addItem("", False)
        self.mode.addItem("", True)
        self.mode.currentIndexChanged.connect(self.run_search)
        bar.addWidget(self.mode)
        wrap = QWidget()
        wrap.setLayout(bar)
        wrap.setMaximumWidth(860)
        wrap.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        center = QHBoxLayout()
        center.addStretch(1)
        center.addWidget(wrap, 20)
        center.addStretch(1)
        content.addLayout(center)

        status_row = QHBoxLayout()
        status_row.setAlignment(Qt.AlignHCenter)
        self.status = QLabel()
        self.status.setObjectName("status")
        self.problems_btn = QPushButton()
        self.problems_btn.setObjectName("link")
        self.problems_btn.setCursor(Qt.PointingHandCursor)
        self.problems_btn.clicked.connect(self.show_problems)
        status_row.addWidget(self.status)
        status_row.addWidget(self.problems_btn)
        content.addLayout(status_row)

        self.notice = QFrame()
        self.notice.setObjectName("notice")
        nl = QHBoxLayout(self.notice)
        self.notice_text = QLabel()
        self.notice_text.setWordWrap(True)
        nl.addWidget(self.notice_text)
        self.notice.hide()
        content.addWidget(self.notice)

        self.results = QListWidget()
        self.results.setObjectName("results")
        self.results.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.results.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.results.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.results.setSpacing(5)
        self.results.itemActivated.connect(lambda item: open_file(item.data(Qt.UserRole)))
        self.results.currentItemChanged.connect(self._mark_current)
        self.results.hide()
        content.addWidget(self.results, 8)

        self.empty = QLabel()
        self.empty.setObjectName("subtitle")
        self.empty.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        self.empty.setWordWrap(True)
        self.empty.hide()
        content.addWidget(self.empty, 8)

        self.bottom_space = QWidget()
        self.bottom_space.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        content.addWidget(self.bottom_space, 3)
        layout.addLayout(content, 1)

        self.scanbar = QFrame()
        self.scanbar.setObjectName("scanbar")
        sl = QHBoxLayout(self.scanbar)
        sl.setContentsMargins(20, 8, 20, 8)
        self.scan_label = QLabel()
        self.scan_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.scan_progress = QProgressBar()
        self.scan_progress.setTextVisible(False)
        self.scan_progress.setFixedWidth(220)
        sl.addWidget(self.scan_label, 1)
        sl.addWidget(self.scan_progress)
        self.scanbar.hide()
        layout.addWidget(self.scanbar)

        self.about = QLabel()
        self.about.setObjectName("status")
        self.about.setContentsMargins(0, 0, 12, 0)
        self.statusBar().addPermanentWidget(self.about)
        self.statusBar().setSizeGripEnabled(False)

    # ------------------------------------------------------------ Sprache
    def retranslate(self) -> None:
        """Alle Texte in der aktuellen Sprache setzen (beim Start und nach dem Umschalten)."""
        scanning = self.scan_thread is not None
        self.rescan_btn.setText(tr("■  Scan abbrechen") if scanning else tr("⟳  Neu scannen"))
        self.rescan_btn.setToolTip(tr("Scan anhalten – bereits gelesene Dateien bleiben im Index") if scanning else
                                   tr("Freigegebene Ordner jetzt nach neuen, geänderten und gelöschten Dateien durchsuchen (F5)"))
        self.settings_btn.setText(tr("Einstellungen"))
        self.lang_btn.setText(tr("English"))
        self.lang_btn.setToolTip(tr("Switch to English"))
        self.subtitle.setText(tr("Finde Dokumente nach ihrem Inhalt – lokal auf deinem PC, ohne Cloud."))
        self.search.setPlaceholderText(tr("Wonach suchst du? z. B. „Kündigungsfrist Mietvertrag Büro“"))
        self.mode.setItemText(0, tr("Intelligent"))
        self.mode.setItemText(1, tr("Nur exakte Wörter"))
        self.mode.setToolTip(tr("Intelligent: findet auch inhaltlich passende Dokumente mit anderen Formulierungen.\n"
                                "Nur exakte Wörter: zeigt nur Dokumente, die die Suchwörter enthalten."))
        self.about.setText(tr("v{version} · Freeware · GPLv3", version=__version__))
        self.about.setToolTip(tr(
            "Kortan – Copyright (C) 2026 0xAzurith\n"
            "Freie Software unter der GNU General Public License v3. Ohne jede Gewährleistung.\n"
            "Lizenztext: LICENSE.txt im Installationsordner.\n"
            "Quelltext: https://github.com/0xAzurith/Kortan"))
        if self._notice:
            self.notice_text.setText(tr(self._notice[0], **self._notice[1]))
        if self._empty:
            self.empty.setText(tr(self._empty[0], **self._empty[1]))
        self.refresh_stats()

    def toggle_language(self) -> None:
        self.set_language("en" if i18n.language() == "de" else "de")

    def set_language(self, code: str) -> None:
        """Sprache dauerhaft festlegen (Umschalter im Hauptfenster)."""
        self.config.ui_language = code
        self.config.save()
        self.apply_language(code)

    def apply_language(self, code: str) -> None:
        if code == i18n.language():
            return
        i18n.set_language(code)
        app = QApplication.instance()
        theme.install_qt_translation(app)
        self.retranslate()
        # Trefferkarten (Abzeichen, Knöpfe) neu aufbauen
        if self.results.isVisible() and self.search.text().strip():
            self.run_search()

    # ------------------------------------------------------------ Anzeige
    def _set_search_mode(self, active: bool) -> None:
        self.hero.setVisible(not active)
        self.top_space.setVisible(not active)
        self.bottom_space.setVisible(not active)

    def refresh_stats(self) -> None:
        s = self.store.stats()
        if s["total"] == 0:
            self.status.setText(tr("Noch keine Dokumente im Index."))
        else:
            self.status.setText(tr("{n} Dokumente durchsuchbar", n=num(s["searchable"])))
        self.problems_btn.setVisible(s["problems"] > 0)
        self.problems_btn.setText(tr("· {n} nicht durchsuchbar – anzeigen", n=num(s["problems"])))

    def show_notice(self, text: str | None, **kwargs) -> None:
        """text ist der deutsche Originaltext (Schlüssel), damit er beim Sprachwechsel mitwechselt."""
        self._notice = (text, kwargs) if text else None
        self.notice.setVisible(bool(text))
        self.notice_text.setText(tr(text, **kwargs) if text else "")

    def show_empty(self, text: str, **kwargs) -> None:
        self._empty = (text, kwargs)
        self.empty.setText(tr(text, **kwargs))
        self.empty.show()

    def _mark_current(self, current, previous) -> None:
        for item in (previous, current):
            if item is not None:
                card = self.results.itemWidget(item)
                if card is not None:
                    card.setProperty("selected", item is current)
                    card.style().unpolish(card)
                    card.style().polish(card)

    def eventFilter(self, obj, event) -> bool:
        if obj is self.search and event.type() == event.Type.KeyPress and event.key() == Qt.Key_Down:
            if self.results.count():
                self.results.setFocus()
                self.results.setCurrentRow(0)
                return True
        return super().eventFilter(obj, event)

    # ------------------------------------------------------------ Suche
    def _text_changed(self, text: str) -> None:
        if not text.strip():
            self.clear_search()
        else:
            self.debounce.start()

    def clear_search(self) -> None:
        self.debounce.stop()
        self.request_id += 1
        if self.search.text():
            self.search.clear()
        self.results.clear()
        self.results.hide()
        self.empty.hide()
        self._set_search_mode(False)

    def run_search(self) -> None:
        query = self.search.text().strip()
        if not query:
            return
        self.debounce.stop()
        self.request_id += 1
        self._set_search_mode(True)
        self.statusBar().showMessage(tr("Suche …"))
        task = SearchTask(self.request_id, self.searcher, query, bool(self.mode.currentData()))
        task.signals.done.connect(self._show_results)
        self.pool.start(task)

    def _show_results(self, request_id: int, hits) -> None:
        if request_id != self.request_id:
            return  # veraltete Antwort, inzwischen wurde weitergetippt
        self.statusBar().clearMessage()
        self.results.clear()
        if isinstance(hits, Exception):
            self.results.hide()
            self.show_empty("Die Suche ist fehlgeschlagen: {error}", error=hits)
            return
        if not hits:
            self.results.hide()
            msg = "Keine passenden Dokumente gefunden."
            if self.store.stats()["total"] == 0:
                msg = "Der Index ist noch leer. Warte, bis der Scan fertig ist, oder füge unter Einstellungen Ordner hinzu."
            self.show_empty(msg)
            return
        self._empty = None
        self.empty.hide()
        self.results.show()
        for hit in hits:
            item = QListWidgetItem()
            item.setData(Qt.UserRole, hit.path)
            card = ResultCard(hit)
            self.results.addItem(item)
            self.results.setItemWidget(item, card)
        self._fit_cards()
        self.statusBar().showMessage(tr("{n} Treffer", n=num(len(hits))), 4000)

    def _fit_cards(self) -> None:
        """Karten auf Listenbreite bringen; Höhe hängt vom Zeilenumbruch ab."""
        width = max(self.results.viewport().width() - 2 * self.results.spacing() - 2, 300)
        for i in range(self.results.count()):
            item = self.results.item(i)
            card = self.results.itemWidget(item)
            if card:
                card.setFixedWidth(width)
                height = card.layout().totalHeightForWidth(width) if card.layout().hasHeightForWidth() \
                    else card.sizeHint().height()
                item.setSizeHint(QSize(width, height))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit_cards()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        QTimer.singleShot(0, self._fit_cards)

    # ------------------------------------------------------------ Scan
    def start_scan(self) -> None:
        if self.scan_thread is not None or not self.config.roots:
            return
        self.show_notice(None)
        self.scan_thread = ScanThread(self.indexer, self)
        self.scan_thread.progress.connect(self._scan_progress)
        self.scan_thread.done.connect(self._scan_done)
        self.scan_thread.start()
        self.retranslate()
        self.scan_label.setText(tr("Scan startet …"))
        self.scan_progress.setRange(0, 0)
        self.scanbar.show()

    def toggle_scan(self) -> None:
        if self.scan_thread is None:
            self.start_scan()
        else:
            self.scan_thread.stop()
            self.rescan_btn.setEnabled(False)
            self.scan_label.setText(tr("Wird angehalten …"))

    def _scan_progress(self, phase: str, done: int, total: int, current: str) -> None:
        if total:
            self.scan_progress.setRange(0, total)
            self.scan_progress.setValue(done)
            self.scan_label.setText(tr("{phase}: {done} von {total} – {current}", phase=tr(phase),
                                       done=num(done + 1), total=num(total), current=current))
        else:
            self.scan_progress.setRange(0, 0)
            self.scan_label.setText(f"{tr(phase)} … {current}")
        if done % 10 == 0:
            self.refresh_stats()

    def _scan_done(self, result) -> None:
        self.scan_thread.wait()
        self.scan_thread = None
        self.scanbar.hide()
        self.rescan_btn.setEnabled(True)
        self.retranslate()
        if isinstance(result, Exception):
            self.show_notice("Der Scan wurde wegen eines Fehlers abgebrochen: {error}. Details stehen im Protokoll im Datenordner.",
                             error=result)
            return
        self.last_report = result
        if result.unreachable:
            self.show_notice("Nicht erreichbar (der bisherige Index bleibt erhalten): {paths}",
                             paths=", ".join(result.unreachable))
        when = time.strftime("%H:%M")
        if result.cancelled:
            self.statusBar().showMessage(tr("Scan angehalten um {when}.", when=when), 10000)
        else:
            self.statusBar().showMessage(tr("Scan fertig um {when}: {indexed} neu gelesen, {removed} entfernt.",
                                            when=when, indexed=num(result.indexed), removed=num(result.removed)), 15000)
        if self.search.text().strip():
            self.run_search()

    # ------------------------------------------------------------ Dialoge
    def open_settings(self, first_run: bool = False) -> None:
        before = (list(self.config.roots), list(self.config.extensions), list(self.config.excludes),
                  self.config.ocr_enabled, list(self.config.ocr_languages), self.config.max_file_mb)
        dialog = SettingsDialog(self.config, first_run=first_run, parent=self)
        accepted = dialog.exec()
        if accepted and dialog.chosen_language:
            self.apply_language(dialog.chosen_language)  # in config.json schon gespeichert
        if accepted:
            after = (list(self.config.roots), list(self.config.extensions), list(self.config.excludes),
                     self.config.ocr_enabled, list(self.config.ocr_languages), self.config.max_file_mb)
            if after != before or first_run:
                if self.scan_thread is not None:
                    QMessageBox.information(self, APP_NAME, tr("Die neuen Einstellungen gelten ab dem nächsten Scan."))
                else:
                    self.start_scan()

    def show_problems(self) -> None:
        ProblemsDialog(self.store, self).exec()

    # ------------------------------------------------------------ Start/Ende
    def startup(self) -> None:
        self.pool.start(WarmupTask(self.embedder_factory))
        if not self.config.first_run_done or not self.config.roots:
            self.open_settings(first_run=True)
        elif self.config.scan_on_start:
            self.start_scan()
        self.search.setFocus()

    def closeEvent(self, event) -> None:
        if self.scan_thread is not None:
            self.scan_thread.stop()
            self.scan_label.setText(tr("Wird beendet …"))
            self.scan_thread.wait(15000)
        super().closeEvent(event)
