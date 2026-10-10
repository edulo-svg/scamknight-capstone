"""
Check 2 - Impersonation.

Scams wear a trusted uniform: "Maybank", "PDRM", "LHDN". We score higher when a
message claims a known institution AND tells you to do something (authority +
action = classic phishing).

    1. config.IMPERSONATION_BRANDS - the PRIMARY detector (a curated brand list).
    2. spaCy en_core_web_sm ORG entities - a BACKUP only, because the model
       misses local brands (see README: it returned zero entities for
       "Maybank has blocked your account, contact PDRM now").

Returns {"score": 0-100, "reason": str}.
"""

from functools import lru_cache

from engine import config

BRAND_PLUS_ACTION = 90   # claims a brand AND asks you to act -> strong
BRAND_ONLY = 55          # names a brand but no clear action -> moderate
SPACY_ORG_BACKUP = 35    # only spaCy found an org (no brand-list hit)


@lru_cache(maxsize=1)
def _load_spacy():
    """Load spaCy once; None if unavailable (we still work off the brand list)."""
    try:
        import spacy

        return spacy.load("en_core_web_sm")
    except Exception:
        return None


def _title(brand: str) -> str:
    """Pretty-print a brand for the reason string."""
    special = {"pdrm": "PDRM", "lhdn": "LHDN", "jpj": "JPJ", "kwsp": "KWSP",
               "epf": "EPF", "bnm": "Bank Negara", "tnb": "TNB", "tng": "Touch 'n Go",
               "cimb": "CIMB", "rhb": "RHB", "tm": "TM", "bsn": "BSN"}
    return special.get(brand, brand.title())


def check(text: str) -> dict:
    lowered = (text or "").lower()

    brands = [b for b in config.IMPERSONATION_BRANDS if b in lowered]
    has_action = any(cue in lowered for cue in config.ACTION_CUES)

    if brands:
        brand = _title(brands[0])
        if has_action:
            return {"score": BRAND_PLUS_ACTION,
                    "reason": f"Claims to be {brand} and asks you to act"}
        return {"score": BRAND_ONLY, "reason": f"Claims to be {brand}"}

    # Backup: spaCy ORG entity not already in the brand list.
    nlp = _load_spacy()
    if nlp is not None:
        for ent in nlp(text).ents:
            if ent.label_ == "ORG":
                return {"score": SPACY_ORG_BACKUP,
                        "reason": f"Claims to be from {ent.text}"}

    return {"score": 0, "reason": ""}
