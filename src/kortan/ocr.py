"""Texterkennung (OCR) für eingescannte PDFs – offline, mehrsprachig.

Zwei Backends hinter einer gemeinsamen Schnittstelle:

* **Windows**: die in Windows 10/11 eingebaute OCR (``Windows.Media.Ocr``).
  Nutzbar sind alle Sprachen, deren OCR-Paket in Windows installiert ist
  (Einstellungen → Zeit und Sprache → Sprache). Je Sprache gibt es eine eigene
  Engine; sind mehrere Sprachen gewählt, wird jede Seite mit jeder Sprache
  erkannt und das beste Ergebnis genommen.
* **Tesseract** (Linux, und unter Windows, falls dort keine Windows-OCR
  verfügbar ist, aber tesseract installiert ist): ruft das Programm
  ``tesseract`` auf. Mehrere Sprachen erkennt Tesseract in einem Durchgang
  (``-l deu+eng``). Sprachpakete z. B. ``sudo apt install tesseract-ocr-deu``.

Die gewählten Sprachen kommen aus den Einstellungen (``Config.ocr_languages``).
Eine leere Liste bedeutet „automatisch“: Systemsprache plus Englisch.
"""
from __future__ import annotations

import asyncio
import locale
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from dataclasses import dataclass

log = logging.getLogger(__name__)

MAX_DIM = 4000  # Pixel; mehr bringt kaum Qualität

# Tesseract-Sprachcodes -> Anzeigename (Auswahl; unbekannte Codes erscheinen roh)
TESSERACT_NAMES = {
    "deu": "Deutsch", "eng": "Englisch", "fra": "Französisch", "ita": "Italienisch", "spa": "Spanisch",
    "nld": "Niederländisch", "pol": "Polnisch", "por": "Portugiesisch", "ces": "Tschechisch",
    "dan": "Dänisch", "swe": "Schwedisch", "nor": "Norwegisch", "fin": "Finnisch", "tur": "Türkisch",
    "rus": "Russisch", "ukr": "Ukrainisch", "hun": "Ungarisch", "ron": "Rumänisch", "hrv": "Kroatisch",
    "deu_frak": "Deutsch (Fraktur)", "deu_latf": "Deutsch (Fraktur)",
}
# ISO-639-1 (aus der Systemsprache) -> Tesseract-Code
ISO_TO_TESSERACT = {"de": "deu", "en": "eng", "fr": "fra", "it": "ita", "es": "spa", "nl": "nld", "pl": "pol",
                    "pt": "por", "cs": "ces", "da": "dan", "sv": "swe", "nb": "nor", "fi": "fin", "tr": "tur",
                    "ru": "rus", "uk": "ukr", "hu": "hun", "ro": "ron", "hr": "hrv"}


@dataclass(frozen=True)
class OcrLanguage:
    code: str  # Windows: BCP-47 wie "de-DE"; Tesseract: "deu"
    name: str


class Backend:
    name = ""

    def languages(self) -> list[OcrLanguage]:
        raise NotImplementedError

    def default_languages(self) -> list[str]:
        raise NotImplementedError

    def recognize(self, image, languages: list[str]) -> str:
        raise NotImplementedError


# ---------------------------------------------------------------- Windows

class WindowsBackend(Backend):
    name = "Windows-Texterkennung"

    def __init__(self):
        from winrt.windows.media.ocr import OcrEngine

        self._OcrEngine = OcrEngine
        self._engines: dict[str, object] = {}
        self._lock = threading.Lock()

    def languages(self) -> list[OcrLanguage]:
        return [OcrLanguage(l.language_tag, l.display_name) for l in self._OcrEngine.available_recognizer_languages]

    def default_languages(self) -> list[str]:
        available = [l.code for l in self.languages()]
        engine = self._OcrEngine.try_create_from_user_profile_languages()
        chosen = [engine.recognizer_language.language_tag] if engine else []
        chosen += [c for c in available if c.lower().startswith("en") and c not in chosen][:1]
        return chosen or available[:1]

    def _engine(self, code: str):
        with self._lock:
            if code not in self._engines:
                from winrt.windows.globalization import Language

                self._engines[code] = self._OcrEngine.try_create_from_language(Language(code))
            return self._engines[code]

    async def _run(self, engine, image) -> str:
        from winrt.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap
        from winrt.windows.storage.streams import DataWriter

        gray = image.convert("L")
        writer = DataWriter()
        writer.write_bytes(gray.tobytes())
        bitmap = SoftwareBitmap.create_copy_from_buffer(
            writer.detach_buffer(), BitmapPixelFormat.GRAY8, gray.width, gray.height
        )
        result = await engine.recognize_async(bitmap)
        return "\n".join(line.text for line in result.lines)

    def recognize(self, image, languages: list[str]) -> str:
        best, best_score = "", -1
        for code in languages:
            engine = self._engine(code)
            if engine is None:
                continue
            text = asyncio.run(self._run(engine, image))
            score = quality(text)
            if score > best_score:
                best, best_score = text, score
        return best


