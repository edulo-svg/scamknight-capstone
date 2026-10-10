"""
Step 7 - FastAPI backend.

Thin HTTP wrapper around engine.aggregator.assess_message. Endpoints:
    GET  /health   -> liveness + which model is active
    POST /analyze  -> {"text": "..."} -> the full risk assessment

Design rules from the proposal:
    - Validate empty and oversized input (reject, don't crash).
    - Do NOT log or store message contents.
    - Report per-request latency (target < 500 ms).
    - CORS open for local development (tighten before any real deployment).

Run from the project root:
    uvicorn api.main:app --reload
Docs: http://127.0.0.1:8000/docs
"""

import sys
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Make the project root importable when launched as `uvicorn api.main:app`.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine import config  # noqa: E402
from engine.aggregator import assess_message  # noqa: E402
from engine.model_provider import active_model  # noqa: E402

app = FastAPI(
    title="ScamKnight API",
    description="Scores a message 0-100 for scam risk with plain-English reasons.",
    version="0.1.0",
)

# Open CORS for local dev only. NOTE: tighten allow_origins before deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    text: str = Field(..., description="The message to analyse.")


@app.get("/health")
def health() -> dict:
    """Liveness probe; also reports which model backs the urgency signal."""
    return {"status": "ok", "model": active_model() or "none (rules only)"}


@app.post("/analyze")
def analyze(req: AnalyzeRequest) -> dict:
    """Analyse a message and return the risk assessment + latency."""
    text = req.text or ""

    # --- Input validation (reject, never crash) ---
    if not text.strip():
        raise HTTPException(status_code=400, detail="Message text is empty.")
    if len(text) > config.API_MAX_INPUT_CHARS:
        raise HTTPException(
            status_code=413,
            detail=f"Message too long (max {config.API_MAX_INPUT_CHARS} characters).",
        )

    # We deliberately do NOT log `text`.
    start = time.perf_counter()
    result = assess_message(text)
    result["latency_ms"] = round((time.perf_counter() - start) * 1000, 1)
    return result
