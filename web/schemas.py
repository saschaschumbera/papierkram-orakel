"""Datenmodelle der Web-API: was Anfragen enthalten und Antworten zurückgeben."""

from __future__ import annotations

from pydantic import BaseModel


class ChatRequest(BaseModel):
    domain: str
    question: str
    model: str | None = None


class SourceOut(BaseModel):
    source: str
    location: str
    excerpt: str
    ref: int | None = None
    verified: bool | None = None


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceOut]
    model: str
    retrieval: str
    context_tokens: int
    cached_tokens: int
    output_tokens: int


class CreateDomainRequest(BaseModel):
    display_name: str
    emoji: str = "📄"
    description: str = ""
    persona: str | None = None


class IngestRequest(BaseModel):
    domain: str


class ModelRequest(BaseModel):
    model: str
