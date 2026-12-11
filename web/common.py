"""Gemeinsame Hilfen der Routen: Wissensgebiet laden oder 404, Wissensgebiet für die Oberfläche beschreiben."""

from __future__ import annotations

from fastapi import HTTPException

from core.config import DomainConfig, load_domain
from core.store import count_chunks


def load_or_404(slug: str) -> DomainConfig:
    try:
        return load_domain(slug)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def indexed_chunks(domain: DomainConfig) -> int:
    return count_chunks(domain.db_path) if domain.db_path.exists() else 0


def domain_info(domain: DomainConfig) -> dict:
    return {
        "slug": domain.slug,
        "display_name": domain.display_name,
        "emoji": domain.emoji,
        "description": domain.description,
        "llm_model": domain.llm_model,
        "chunks": indexed_chunks(domain),
    }
