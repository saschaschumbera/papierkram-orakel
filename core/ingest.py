"""Indexierung eines Wissensgebiets: Dateien parsen → in Chunks schneiden → lokal embedden → speichern."""
from __future__ import annotations

from core.chunking import chunk_document
from core.config import DomainConfig
from core.embeddings import embed_texts
from core.parsing import parse_document
from core.store import add_chunks, reset_db


def ingest_domain(domain: DomainConfig) -> int:
    reset_db(domain.db_path)
    raw_files = sorted(p for p in domain.raw_dir.glob("*") if p.is_file())
    if not raw_files:
        raise FileNotFoundError(
            f"Keine Dateien in {domain.raw_dir} - lege dort .pdf/.md/.txt Dateien ab."
        )

    chunks = []
    for path in raw_files:
        sections = parse_document(path)
        chunks.extend(
            chunk_document(path.name, sections, domain.chunk_size, domain.chunk_overlap)
        )

    if not chunks:
        raise ValueError(f"Keine extrahierbaren Inhalte in {domain.raw_dir}.")

    embeddings = embed_texts([c.text for c in chunks])
    add_chunks(domain.db_path, chunks, embeddings)
    return len(chunks)
