"""Domain configuration: each domain is a self-contained plug-in.

A domain is just a folder under domains/<slug>/ with:
  - domain.yaml   (this file's schema)
  - raw/          (source documents: .pdf, .md, .txt)

No core code needs to change to add a new domain.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

DOMAINS_DIR = Path(__file__).resolve().parent.parent / "domains"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

DEFAULT_PERSONA = (
    "Du bist ein hilfreicher Assistent, der ausschließlich auf Basis der "
    "bereitgestellten Quellenausschnitte antwortet und jede Aussage mit der "
    "Quelle belegt."
)


@dataclass
class DomainConfig:
    slug: str
    display_name: str
    emoji: str = "📄"
    description: str = ""
    persona: str = DEFAULT_PERSONA
    chunk_size: int = 800
    chunk_overlap: int = 80
    top_k_vector: int = 15
    top_k_fts: int = 15
    top_k_final: int = 12
    rerank: bool = True
    llm_model: str = "haiku"
    # Passt der gesamte Domain-Text in dieses Zeichen-Budget (~4 Zeichen/Token,
    # 500k ~= 125k Token, viel Reserve unter Claudes 200k), geht er komplett
    # ans LLM statt durch die Suche. Deckt praktisch jede private
    # Dokumentensammlung ab. 0 = immer Hybrid-Suche.
    full_context_max_chars: int = 500_000

    @property
    def raw_dir(self) -> Path:
        return DOMAINS_DIR / self.slug / "raw"

    @property
    def db_path(self) -> Path:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        return DATA_DIR / f"{self.slug}.db"


def load_domain(slug: str) -> DomainConfig:
    path = DOMAINS_DIR / slug / "domain.yaml"
    if not path.exists():
        raise FileNotFoundError(
            f"Domain '{slug}' hat keine domain.yaml unter {path}"
        )
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return DomainConfig(slug=slug, **raw)


def discover_domains() -> list[DomainConfig]:
    if not DOMAINS_DIR.exists():
        return []
    domains = []
    for entry in sorted(DOMAINS_DIR.iterdir()):
        if (entry / "domain.yaml").exists():
            domains.append(load_domain(entry.name))
    return domains
