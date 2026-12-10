"""Liste aller Dateien, die nicht durchsucht werden können (z. B. passwortgeschützt)."""
from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout,
)

from kortan.extract import STATUS_LABELS
from kortan.ui.actions import open_file, show_in_folder


class ProblemsDialog(QDialog):
    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nicht durchsuchbare Dateien")
        self.resize(980, 520)
        self.rows = store.problem_files()

        layout = QVBoxLayout(self)
        info = QLabel(
            "Diese Dateien hat Kortan gefunden, kann ihren Inhalt aber nicht durchsuchen – zum Beispiel, weil sie "
            "mit einem Passwort geschützt oder beschädigt sind. Sie werden beim nächsten Scan erneut geprüft, "
            "sobald sie sich ändern."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        top = QHBoxLayout()
        top.addWidget(QLabel("Anzeigen:"))
        self.filter = QComboBox()
        self.filter.addItem(f"Alle ({len(self.rows)})", None)
        for status, label in STATUS_LABELS.items():
            count = sum(1 for r in self.rows if r.status == status)
            if count:
                self.filter.addItem(f"{label} ({count})", status)
        self.filter.currentIndexChanged.connect(self._fill)
        top.addWidget(self.filter)
        top.addStretch()
        layout.addLayout(top)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Datei", "Status", "Grund", "Ordner"])
        self.table.verticalHeader().hide()
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(0, 250)
        self.table.setColumnWidth(1, 220)
        self.table.setColumnWidth(2, 290)
        self.table.cellDoubleClicked.connect(lambda r, _c: show_in_folder(self._path(r)))
        layout.addWidget(self.table)

        buttons = QHBoxLayout()
        open_btn = QPushButton("Datei öffnen")
        open_btn.clicked.connect(lambda: self._with_selection(open_file))
        folder_btn = QPushButton("Im Ordner zeigen")
        folder_btn.clicked.connect(lambda: self._with_selection(show_in_folder))
        close = QPushButton("Schließen")
        close.clicked.connect(self.accept)
        buttons.addWidget(open_btn)
        buttons.addWidget(folder_btn)
        buttons.addStretch()
        buttons.addWidget(close)
        layout.addLayout(buttons)
        self._fill()

    def _fill(self) -> None:
        status = self.filter.currentData()
        rows = [r for r in self.rows if status is None or r.status == status]
        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            name = QTableWidgetItem(os.path.basename(r.path))
            name.setData(Qt.UserRole, r.path)
            name.setToolTip(r.path)
            self.table.setItem(i, 0, name)
            self.table.setItem(i, 1, QTableWidgetItem(STATUS_LABELS.get(r.status, r.status)))
            reason = QTableWidgetItem(r.message)
            reason.setToolTip(f"{r.message}\n{r.path}")
            self.table.setItem(i, 2, reason)
            folder = QTableWidgetItem(os.path.dirname(r.path))
            folder.setToolTip(r.path)
            self.table.setItem(i, 3, folder)

    def _path(self, row: int) -> str:
        return self.table.item(row, 0).data(Qt.UserRole)

    def _with_selection(self, fn) -> None:
        row = self.table.currentRow()
        if row >= 0:
            fn(self._path(row))
