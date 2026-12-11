"""Wissensgebiete verwalten: anlegen, löschen, Antwort-Modell umstellen.

Pfade werden bei jedem Aufruf aus core.config gelesen, nicht beim Import kopiert --
so lassen sie sich zentral umstellen (z. B. auf ein Testverzeichnis).
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import yaml

from core import config
from core.config import DomainConfig


_UMLAUTE = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}


def slugify(name: str) -> str:
    text = name.strip().lower()
    for umlaut, replacement in _UMLAUTE.items():
        text = text.replace(umlaut, replacement)
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    return text or "domain"


def create_domain(
    display_name: str,
    emoji: str = "📄",
    description: str = "",
    persona: str | None = None,
    slug: str | None = None,
) -> DomainConfig:
    slug = slugify(slug or display_name)
    folder = config.DOMAINS_DIR / slug
    if (folder / "domain.yaml").exists():
        raise FileExistsError(f"Domain '{slug}' existiert bereits.")

    (folder / "raw").mkdir(parents=True, exist_ok=True)
    data: dict = {"display_name": display_name, "emoji": emoji, "description": description}
    if persona:
        data["persona"] = persona
    (folder / "domain.yaml").write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    return config.load_domain(slug)


_SLUG_RE = re.compile(r"^[a-z0-9_]+$")


def domain_dir(slug: str) -> Path:
    """Slug validieren (kein Path-Traversal aus URL-Parametern) und Ordner liefern."""
    if not _SLUG_RE.match(slug):
        raise ValueError(f"Ungültiger Domain-Name: {slug!r}")
    return config.DOMAINS_DIR / slug


def delete_domain(slug: str) -> None:
    folder = domain_dir(slug)
    if not (folder / "domain.yaml").exists():
        raise FileNotFoundError(f"Domain '{slug}' existiert nicht.")
    shutil.rmtree(folder)
    db = config.DATA_DIR / f"{slug}.db"
    if db.exists():
        db.unlink()


def set_domain_model(slug: str, model: str) -> DomainConfig:
    path = domain_dir(slug) / "domain.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Domain '{slug}' existiert nicht.")
    # Nur die eine Zeile ersetzen, statt die YAML durch safe_dump zu jagen --
    # das wuerde Blockskalar-Personas und Kommentare zerschiessen.
    text = path.read_text(encoding="utf-8")
    line = f"llm_model: {model}"
    if re.search(r"(?m)^llm_model:.*$", text):
        text = re.sub(r"(?m)^llm_model:.*$", line, text)
    else:
        text = text.rstrip("\n") + f"\n{line}\n"
    path.write_text(text, encoding="utf-8")
    return config.load_domain(slug)
