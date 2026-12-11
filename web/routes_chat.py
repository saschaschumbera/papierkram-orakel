"""Routen für Status (was läuft lokal, was in der Cloud) und das Beantworten von Fragen."""

from __future__ import annotations

import subprocess

from fastapi import APIRouter, HTTPException

from core.answer import answer_question
from core.embeddings import EMBEDDING_MODEL_NAME, RERANKER_MODEL_NAME
from core.llm import AVAILABLE_MODELS
from web.common import load_or_404
from web.schemas import ChatRequest, ChatResponse, SourceOut

router = APIRouter(prefix="/api")


def _claude_cli_version() -> tuple[bool, str | None]:
    try:
        proc = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=10)
    except (FileNotFoundError, subprocess.SubprocessError, OSError):
        return False, None
    return proc.returncode == 0, (proc.stdout or proc.stderr).strip() or None


@router.get("/status")
def status() -> dict:
    """Woher kommt was: Suche/Ranking laufen lokal, die Antwort immer über
    die claude-CLI (Cloud, bestehende Subscription)."""
    claude_ok, claude_version = _claude_cli_version()
    return {
        "retrieval": {
            "location": "lokal",
            "embedding_model": EMBEDDING_MODEL_NAME,
            "reranker_model": RERANKER_MODEL_NAME,
        },
        "answer": {
            "backend": "claude-cli",
            "location": "Cloud (Claude-Subscription)",
            "available": claude_ok,
            "version": claude_version,
        },
        "models": AVAILABLE_MODELS,
    }


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    domain = load_or_404(req.domain)
    if req.model is not None and req.model not in AVAILABLE_MODELS:
        raise HTTPException(status_code=400, detail=f"Unbekanntes Modell '{req.model}'.")
    try:
        result = answer_question(domain, req.question, model=req.model)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return ChatResponse(
        answer=result.text,
        model=result.model,
        retrieval=result.retrieval,
        context_tokens=result.context_tokens,
        cached_tokens=result.cached_tokens,
        output_tokens=result.output_tokens,
        sources=[
            SourceOut(source=s.source, location=s.location, excerpt=s.excerpt, ref=s.ref, verified=s.verified)
            for s in result.sources
        ],
    )