# ---------------------------------------------------------------- Tesseract

def _tesseract_cmd() -> str | None:
    found = shutil.which("tesseract")
    if found:
        return found
    if sys.platform == "win32":
        for base in (os.environ.get("ProgramFiles", ""), os.environ.get("LOCALAPPDATA", "") + r"\Programs"):
            candidate = os.path.join(base, "Tesseract-OCR", "tesseract.exe")
            if base and os.path.exists(candidate):
                return candidate
    return None


class TesseractBackend(Backend):
    name = "Tesseract OCR"

    def __init__(self, cmd: str):
        self.cmd = cmd
        self._languages: list[OcrLanguage] | None = None

    def _run(self, args: list[str], timeout: int = 180) -> subprocess.CompletedProcess:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        from kortan.paths import clean_subprocess_env

        env = clean_subprocess_env()
        env["OMP_THREAD_LIMIT"] = "1"  # Rechner beim Scannen bedienbar halten
        return subprocess.run([self.cmd, *args], capture_output=True, timeout=timeout, env=env,
                              creationflags=flags)

    def languages(self) -> list[OcrLanguage]:
        if self._languages is None:
            out = self._run(["--list-langs"], timeout=30)
            text = (out.stdout or out.stderr).decode("utf-8", "replace")
            codes = [l.strip() for l in text.splitlines()[1:] if l.strip() and l.strip() not in ("osd", "equ")]
            self._languages = [OcrLanguage(c, TESSERACT_NAMES.get(c, c)) for c in sorted(codes)]
        return self._languages

    def default_languages(self) -> list[str]:
        available = {l.code for l in self.languages()}
        system = (locale.getlocale()[0] or os.environ.get("LANG") or "en")[:2].lower()
        wanted = [ISO_TO_TESSERACT.get(system, "eng"), "eng"]
        chosen = [c for i, c in enumerate(wanted) if c in available and c not in wanted[:i]]
        return chosen or sorted(available)[:1]

    def recognize(self, image, languages: list[str]) -> str:
        fd, png = tempfile.mkstemp(suffix=".png", prefix="kortan-ocr-")
        os.close(fd)
        try:
            image.convert("L").save(png)
            args = [png, "stdout", "--psm", "3"]
            if languages:
                args += ["-l", "+".join(languages)]
            out = self._run(args)
            if out.returncode != 0:
                log.warning("tesseract: %s", out.stderr.decode("utf-8", "replace").strip()[:300])
            return out.stdout.decode("utf-8", "replace")
        finally:
            try:
                os.remove(png)
            except OSError:
                pass


# ---------------------------------------------------------------- Auswahl

_word = re.compile(r"\w{2,}", re.UNICODE)


def quality(text: str) -> int:
    """Grobe Güte eines OCR-Ergebnisses: Buchstaben in echten Wörtern."""
    return sum(len(w) for w in _word.findall(text) if not w.isdigit())


_backend: Backend | None = None
_checked = False
_lock = threading.Lock()


def backend() -> Backend | None:
    global _backend, _checked
    with _lock:
        if _checked:
            return _backend
        _checked = True
        candidates = []
        if sys.platform == "win32":
            candidates.append(lambda: WindowsBackend())
        cmd = _tesseract_cmd()
        if cmd:
            candidates.append(lambda: TesseractBackend(cmd))
        for make in candidates:
            try:
                b = make()
                if b.languages():
                    _backend = b
                    log.info("OCR: %s, Sprachen: %s", b.name, ", ".join(l.code for l in b.languages()))
                    break
            except Exception:  # noqa: BLE001 - Backend fehlt oder ist defekt
                log.warning("OCR-Backend nicht nutzbar", exc_info=True)
        if _backend is None:
            log.warning("Keine Texterkennung verfügbar")
        return _backend


def available() -> bool:
    return backend() is not None


def languages() -> list[OcrLanguage]:
    b = backend()
    return b.languages() if b else []


def resolve(selected: list[str] | None) -> list[str]:
    """Gewählte Sprachen, beschränkt auf die installierten; leer = automatisch."""
    b = backend()
    if b is None:
        return []
    available = {l.code for l in b.languages()}
    chosen = [c for c in (selected or []) if c in available]
    return chosen or b.default_languages()


def signature(enabled: bool, selected: list[str] | None) -> str:
    """Kennung der OCR-Einstellung; ändert sie sich, werden Scans neu erkannt."""
    b = backend()
    if not enabled or b is None:
        return "aus"
    return f"{b.name}:{'+'.join(sorted(resolve(selected)))}"


def recognize(image, selected: list[str] | None = None) -> str:
    """Erkennt Text in einem PIL-Bild. Gibt '' zurück, wenn keine OCR da ist."""
    b = backend()
    if b is None:
        return ""
    if max(image.size) > MAX_DIM:
        image = image.copy()
        image.thumbnail((MAX_DIM, MAX_DIM))
    return b.recognize(image, resolve(selected))
