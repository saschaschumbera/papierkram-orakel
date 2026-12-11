"""FastAPI-App: bindet die Routen ein und liefert die Chat-Oberfläche aus static/ aus."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from web import routes_chat, routes_domains, routes_files

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(title="Papierkram-Orakel")
app.include_router(routes_chat.router)
app.include_router(routes_domains.router)
app.include_router(routes_files.router)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
