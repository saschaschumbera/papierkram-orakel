"""Web-API ohne Modelle und ohne claude-CLI: Wissensgebiete, Dateien, Upload, Fehlerfälle."""

import pytest
from fastapi.testclient import TestClient

import core.config as config
from webapp import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DOMAINS_DIR", tmp_path / "domains")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "data")
    return TestClient(app)


def test_index_serves_chat_ui(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "<html" in response.text.lower()


def test_domain_lifecycle(client):
    created = client.post("/api/domains", json={"display_name": "Verträge", "emoji": "📑"})
    assert created.status_code == 200
    assert created.json()["slug"] == "vertraege"
    assert client.post("/api/domains", json={"display_name": "Verträge"}).status_code == 409

    listed = client.get("/api/domains").json()
    assert [d["slug"] for d in listed] == ["vertraege"]
    assert listed[0]["chunks"] == 0

    assert client.patch("/api/domains/vertraege/model", json={"model": "sonnet"}).json()["llm_model"] == "sonnet"
    assert client.patch("/api/domains/vertraege/model", json={"model": "gpt"}).status_code == 400

    assert client.delete("/api/domains/vertraege").json() == {"deleted": "vertraege"}
    assert client.delete("/api/domains/vertraege").status_code == 404
    assert client.get("/api/domains").json() == []


def test_upload_keeps_supported_files_only(client):
    client.post("/api/domains", json={"display_name": "Belege"})
    files = [
        ("files", ("notiz.md", b"# Titel\nText", "text/markdown")),
        ("files", ("virus.exe", b"MZ", "application/octet-stream")),
    ]
    response = client.post("/api/upload", data={"domain": "belege"}, files=files)
    assert response.json() == {"saved": ["notiz.md"], "skipped": ["virus.exe"]}
    assert client.get("/api/domains/belege/files").json() == {"files": ["notiz.md"], "chunks": 0}

    deleted = client.delete("/api/domains/belege/files", params={"name": "notiz.md"})
    assert deleted.json() == {"deleted": "notiz.md", "reindex_required": True}
    assert client.delete("/api/domains/belege/files", params={"name": "notiz.md"}).status_code == 404


def test_unknown_domain_and_path_traversal_are_rejected(client):
    assert client.get("/api/domains/gibtsnicht/files").status_code == 404
    assert client.post("/api/chat", json={"domain": "gibtsnicht", "question": "?"}).status_code == 404
    assert client.post("/api/ingest", json={"domain": "gibtsnicht"}).status_code == 404
    assert client.delete("/api/domains/..%2Fevil").status_code in (400, 404)


def test_chat_rejects_unknown_model_and_unindexed_domain(client):
    client.post("/api/domains", json={"display_name": "Leer"})
    assert client.post("/api/chat", json={"domain": "leer", "question": "?", "model": "gpt"}).status_code == 400
    response = client.post("/api/chat", json={"domain": "leer", "question": "?"})
    assert response.status_code == 400
    assert "indexiert" in response.json()["detail"]


def test_ingest_without_files_is_a_client_error(client):
    client.post("/api/domains", json={"display_name": "Ohne Dateien"})
    assert client.post("/api/ingest", json={"domain": "ohne_dateien"}).status_code == 400
