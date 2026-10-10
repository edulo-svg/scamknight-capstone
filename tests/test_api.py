"""API tests via FastAPI's TestClient (no running server needed)."""

import pytest

pytest.importorskip("httpx")  # TestClient needs httpx
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health_ok():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_analyze_returns_contract():
    r = client.post("/analyze", json={
        "text": "Maybank: verify now at bit.ly/x or your account will be closed within 24 hours",
    })
    assert r.status_code == 200
    d = r.json()
    assert set(["risk_score", "risk_level", "reasons", "breakdown"]).issubset(d)
    assert "latency_ms" in d


def test_empty_text_rejected():
    assert client.post("/analyze", json={"text": "   "}).status_code == 400


def test_oversized_text_rejected():
    big = "a" * (20000 + 1)
    assert client.post("/analyze", json={"text": big}).status_code == 413


def test_missing_field_is_422():
    assert client.post("/analyze", json={}).status_code == 422
