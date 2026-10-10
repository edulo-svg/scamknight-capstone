"""
Text preprocessing helpers.

CRITICAL design rule from the proposal: the spelling & writing-quality check
must see the ORIGINAL raw text. So we keep raw and cleaned copies side by side
and only ever feed `clean_for_model` output to the ML model / TF-IDF — never to
the spelling check.
"""

import re


def clean_for_model(text: str) -> str:
    """
    Light normalisation for the ML model and TF-IDF baseline only.

    Lower-cases and collapses whitespace. Deliberately gentle: we do NOT spell-
    correct, strip punctuation, or remove stopwords here, because the scam
    signal often lives in punctuation ("!!!"), casing, and odd spacing.
    """
    text = (text or "").strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text


def raw(text: str) -> str:
    """Return the message untouched (what the spelling check must read)."""
    return text if text is not None else ""
