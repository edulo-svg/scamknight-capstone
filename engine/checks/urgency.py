"""
Check 1 - Urgency.

Scams manufacture time pressure to stop you thinking. We combine:
    1. A hand-written pressure-phrase list (config.URGENCY_PHRASES) - primary,
       fully explainable.
    2. The model's scam-tone probability (baseline now, DistilBERT later) via
       engine.model_provider - a secondary signal behind a stable interface.

Returns {"score": 0-100, "reason": str}. reason == "" means the check did not
fire meaningfully.
"""

from engine import config
from engine import model_provider

# Each distinct pressure phrase found adds this much (keyword component).
POINTS_PER_PHRASE = 30
MAX_KEYWORD_SCORE = 90

# How much the two components count when a model score is available.
KEYWORD_WEIGHT = 0.6
MODEL_WEIGHT = 0.4


def check(text: str) -> dict:
    lowered = (text or "").lower()

    hits = [p for p in config.URGENCY_PHRASES if p in lowered]
    keyword_score = min(len(hits) * POINTS_PER_PHRASE, MAX_KEYWORD_SCORE)

    prob = model_provider.scam_probability(text)  # None if no model
    if prob is not None:
        model_score = prob * 100
        score = KEYWORD_WEIGHT * keyword_score + MODEL_WEIGHT * model_score
    else:
        score = keyword_score

    score = int(round(min(score, 100)))

    # Only claim urgency in the reason if the explainable keyword signal fired;
    # a high model score alone is not something we can explain to the user.
    reason = "Pressures you to act immediately" if hits else ""
    return {"score": score, "reason": reason}
