"""
Model provider: a single place that returns a scam probability for a message.

The urgency check (and anything else wanting a "scam-tone" signal) asks THIS
module, not a specific model. That way we can swap the baseline for the
fine-tuned DistilBERT in Step 8 without touching any check code -- the
interface `scam_probability(text) -> float | None` stays identical.

Selection order:
    1. Fine-tuned DistilBERT at models/distilbert/  (preferred, once available)
    2. Baseline TF-IDF+LogReg at models/baseline.joblib
    3. None (no model) -> callers fall back to rules only.

The model is loaded lazily and cached so we pay the load cost at most once.
"""

from functools import lru_cache
from typing import Optional

from engine import config
from engine.preprocess import clean_for_model

_DISTILBERT_DIR = config.MODELS_DIR / "distilbert"
_BASELINE_PATH = config.MODELS_DIR / "baseline.joblib"


@lru_cache(maxsize=1)
def _load():
    """Return ('distilbert'|'baseline', obj) or None. Degrades gracefully."""
    # 1) Prefer DistilBERT if the folder is present and loadable.
    if _DISTILBERT_DIR.exists():
        try:
            import torch  # noqa: F401
            from transformers import (
                AutoTokenizer,
                AutoModelForSequenceClassification,
            )

            tok = AutoTokenizer.from_pretrained(str(_DISTILBERT_DIR))
            mdl = AutoModelForSequenceClassification.from_pretrained(str(_DISTILBERT_DIR))
            mdl.eval()
            return ("distilbert", (tok, mdl))
        except Exception:
            pass  # fall through to baseline

    # 2) Baseline sklearn pipeline.
    if _BASELINE_PATH.exists():
        try:
            import joblib

            return ("baseline", joblib.load(_BASELINE_PATH))
        except Exception:
            pass

    # 3) Nothing usable.
    return None


def active_model() -> Optional[str]:
    """Name of the model currently in use ('distilbert'|'baseline'|None)."""
    loaded = _load()
    return loaded[0] if loaded else None


def scam_probability(text: str) -> Optional[float]:
    """
    P(scam) in [0, 1], or None if no model is available.

    None is meaningful: it tells the caller "no ML opinion, use rules only"
    instead of pretending the probability is 0.
    """
    loaded = _load()
    if loaded is None:
        return None

    kind, obj = loaded
    if kind == "baseline":
        # sklearn pipeline trained on cleaned text.
        proba = obj.predict_proba([clean_for_model(text)])[0]
        return float(proba[1])  # class 1 = spam

    # DistilBERT
    import torch

    tok, mdl = obj
    # DistilBERT's forward() does not accept token_type_ids, but the tokenizer
    # emits them by default -> disable so **inputs doesn't pass an extra arg.
    inputs = tok(text, return_tensors="pt", truncation=True, padding=True,
                 max_length=128, return_token_type_ids=False)
    with torch.no_grad():
        logits = mdl(**inputs).logits
    return float(torch.softmax(logits, dim=-1)[0, 1].item())
