"""Routen für Wissensgebiete: auflisten, anlegen, löschen, Antwort-Modell umstellen."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from core.config import discover_domains
from core.domains import create_domain, delete_domain, set_domain_model
from core.llm import AVAILABLE_MODELS
from web.common import domain_info
from web.schemas import CreateDomainRequest, ModelRequest

router = APIRouter(prefix="/api/domains")


@router.get("")
def list_domains() -> list[dict]:
    return [domain_info(d) for d in discover_domains()]


@router.post("")
def create_domain_endpoint(req: CreateDomainRequest) -> dict:
    try:
        domain = create_domain(req.display_name, req.emoji, req.description, req.persona)
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return domain_info(domain)


@router.delete("/{slug}")
def delete_domain_endpoint(slug: str) -> dict:
    try:
        delete_domain(slug)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"deleted": slug}


@router.patch("/{slug}/model")
def set_model_endpoint(slug: str, req: ModelRequest) -> dict:
    if req.model not in AVAILABLE_MODELS:
        raise HTTPException(
            status_code=400,
            detail=f"Unbekanntes Modell '{req.model}'. Erlaubt: {', '.join(AVAILABLE_MODELS)}",
        )
    try:
        domain = set_domain_model(slug, req.model)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return domain_info(domain)
