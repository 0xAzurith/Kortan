"""Erstellt Screenshots mit Beispieldaten (für README und Webseite).

Nutzt einen eigenen Datenordner, fasst den echten Index also nicht an.
    .venv\\Scripts\\python.exe tools\\screenshots.py [dunkel|hell] [de|en]
Läuft unsichtbar (Qt-Plattform "offscreen"), es erscheint kein Fenster.
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

# Neutraler Pfad, damit kein Benutzername in den Bildern auftaucht.
work = Path(os.environ.get("KORTAN_SHOT_DIR", "D:/Beispiel"))
if work.exists():
    shutil.rmtree(work)
os.environ["KORTAN_DATA"] = str(work / "Kortan-Daten")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_SCALE_FACTOR", "1.5")
if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

import beispiele_erzeugen  # noqa: E402
from PySide6.QtCore import QEventLoop, Qt, QTimer  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from kortan import embedder, i18n  # noqa: E402
from kortan.config import Config  # noqa: E402
from kortan.indexer import Indexer  # noqa: E402
from kortan.store import Store  # noqa: E402

OUT = ROOT / "assets" / "screenshots"


def wait(ms: int) -> None:
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def main() -> None:
    scheme = sys.argv[1] if len(sys.argv) > 1 else "dunkel"
    app = QApplication(sys.argv)
    app.styleHints().setColorScheme(Qt.ColorScheme.Light if scheme == "hell" else Qt.ColorScheme.Dark)
    from kortan.ui import theme
    from kortan.ui.main_window import MainWindow
    from kortan.ui.problems_dialog import ProblemsDialog
    from kortan.ui.settings_dialog import SettingsDialog

    lang = i18n.set_language(sys.argv[2] if len(sys.argv) > 2 else "de")
    theme.apply(app)
    docs = beispiele_erzeugen.build(work / "Dokumente")
    cfg = Config(roots=[str(docs)], first_run_done=True, ui_language=lang)
    cfg.save()
    store = Store()
    Indexer(store, cfg, embedder.shared).scan()

    suffix = ("" if scheme == "dunkel" else "-hell") + ("" if lang == "de" else f"-{lang}")
    win = MainWindow(cfg, store, embedder.shared)
    win.resize(1100, 720)
    win.show()
    wait(300)
    win.grab().save(str(OUT / f"start{suffix}.png"))

    win.search.setText("Wann kann ich das Büro kündigen?" if lang == "de" else "When can I cancel the office lease?")
    win.run_search()
    for _ in range(50):
        wait(100)
        if win.results.count():
            break
    wait(300)
    win.grab().save(str(OUT / f"suche{suffix}.png"))

    dlg = ProblemsDialog(store, win)
    dlg.resize(980, 420)
    dlg.show()
    wait(300)
    dlg.grab().save(str(OUT / f"geschuetzt{suffix}.png"))
    dlg.close()

    s = SettingsDialog(cfg, first_run=True, parent=win)
    s.resize(760, 900)
    s.show()
    wait(300)
    s.grab().save(str(OUT / f"einrichtung{suffix}.png"))
    s.close()
    win.close()
    del win, store
    import gc

    gc.collect()
    shutil.rmtree(work, ignore_errors=True)
    print("Screenshots in", OUT)


if __name__ == "__main__":
    main()
