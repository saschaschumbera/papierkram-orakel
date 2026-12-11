"""Einstiegspunkt für uvicorn (`uvicorn webapp:app`). Die App selbst liegt in web/app.py."""

from web.app import app

__all__ = ["app"]
