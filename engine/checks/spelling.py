"""
Check 5 - Spelling & writing quality.

Scam texts are often sloppy ("Dear Costumer, you account is block"). But this is
WEAK evidence (weight 12) and a fairness risk: Malaysians write informally. So:

    - Read the RAW text only. Never spell-correct before this runs.
    - Whitelist Manglish / informal words (config.MANGLISH_WHITELIST) and known
      brand names so casual shorthand is not punished.
    - Adjust the error rate for message length, so ONE typo in a short message
      is not over-penalised.

Returns {"score": 0-100, "reason": str}.
"""

import re
from functools import lru_cache

from engine import config

# Scale the error rate into a 0-100 score, then cap. Error rate 0.3 -> ~54.
ERROR_RATE_SCALE = 180
# Messages shorter than this (in checkable words) get their score halved.
SHORT_MESSAGE_WORDS = 5
SHORT_MESSAGE_DAMPING = 0.5

_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_WORD_RE = re.compile(r"[a-zA-Z]+")


@lru_cache(maxsize=1)
def _spell():
    from spellchecker import SpellChecker

    return SpellChecker()  # English dictionary


@lru_cache(maxsize=1)
def _brand_tokens() -> frozenset:
    """Individual words inside brand names, so 'maybank'/'pos'/'laju' are OK."""
    toks = set()
    for brand in config.IMPERSONATION_BRANDS:
        toks.update(re.findall(r"[a-z0-9]+", brand))
    return frozenset(toks)


def check(text: str) -> dict:
    raw = text or ""
    no_urls = _URL_RE.sub(" ", raw)  # don't spell-check URLs
    words = _WORD_RE.findall(no_urls)

    allow = config.MANGLISH_WHITELIST | _brand_tokens()
    # Words worth checking: alphabetic, length > 2, not whitelisted/brand.
    checkable = [w for w in words if len(w) > 2 and w.lower() not in allow]
    if not checkable:
        return {"score": 0, "reason": ""}

    misspelled = _spell().unknown(w.lower() for w in checkable)
    error_rate = len(misspelled) / len(checkable)

    score = error_rate * ERROR_RATE_SCALE
    if len(checkable) < SHORT_MESSAGE_WORDS:
        score *= SHORT_MESSAGE_DAMPING  # lenient on short casual texts

    score = int(round(min(score, 100)))
    reason = "Poor spelling / writing quality" if misspelled else ""
    return {"score": score, "reason": reason}
