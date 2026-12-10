"""Texterkennung (OCR) über die in Windows 10/11 eingebaute OCR-Engine.

Vorteile: komplett offline, keine zusätzlichen Programme, gute Qualität für
die Sprachen, die in Windows installiert sind (bei deutschem Windows Deutsch).
Ist keine OCR-Sprache vorhanden, meldet ``available()`` False und Kortan
markiert reine Bild-PDFs als „Nicht durchsuchbar (keine Texterkennung)“.
"""
from __future__ import annotations

import asyncio
import logging
import threading

log = logging.getLogger(__name__)

_lock = threading.Lock()
_engine = None
_checked = False
MAX_DIM = 4000  # Pixel; Windows erlaubt bis 10000, mehr bringt kaum Qualität


def _create_engine():
    from winrt.windows.globalization import Language
    from winrt.windows.media.ocr import OcrEngine

    engine = OcrEngine.try_create_from_user_profile_languages()
    if engine is None:
        langs = list(OcrEngine.available_recognizer_languages)
        preferred = [l for l in langs if l.language_tag.lower().startswith("de")] or langs
        if preferred:
            engine = OcrEngine.try_create_from_language(Language(preferred[0].language_tag))
    return engine


def _get_engine():
    global _engine, _checked
    with _lock:
        if not _checked:
            _checked = True
            try:
                _engine = _create_engine()
                if _engine is not None:
                    log.info("OCR-Sprache: %s", _engine.recognizer_language.language_tag)
                else:
                    log.warning("Keine Windows-OCR-Sprache installiert")
            except Exception:  # noqa: BLE001 - z. B. Windows ohne OCR-Komponente
                log.exception("Windows-OCR nicht verfügbar")
                _engine = None
        return _engine


def available() -> bool:
    return _get_engine() is not None


def language() -> str | None:
    engine = _get_engine()
    return engine.recognizer_language.language_tag if engine else None


async def _recognize(engine, image) -> str:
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


def recognize(image) -> str:
    """Erkennt Text in einem PIL-Bild. Gibt '' zurück, wenn OCR fehlt."""
    engine = _get_engine()
    if engine is None:
        return ""
    if max(image.size) > MAX_DIM:
        image = image.copy()
        image.thumbnail((MAX_DIM, MAX_DIM))
    return asyncio.run(_recognize(engine, image))
