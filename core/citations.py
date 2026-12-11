"""Quellenbelege prüfen: Das LLM liefert zu jeder Aussage ein wörtliches Zitat, der Code sucht es im Kontext.

Das Modell nummeriert seine Aussagen ([1], [2] ...) und hängt unter "ZITATE:" je Nummer den Wortlaut an,
auf den sie sich stützt. Belegt ist eine Aussage erst, wenn dieser Wortlaut tatsächlich in einem der
übergebenen Ausschnitte steht -- dann stammen Datei und Seite aus dem Fundort, nicht aus der Behauptung
des Modells. Ein Zitat, das sich nicht findet, wird als "nicht belegt" ausgewiesen statt stillschweigend
übernommen. So funktioniert es mit jedem Modell (auch über die claude-CLI) ohne eigene Citations-API.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from core.store import SearchResult

QUOTE_INSTRUCTION = (
    "Nummeriere jede belegte Aussage mit [1], [2] usw. direkt im Text. "
    "Schreibe ganz am Ende eine Zeile 'ZITATE:' und darunter je Nummer eine Zeile "
    '[n] "wörtliches Zitat" -- exakt aus dem Ausschnitt kopiert, ein bis zwei Sätze, nichts umformuliert. '
    "Lass Teile nur mit ... aus. Steht die Antwort nicht in den Ausschnitten, schreib das und gib keine Zitate an."
)

_BLOCK = re.compile(r"\n[ \t]*\**ZITATE:?\**[ \t]*\n(?P<lines>.*)\Z", re.DOTALL | re.IGNORECASE)
_LINE = re.compile(r"^\s*[-*]?\s*\[(\d+)\]\s*(.+?)\s*$")
_QUOTED = re.compile(r'^["„“”»«](.*)["“”«»]')  # gierig: bis zum letzten Anführungszeichen
_ELLIPSIS = re.compile(r"\s*(?:\[\s*(?:\.\.\.|…)\s*\]|\.\.\.|…)\s*")
_QUOTES = str.maketrans({c: '"' for c in "„“”«»‚‘’'"} | {"–": "-", "—": "-", "­": None, " ": " "})


@dataclass
class Citation:
    ref: int
    quote: str
    verified: bool
    source: str = ""
    location: str = ""


def _normalize(text: str) -> str:
    # Bindestriche zwischen Wortteilen fallen weg: Ob "Sekun-\nden" eine Silbentrennung oder "Hardware-\nDefekte"
    # ein Bindestrich-Wort am Zeilenende ist, lässt sich am Text nicht entscheiden -- so passen beide Schreibweisen.
    text = re.sub(r"(\w)-\s*(\w)", r"\1\2", text.translate(_QUOTES))
    return re.sub(r"\s+", " ", text).strip().lower()


def split_quotes(text: str) -> tuple[str, dict[int, str]]:
    """Antworttext und angehängten ZITATE-Block trennen. Ohne Block: Text unverändert, keine Zitate."""
    match = _BLOCK.search(text)
    if not match:
        return text.strip(), {}
    quotes: dict[int, str] = {}
    for line in match.group("lines").splitlines():
        if m := _LINE.match(line):
            raw = m.group(2).strip()
            # Nur der Wortlaut in Anführungszeichen zählt; angehängte Angaben wie "(datei.md, §6)" fallen weg.
            if quoted := _QUOTED.match(raw):
                raw = quoted.group(1)
            quotes.setdefault(int(m.group(1)), raw.strip().strip('"„“”»«').strip())
    return text[: match.start()].strip(), quotes


def _contains(haystack: str, quote: str) -> bool:
    """Alle Teile des Zitats (getrennt an Auslassungen) stehen in dieser Reihenfolge im Text."""
    pos = 0
    # Teile einzeln von Anführungszeichen befreien: Modelle schreiben auch '"A" ... "B"'.
    for part in filter(None, (_normalize(p).strip('" ') for p in _ELLIPSIS.split(quote))):
        found = haystack.find(part, pos)
        if found < 0:
            return False
        pos = found + len(part)
    return pos > 0


def locate(quote: str, chunks: list[SearchResult]) -> SearchResult | None:
    """Ausschnitt, der das Zitat enthält. Gesucht wird in Überschrift (location) und Text, so wie das Modell
    den Ausschnitt gesehen hat. Ein Zitat über eine Chunk-Grenze hinweg wird im zusammengesetzten Paar
    benachbarter Ausschnitte derselben Datei gesucht."""
    normalized = [_normalize(f"{c.location}\n{c.text}") for c in chunks]
    for chunk, text in zip(chunks, normalized, strict=True):
        if _contains(text, quote):
            return chunk
    for i in range(len(chunks) - 1):
        joined = f"{normalized[i]} {_normalize(chunks[i + 1].text)}"  # Überschrift nur vom ersten Teil
        if chunks[i].source == chunks[i + 1].source and _contains(joined, quote):
            return chunks[i]
    return None


def verify(text: str, chunks: list[SearchResult]) -> tuple[str, list[Citation]]:
    """Zitate aus der Antwort lösen und jedes gegen die Ausschnitte prüfen, die das Modell gesehen hat."""
    body, quotes = split_quotes(text)
    citations = []
    for ref, quote in sorted(quotes.items()):
        hit = locate(quote, chunks) if len(_normalize(quote)) >= 8 else None  # zu kurz = beliebig
        citations.append(Citation(ref, quote, hit is not None, hit.source if hit else "", hit.location if hit else ""))
    return body, citations
