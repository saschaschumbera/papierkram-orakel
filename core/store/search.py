"""Suche in einem Wissensgebiet: Vektor-Suche (semantisch), BM25 (exakte Begriffe) und deren Fusion.

Beide Ranglisten werden per Reciprocal Rank Fusion zusammengeführt: rein rangbasiert, damit
Kosinus-Distanz und BM25-Score ohne Normalisierung vergleichbar werden.
"""

from __future__ import annotations

import sqlite3
from dataclasses import replace
from pathlib import Path

import sqlite_vec

from core.store.db import SearchResult, connect, row_to_result


def vector_search(con: sqlite3.Connection, query_vector: list[float], top_k: int) -> list[SearchResult]:
    rows = con.execute(
        """
        SELECT c.id, c.source, c.location, c.text, v.distance AS distance
        FROM vec_chunks v
        JOIN chunks c ON c.id = v.rowid
        WHERE v.embedding MATCH ? AND k = ?
        ORDER BY v.distance
        """,
        (sqlite_vec.serialize_float32(query_vector), top_k),
    ).fetchall()
    return [row_to_result(r, r["distance"]) for r in rows]


# Hochfrequente Frage-Wörter, die als OR-Token die seltenen Fachbegriffe
# in der BM25-Bewertung nur verwässern.
_FTS_STOPWORDS = {
    "der",
    "die",
    "das",
    "dem",
    "den",
    "des",
    "ein",
    "eine",
    "einen",
    "einem",
    "einer",
    "und",
    "oder",
    "aber",
    "ist",
    "sind",
    "war",
    "waren",
    "wird",
    "werden",
    "wurde",
    "hat",
    "haben",
    "habe",
    "kann",
    "muss",
    "soll",
    "will",
    "wie",
    "was",
    "wer",
    "wo",
    "wann",
    "warum",
    "welche",
    "welcher",
    "welches",
    "viel",
    "viele",
    "pro",
    "je",
    "für",
    "von",
    "mit",
    "auf",
    "in",
    "im",
    "an",
    "am",
    "zu",
    "zum",
    "zur",
    "bei",
    "aus",
    "nach",
    "über",
    "unter",
    "vor",
    "ich",
    "du",
    "er",
    "sie",
    "es",
    "wir",
    "man",
    "mein",
    "meine",
    "meinen",
    "sich",
    "nicht",
    "auch",
    "noch",
    "nur",
    "denn",
    "dann",
}


def fts_query(text: str) -> str:
    tokens = [t for t in text.lower().replace('"', " ").split() if t]
    if not tokens:
        return '""'
    kept = [t for t in tokens if t not in _FTS_STOPWORDS] or tokens
    return " OR ".join(f'"{t}"' for t in kept)


def fts_search(con: sqlite3.Connection, query_text: str, top_k: int) -> list[SearchResult]:
    rows = con.execute(
        """
        SELECT c.id, c.source, c.location, c.text, bm25(fts_chunks) AS rank
        FROM fts_chunks
        JOIN chunks c ON c.id = fts_chunks.rowid
        WHERE fts_chunks MATCH ?
        ORDER BY rank
        LIMIT ?
        """,
        (fts_query(query_text), top_k),
    ).fetchall()
    return [row_to_result(r, r["rank"]) for r in rows]


def hybrid_search(
    db_path: Path,
    query_text: str,
    query_vector: list[float],
    top_k_vector: int,
    top_k_fts: int,
    top_k_final: int,
    rrf_k: int = 60,
) -> list[SearchResult]:
    """Reciprocal Rank Fusion of vector + lexical search:
    score(doc) = sum over both rankings of 1 / (rrf_k + rank)."""
    con = connect(db_path)
    try:
        vec_hits = vector_search(con, query_vector, top_k_vector)
        fts_hits = fts_search(con, query_text, top_k_fts)
    finally:
        con.close()

    return reciprocal_rank_fusion([vec_hits, fts_hits], rrf_k)[:top_k_final]


def reciprocal_rank_fusion(rankings: list[list[SearchResult]], rrf_k: int = 60) -> list[SearchResult]:
    """Ranglisten verschmelzen: score(chunk) = Summe über alle Listen von 1 / (rrf_k + Rang).
    Ein Chunk, der in mehreren Listen weit vorn liegt, gewinnt; der Score ist der Fusionswert."""
    fused_scores: dict[int, float] = {}
    lookup: dict[int, SearchResult] = {}
    for ranking in rankings:
        for rank, hit in enumerate(ranking, start=1):
            fused_scores[hit.id] = fused_scores.get(hit.id, 0.0) + 1.0 / (rrf_k + rank)
            lookup[hit.id] = hit
    ranked_ids = sorted(fused_scores, key=lambda i: fused_scores[i], reverse=True)
    return [replace(lookup[i], score=fused_scores[i]) for i in ranked_ids]
