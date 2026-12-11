"""Lokale OCR (Tesseract) für Scans und Fotos; HEIC-Unterstützung für Handyfotos.

Fehlt Tesseract, liefert OCR leeren Text statt abzubrechen: Alles andere funktioniert weiter.
"""

from __future__ import annotations

from typing import Any

import pymupdf

OCR_DPI = 300
OCR_LANGUAGES = "deu+eng"

_HEIF_REGISTERED = False


def register_heif() -> None:
    global _HEIF_REGISTERED
    if not _HEIF_REGISTERED:
        try:
            import pillow_heif

            pillow_heif.register_heif_opener()
        except ImportError:
            pass
        _HEIF_REGISTERED = True


def ocr_image(image) -> str:
    try:
        import pytesseract
    except ImportError:
        return ""
    try:
        return pytesseract.image_to_string(image, lang=OCR_LANGUAGES).strip()
    except pytesseract.TesseractNotFoundError:
        return ""


def ocr_page(page: Any) -> str:  # pymupdf.Page -- in dieser pymupdf-Version für mypy kein gültiger Typ
    try:
        from PIL import Image
    except ImportError:
        return ""

    zoom = OCR_DPI / 72
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
    image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    return ocr_image(image)
