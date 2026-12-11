"""Routen für Dateien eines Wissensgebiets: auflisten, löschen, hochladen, indexieren."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from core.ingest import ingest_domain
from core.parsing import PARSERS
from web.common import indexed_chunks, load_or_404
from web.schemas import IngestRequest

router = APIRouter(prefix="/api")


@router.get("/domains/{slug}/files")
def list_files(slug: str) -> dict:
    domain = load_or_404(slug)
    files = sorted(p.name for p in domain.raw_dir.glob("*") if p.is_file())
    return {"files": files, "chunks": indexed_chunks(domain)}


@router.delete("/domains/{slug}/files")
def delete_file(slug: str, name: str) -> dict:
    domain = load_or_404(slug)
    target = domain.raw_dir / Path(name).name  # nur der Dateiname: kein Pfad aus der URL
    if not target.is_file():
        raise HTTPException(status_code=404, detail=f"Datei '{name}' nicht gefunden.")
    target.unlink()
    return {"deleted": target.name, "reindex_required": True}


@router.post("/upload")
async def upload_files(domain: Annotated[str, Form()], files: Annotated[list[UploadFile], File()]) -> dict:
    cfg = load_or_404(domain)
    cfg.raw_dir.mkdir(parents=True, exist_ok=True)
    saved, skipped = [], []
    for upload in files:
        name = Path(upload.filename or "").name
        if not name or Path(name).suffix.lower() not in PARSERS:
            skipped.append(upload.filename)
            continue
        with (cfg.raw_dir / name).open("wb") as out:
            shutil.copyfileobj(upload.file, out)
        saved.append(name)
    return {"saved": saved, "skipped": skipped}


@router.post("/ingest")
def ingest_endpoint(req: IngestRequest) -> dict:
    cfg = load_or_404(req.domain)
    try:
        n = ingest_domain(cfg)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"chunks": n}
