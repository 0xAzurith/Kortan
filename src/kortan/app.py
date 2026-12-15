"""Programmstart."""
from __future__ import annotations

import logging
import logging.handlers
import os
import sys


def _setup_logging() -> None:
    from kortan import paths

    log_dir = paths.data_dir() / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(
        log_dir / "kortan.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)
    if not getattr(sys, "frozen", False):
        root.addHandler(logging.StreamHandler())
    for noisy in ("lance", "lancedb", "pyarrow"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def selftest(folder: str, report_file: str) -> int:
    """Prüft die gepackte Version ohne Oberfläche: Scan + Suche in einem
    Wegwerf-Datenordner. Aufruf: Kortan.exe --selbsttest <Ordner> <Bericht.json>"""
    import json
    import tempfile
    import traceback

    os.environ["KORTAN_DATA"] = tempfile.mkdtemp(prefix="kortan-selbsttest-")
    result: dict = {"ok": False}
    try:
        from kortan import embedder, ocr
        from kortan.config import Config
        from kortan.indexer import Indexer
        from kortan.search import Searcher
        from kortan.store import Store

        store = Store()
        report = Indexer(store, Config(roots=[folder]), embedder.shared).scan()
        hits = Searcher(store, embedder.shared).search("Wann kann ich das Büro kündigen?")
        result = {
            "ok": True,
            "ocr_backend": ocr.backend().name if ocr.available() else None,
            "ocr_languages": ocr.resolve([]),
            "indexed": report.indexed,
            "stats": store.stats(),
            "problems": {os.path.basename(f.path): f.status for f in store.problem_files()},
            "top": [(h.name, h.location) for h in hits[:3]],
        }
    except Exception:  # noqa: BLE001
        result["error"] = traceback.format_exc()
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return 0 if result["ok"] else 1


def main() -> int:
    # Komplett offline: keine Telemetrie oder Modell-Downloads durch Bibliotheken
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("LANCE_LOG", "error")
    if len(sys.argv) == 4 and sys.argv[1] == "--selbsttest":
        return selftest(sys.argv[2], sys.argv[3])

    from PySide6.QtCore import QLockFile
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication, QMessageBox

    from kortan import APP_NAME, __version__, embedder, paths
    from kortan.config import Config

    _setup_logging()
    logging.getLogger(__name__).info("Kortan %s startet, Daten: %s", __version__, paths.data_dir())

    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Kortan.Desktop")

    # Hohe Anzeigeskalierung (125/150/175 %): Qt arbeitet "Per-Monitor DPI aware"
    # und skaliert exakt mit dem Faktor, statt auf 100 %/200 % zu runden.
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication

    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setDesktopFileName("kortan")  # Linux: verknüpft das Fenster mit kortan.desktop (Symbol)
    app.setWindowIcon(QIcon(str(paths.asset("kortan.ico" if sys.platform == "win32" else "kortan.png"))))

    from kortan import i18n
    from kortan.ui import theme

    config = Config.load()
    i18n.set_language(i18n.detect(config.ui_language))
    theme.install_qt_translation(app)
    theme.apply(app)
    screen = app.primaryScreen()
    if screen is not None:
        area = screen.availableGeometry()
        logging.getLogger(__name__).info("Bildschirm: Skalierung %.0f %%, nutzbar %dx%d", screen.devicePixelRatio() * 100,
                                         area.width(), area.height())

    lock = QLockFile(str(paths.data_dir() / "kortan.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(200):
        QMessageBox.information(None, APP_NAME, i18n.tr("Kortan läuft bereits."))
        return 0

    from kortan.store import Store
    from kortan.ui.main_window import MainWindow

    try:
        store = Store()
    except Exception as exc:  # noqa: BLE001
        logging.getLogger(__name__).exception("Index konnte nicht geöffnet werden")
        QMessageBox.critical(None, APP_NAME, i18n.tr("Der Suchindex in {path} konnte nicht geöffnet werden:\n{error}",
                                                     path=paths.data_dir(), error=exc))
        return 1

    window = MainWindow(config, store, embedder.shared)
    window.show()
    from PySide6.QtCore import QTimer

    if "--oberflaechentest" in sys.argv:
        # Für automatische Tests: Fenster öffnen, kurz laufen lassen, beenden.
        # Rückgabe 0 heißt: Qt, Plattform-Plugin und Fenster funktionieren.
        logging.getLogger(__name__).info("Oberflächentest, Plattform: %s, Sprache: %s", app.platformName(), i18n.language())
        QTimer.singleShot(3000, app.quit)
    else:
        QTimer.singleShot(150, window.startup)
    code = app.exec()
    lock.unlock()
    return code


if __name__ == "__main__":
    sys.exit(main())
