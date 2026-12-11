"""Dokumente in Abschnitte (Fundstelle, Text) zerlegen -- lokal, mit OCR-Fallback für Scans und Fotos.

  parsers  ein Parser je Dateityp und die Registry PARSERS
  ocr      Tesseract-OCR und HEIC-Unterstützung
"""
from core.parsing.parsers import PARSERS, Section, parse_document, parse_markdown, parse_txt

__all__ = ["PARSERS", "Section", "parse_document", "parse_markdown", "parse_txt"]
