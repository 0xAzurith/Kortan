"""Einstellungen und Ersteinrichtung: Welche Orte darf Kortan durchsuchen?"""
from __future__ import annotations

import os
import sys

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QGroupBox, QHBoxLayout, QInputDialog, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton, QScrollArea, QSpinBox, QVBoxLayout,
    QWidget,
)

from kortan import drives, i18n, ocr, paths
from kortan.config import DEFAULT_EXCLUDES, Config
from kortan.i18n import tr
from kortan.indexer import norm
from kortan.ui import theme

IS_WINDOWS = sys.platform == "win32"
OCR_HELP_WINDOWS = ("Weitere Sprachen: Windows-Einstellungen → Zeit und Sprache → Sprache & Region → "
                    "Sprache hinzufügen (mit „Optische Zeichenerkennung“). Danach Kortan neu starten.")
OCR_HELP_LINUX = ("Weitere Sprachen über die Paketverwaltung installieren, z. B. "
                  "„sudo apt install tesseract-ocr-fra“. Danach Kortan neu starten.")
TYPES = [(".pdf", "PDF"), (".docx", "Word (.docx)"), (".xlsx", "Excel (.xlsx)"), (".txt", "Text (.txt)"), (".md", "Markdown (.md)")]


class SettingsDialog(QDialog):
    def __init__(self, config: Config, first_run: bool = False, parent=None):
        super().__init__(parent)
        self.config = config
        self.chosen_language: str | None = None  # nach "Speichern": gewählte Oberflächensprache
        self.setWindowTitle(tr("Willkommen bei Kortan") if first_run else tr("Einstellungen"))
        # Inhalt scrollt, die Knöpfe unten bleiben immer sichtbar – auch bei
        # 150 %/175 % Anzeigeskalierung auf kleinen Bildschirmen.
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 12)
        outer.setSpacing(8)
        scroll = QScrollArea()
        scroll.setObjectName("settingsScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget()
        body.setObjectName("settingsBody")
        layout = QVBoxLayout(body)
        layout.setContentsMargins(16, 12, 16, 4)
        layout.setSpacing(12)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)

        if first_run:
            intro = QLabel(tr(
                "<h2>Willkommen bei Kortan</h2>"
                "Wähle aus, welche Ordner oder Laufwerke Kortan durchsuchen darf. Kortan liest nur dort, "
                "speichert den Suchindex auf diesem PC und sendet nichts ins Internet.<br>"
                "Du kannst die Auswahl später jederzeit unter <b>Einstellungen</b> ändern."
            ))
            intro.setWordWrap(True)
            layout.addWidget(intro)

        # ---------------------------------------------------- Sprache (zweisprachig beschriftet,
        # damit man sie auch findet, wenn man die aktuelle Sprache nicht versteht)
        lang_row = QHBoxLayout()
        lang_row.addWidget(QLabel("Sprache / Language:"))
        self.language = theme.setup_combo(QComboBox())
        self.language.addItem(tr("Automatisch (Systemsprache)"), "")
        for code, name in i18n.LANGUAGES.items():
            self.language.addItem(name, code)
        self.language.setCurrentIndex(max(0, self.language.findData(config.ui_language)))
        lang_row.addWidget(self.language)
        lang_row.addStretch()
        layout.addLayout(lang_row)

        # ---------------------------------------------------- Orte
        places = QGroupBox(tr("Durchsuchte Orte"))
        pl = QVBoxLayout(places)
        self.roots = QListWidget()
        self.roots.setMinimumHeight(150)
        for root in config.roots:
            self._add_root(root)
        pl.addWidget(self.roots)
        row = QHBoxLayout()
        add_folder = QPushButton(tr("Ordner hinzufügen …"))
        add_folder.clicked.connect(self._pick_folder)
        add_drive = QPushButton(tr("Laufwerk hinzufügen"))
        drive_menu = QMenu(add_drive)
        drive_menu.aboutToShow.connect(lambda: self._fill_drive_menu(drive_menu))
        add_drive.setMenu(drive_menu)
        add_net = QPushButton(tr("Netzwerkpfad …"))
        add_net.clicked.connect(self._add_network)
        remove = QPushButton(tr("Entfernen"))
        remove.clicked.connect(self._remove_selected)
        for b in (add_folder, add_drive, add_net):
            row.addWidget(b)
        row.addStretch()
        row.addWidget(remove)
        pl.addLayout(row)
        hint = QLabel(tr("Unterordner werden automatisch mit durchsucht. Systemordner {system} und Kortans eigene "
                         "Ordner werden immer übersprungen.",
                         system=tr("(Windows, Programme)") if IS_WINDOWS else "(/usr, /etc, /proc …)"))
        hint.setProperty("class", "muted")
        hint.setWordWrap(True)
        pl.addWidget(hint)
        layout.addWidget(places)

        # ---------------------------------------------------- Verhalten
        behaviour = QGroupBox(tr("Verhalten"))
        bl = QVBoxLayout(behaviour)
        self.scan_on_start = QCheckBox(tr("Beim Programmstart automatisch nach neuen und geänderten Dateien suchen"))
        self.scan_on_start.setChecked(config.scan_on_start)
        bl.addWidget(self.scan_on_start)
        types_row = QHBoxLayout()
        types_row.addWidget(QLabel(tr("Dateitypen:")))
        self.types: dict[str, QCheckBox] = {}
        for ext, label in TYPES:
            box = QCheckBox(tr(label))
            box.setChecked(ext in config.extensions)
            self.types[ext] = box
            types_row.addWidget(box)
        types_row.addStretch()
        bl.addLayout(types_row)
        size_row = QHBoxLayout()
        size_row.addWidget(QLabel(tr("Dateien überspringen, die größer sind als")))
        self.max_mb = QSpinBox()
        self.max_mb.setRange(1, 5000)
        self.max_mb.setSuffix(" MB")
        self.max_mb.setValue(config.max_file_mb)
        size_row.addWidget(self.max_mb)
        size_row.addStretch()
        bl.addLayout(size_row)
        bl.addWidget(QLabel(tr("Ordnernamen, die nie durchsucht werden (mit Komma getrennt):")))
        self.excludes = QLineEdit(", ".join(config.excludes))
        self.excludes.setPlaceholderText(", ".join(DEFAULT_EXCLUDES))
        bl.addWidget(self.excludes)
        layout.addWidget(behaviour)

        # ---------------------------------------------------- Texterkennung
        layout.addWidget(self._build_ocr(config))

        # ---------------------------------------------------- Daten
        data = QHBoxLayout()
        data_label = QLabel(tr("Index und Einstellungen liegen in: <b>{path}</b>", path=paths.data_dir()))
        data_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        data_label.setWordWrap(True)
        data.addWidget(data_label, 1)
        open_data = QPushButton(tr("Öffnen"))
        open_data.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(paths.data_dir()))))
        data.addWidget(open_data)
        layout.addLayout(data)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        save = buttons.button(QDialogButtonBox.Save)
        save.setText(tr("Speichern und scannen") if first_run else tr("Speichern"))
        save.setObjectName("primary")
        buttons.button(QDialogButtonBox.Cancel).setText(tr("Abbrechen"))
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        button_row = QHBoxLayout()
        button_row.setContentsMargins(16, 0, 16, 0)
        button_row.addWidget(buttons)
        outer.addLayout(button_row)

        # Wunschgröße = gesamter Inhalt, aber nie größer als der Bildschirm
        hint = body.sizeHint()
        self.setMinimumSize(min(560, hint.width()), 320)
        theme.fit_to_screen(self, max(700, hint.width() + 40), hint.height() + buttons.sizeHint().height() + 40)

    # ---------------------------------------------------- Texterkennung
    def _build_ocr(self, config: Config) -> QGroupBox:
        box = QGroupBox(tr("Texterkennung (OCR) für eingescannte PDFs"))
        ol = QVBoxLayout(box)
        backend = ocr.backend()
        langs = ocr.languages()
        self.ocr = QCheckBox(tr("Eingescannte Seiten ohne Textebene per Texterkennung lesen"))
        self.ocr.setChecked(config.ocr_enabled and bool(langs))
        self.ocr.setEnabled(bool(langs))
        ol.addWidget(self.ocr)
        self.ocr_langs = QListWidget()
        self.ocr_langs.setMaximumHeight(110)
        selected = set(ocr.resolve(config.ocr_languages))
        for lang in langs:
            item = QListWidgetItem(f"{tr(lang.name)}  ({lang.code})")
            item.setData(Qt.UserRole, lang.code)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if lang.code in selected else Qt.Unchecked)
            self.ocr_langs.addItem(item)
        self.ocr_langs.setEnabled(self.ocr.isChecked())
        self.ocr.toggled.connect(self.ocr_langs.setEnabled)
        if langs:
            ol.addWidget(QLabel(tr("Sprachen der Dokumente ({backend}) – mehrere möglich:", backend=tr(backend.name))))
            ol.addWidget(self.ocr_langs)
        else:
            missing = QLabel(
                tr("Keine Texterkennung verfügbar. ") + (
                    tr("In Windows ist keine Sprache mit Texterkennung installiert.") if IS_WINDOWS else
                    tr("Bitte Tesseract installieren, z. B. „sudo apt install tesseract-ocr tesseract-ocr-deu“, "
                       "und Kortan neu starten.")))
            missing.setWordWrap(True)
            ol.addWidget(missing)
        help_text = QLabel(tr(OCR_HELP_WINDOWS if IS_WINDOWS else OCR_HELP_LINUX))
        help_text.setProperty("class", "muted")
        help_text.setWordWrap(True)
        ol.addWidget(help_text)
        return box

    def _checked_ocr_languages(self) -> list[str]:
        return [self.ocr_langs.item(i).data(Qt.UserRole) for i in range(self.ocr_langs.count())
                if self.ocr_langs.item(i).checkState() == Qt.Checked]

    # ---------------------------------------------------- Orte bearbeiten
    def _add_root(self, path: str) -> None:
        path = norm(path)
        for i in range(self.roots.count()):
            if self.roots.item(i).data(Qt.UserRole).lower() == path.lower():
                return
        ok = drives.reachable(path)
        item = QListWidgetItem(("✓  " if ok else "⚠  ") + path + ("" if ok else tr("   (zurzeit nicht erreichbar)")))
        item.setData(Qt.UserRole, path)
        item.setToolTip(tr("Erreichbar") if ok else tr("Nicht erreichbar – der vorhandene Index bleibt erhalten."))
        self.roots.addItem(item)

    def _pick_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, tr("Ordner auswählen"), os.path.expanduser("~"))
        if folder:
            self._add_root(folder)

    def _fill_drive_menu(self, menu: QMenu) -> None:
        menu.clear()
        for drive in drives.list_drives():
            action = menu.addAction(drive.title)
            action.triggered.connect(lambda _=False, r=drive.root: self._add_root(r))
        if menu.isEmpty():
            menu.addAction(tr("Keine Laufwerke gefunden")).setEnabled(False)

    def _add_network(self) -> None:
        example = tr("\\\\server\\dokumente") if IS_WINDOWS else tr("/mnt/server oder /run/user/1000/gvfs/…")
        text, ok = QInputDialog.getText(self, tr("Netzwerkpfad"),
                                        tr("Pfad zur Freigabe bzw. zum eingehängten Netzlaufwerk, z. B. {example}:",
                                           example=example))
        if ok and text.strip():
            path = norm(text)
            if not path.startswith("\\\\") and not os.path.isabs(path):
                QMessageBox.warning(self, tr("Netzwerkpfad"), tr("Bitte einen vollständigen Pfad angeben, z. B. {example}.",
                                                                 example=example))
                return
            self._add_root(path)

    def _remove_selected(self) -> None:
        for item in self.roots.selectedItems():
            self.roots.takeItem(self.roots.row(item))

    def _accept(self) -> None:
        roots = [self.roots.item(i).data(Qt.UserRole) for i in range(self.roots.count())]
        extensions = [ext for ext, box in self.types.items() if box.isChecked()]
        if not roots:
            QMessageBox.information(self, "Kortan", tr("Bitte mindestens einen Ordner oder ein Laufwerk hinzufügen."))
            return
        if not extensions:
            QMessageBox.information(self, "Kortan", tr("Bitte mindestens einen Dateityp auswählen."))
            return
        self.config.roots = roots
        self.config.extensions = extensions
        self.config.scan_on_start = self.scan_on_start.isChecked()
        ocr_languages = self._checked_ocr_languages()
        if self.ocr.isChecked() and not ocr_languages:
            QMessageBox.information(self, "Kortan", tr("Bitte mindestens eine Sprache für die Texterkennung auswählen "
                                                       "oder die Texterkennung ausschalten."))
            return
        self.config.ocr_enabled = self.ocr.isChecked()
        if self.ocr_langs.count():
            self.config.ocr_languages = ocr_languages
        self.config.max_file_mb = self.max_mb.value()
        self.config.excludes = [e.strip() for e in self.excludes.text().split(",") if e.strip()]
        self.config.first_run_done = True
        self.config.ui_language = self.language.currentData()
        self.chosen_language = i18n.detect(self.config.ui_language)
        self.config.save()
        self.accept()
