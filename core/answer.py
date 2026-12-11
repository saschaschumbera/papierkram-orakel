"""Eine Frage beantworten: ganzes Wissensgebiet ins Kontextfenster oder Hybrid-Suche → Reranking → LLM.

Passt der gesamte Domain-Text in domain.full_context_max_chars, wird gar nicht gesucht und alles geht
ans LLM. Das ist bei kleinen bis mittleren Beständen strikt besser als eine Retrieval-Auswahl --
besonders bei "wie viele ..."- / "liste alle ..."-Fragen, die über einen ganzen Abschnitt
zusammenzählen müssen.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.citations import verify
from core.config import DomainConfig
from core.embeddings import embed_query
from core.embeddings import rerank as rerank_fn
from core.llm import LlmResult, generate_answer
from core.store import SearchResult, all_chunks, count_chunks, hybrid_search, total_chars


@dataclass
class Source:
    source: str
    location: str
    excerpt: str
    ref: int | None = None  # Nummer der Aussage im Antworttext ([1], [2] ...)
    verified: bool | None = None  # Zitat wörtlich im Ausschnitt gefunden? None = kein Zitat geliefert


@dataclass
class Answer:
    text: str
    sources: list[Source]
    model: str
    retrieval: str  # "ganzes-dokument" | "hybrid-suche"
    context_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0


def _cited(llm: LlmResult, chunks: list[SearchResult], fallback: list[Source]) -> tuple[str, list[Source]]:
    """Zitate des Modells gegen die gesendeten Ausschnitte prüfen. Belegte Aussagen bekommen Datei und
    Seite des Fundorts; ohne Zitate bleibt es bei den bisherigen Quellen (Dateien bzw. Top-Treffer)."""
    text, citations = verify(llm.text, chunks)
    if not citations:
        return text, fallback
    return text, [Source(c.source, c.location, c.quote, c.ref, c.verified) for c in citations]


def _answer(llm: LlmResult, sources: list[Source], model: str, retrieval: str) -> Answer:
    return Answer(
        text=llm.text,
        sources=sources,
        model=model,
        retrieval=retrieval,
        context_tokens=llm.context_tokens,
        cached_tokens=llm.cached_tokens,
        output_tokens=llm.output_tokens,
    )


def answer_question(domain: DomainConfig, question: str, model: str | None = None) -> Answer:
    n = count_chunks(domain.db_path) if domain.db_path.exists() else 0
    if n == 0:
        raise RuntimeError(
            f"Domain '{domain.slug}' wurde noch nicht indexiert. Führe zuerst 'python cli.py ingest {domain.slug}' aus."
        )

    used_model = model or domain.llm_model

    budget = domain.full_context_max_chars
    if budget and total_chars(domain.db_path) <= budget:
        chunks = all_chunks(domain.db_path)
        llm = generate_answer(domain, question, chunks, model=used_model)
        # Quellen sind hier die beteiligten Dateien, nicht alle Chunks.
        files = list(dict.fromkeys(c.source for c in chunks))
        llm.text, sources = _cited(llm, chunks, [Source(f, "gesamtes Dokument", "") for f in files])
        return _answer(llm, sources, used_model, "ganzes-dokument")

    # Domain zu groß fürs Kontextfenster -> Hybrid-Suche
    query_vector = embed_query(question)
    pool_size = domain.top_k_vector + domain.top_k_fts if domain.rerank else domain.top_k_final
    candidates = hybrid_search(
        domain.db_path,
        question,
        query_vector,
        top_k_vector=domain.top_k_vector,
        top_k_fts=domain.top_k_fts,
        top_k_final=pool_size,
    )

    if domain.rerank and candidates:
        scores = rerank_fn(question, [c.text for c in candidates])
        candidates = [c for _, c in sorted(zip(scores, candidates, strict=True), key=lambda p: p[0], reverse=True)]

    final = candidates[: domain.top_k_final]
    llm = generate_answer(domain, question, final, model=used_model)
    llm.text, sources = _cited(llm, final, [Source(c.source, c.location, c.text[:220]) for c in final])
    return _answer(llm, sources, used_model, "hybrid-suche")
