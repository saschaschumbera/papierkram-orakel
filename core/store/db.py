"""SQLite-Datei je Wissensgebiet: Schema, Chunks schreiben, zählen und vollständig lesen.

Drei Tabellen mit gemeinsamer Row-ID: chunks (Klartext + Fundstelle), fts_chunks (FTS5/BM25)
und vec_chunks (sqlite-vec). Export, Backup oder Löschen = eine Datei kopieren oder entfernen.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

import sqlite_vec

from core.chunking import Chunk
from core.embeddings import EMBEDDING_DIM


@dataclass
class SearchResult:
    id: int
    source: str
    location: str
    text: str
    score: float


def row_to_result(row: sqlite3.Row, score: float) -> SearchResult:
    return SearchResult(row["id"], row["source"], row["location"], row["text"], score)


def connect(db_path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(db_path)
    con.enable_load_extension(True)
    sqlite_vec.load(con)
    con.enable_load_extension(False)
    con.row_factory = sqlite3.Row
    return con


def init_db(db_path: Path) -> None:
    con = connect(db_path)
    con.executescript(
        f"""
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY,
            source TEXT NOT NULL,
            location TEXT NOT NULL,
            chunk_index INTEGER NOT NULL,
            text TEXT NOT NULL
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS fts_chunks USING fts5(
            text
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS vec_chunks USING vec0(
            embedding float[{EMBEDDING_DIM}]
        );
        """
    )
    con.commit()
    con.close()


def reset_db(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()
    init_db(db_path)


def add_chunks(db_path: Path, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
    con = connect(db_path)
    cur = con.cursor()
    for chunk, vector in zip(chunks, embeddings):
        cur.execute(
            "INSERT INTO chunks (source, location, chunk_index, text) VALUES (?, ?, ?, ?)",
            (chunk.source, chunk.location, chunk.index, chunk.text),
        )
        row_id = cur.lastrowid
        cur.execute("INSERT INTO fts_chunks (rowid, text) VALUES (?, ?)", (row_id, chunk.text))
        cur.execute(
            "INSERT INTO vec_chunks (rowid, embedding) VALUES (?, ?)",
            (row_id, sqlite_vec.serialize_float32(vector)),
        )
    con.commit()
    con.close()


def count_chunks(db_path: Path) -> int:
    con = connect(db_path)
    n = con.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    con.close()
    return n


def all_chunks(db_path: Path) -> list[SearchResult]:
    """Alle Chunks in Dokumentreihenfolge -- fuer kleine Domains, bei denen
    das ganze Dokument statt einer Retrieval-Auswahl ans LLM geht."""
    con = connect(db_path)
    try:
        rows = con.execute(
            "SELECT id, source, location, text FROM chunks ORDER BY chunk_index"
        ).fetchall()
    finally:
        con.close()
    return [SearchResult(r["id"], r["source"], r["location"], r["text"], 0.0) for r in rows]


def total_chars(db_path: Path) -> int:
    """Gesamtlaenge des Domain-Texts -- entscheidet, ob die Domain komplett
    ins Kontextfenster passt."""
    con = connect(db_path)
    try:
        return con.execute("SELECT COALESCE(SUM(LENGTH(text)), 0) FROM chunks").fetchone()[0]
    finally:
        con.close()
