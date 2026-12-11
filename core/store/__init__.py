"""Hybrid-Store je Wissensgebiet: SQLite mit Vektor-Index (sqlite-vec) und Volltextindex (FTS5).

  db      Schema, Chunks schreiben, zählen und vollständig lesen
  search  Vektor-Suche, BM25 und Reciprocal Rank Fusion
"""
from core.store.db import SearchResult, add_chunks, all_chunks, count_chunks, init_db, reset_db, total_chars
from core.store.search import fts_query, fts_search, hybrid_search, reciprocal_rank_fusion, vector_search

__all__ = [
    "SearchResult",
    "add_chunks",
    "all_chunks",
    "count_chunks",
    "fts_query",
    "fts_search",
    "hybrid_search",
    "init_db",
    "reciprocal_rank_fusion",
    "reset_db",
    "total_chars",
    "vector_search",
]
