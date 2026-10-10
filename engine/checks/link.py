"""
Check 4 - Suspicious link.

Most phishing needs a click. We:
    1. Extract URLs.
    2. Flag shorteners (hide destination), suspicious TLDs (.xyz/.top), and
       look-alike domains (names a brand but isn't its official domain).
    3. Ask Google Safe Browsing for a reputation verdict. If there is no API
       key or the call fails/times out, fall back to a local known-bad list.
       NEVER crash on bad input.

A link CONFIRMED dangerous (Safe Browsing or the offline blocklist) is hard
evidence and overrides the score upward to 100.

Returns {"score": 0-100, "reason": str}.
"""

import os
import re

import requests
from dotenv import load_dotenv

from engine import config

load_dotenv()  # read GOOGLE_SAFE_BROWSING_API_KEY from .env if present

_URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"')]+"
                     r"|\b[a-z0-9][a-z0-9\-]*(?:\.[a-z0-9\-]+)+(?:/[^\s<>\"')]*)?",
                     re.IGNORECASE)

SHORTENER_POINTS = 40
SUSPICIOUS_TLD_POINTS = 35
LOOKALIKE_POINTS = 45
UNKNOWN_LINK_POINTS = 15
CONFIRMED_DANGEROUS = 100

_SAFE_BROWSING_URL = (
    "https://safebrowsing.googleapis.com/v4/threatMatches:find"
)


def _domain_of(url: str) -> str:
    d = re.sub(r"^https?://", "", url, flags=re.IGNORECASE)
    d = re.sub(r"^www\.", "", d, flags=re.IGNORECASE)
    return d.split("/")[0].split("?")[0].split(":")[0].lower()


def _looks_like_url(token: str) -> bool:
    """Filter out plain words the broad regex might grab (need a dot + TLDish)."""
    return "." in token and not token.endswith(".")


def check_url_safety(urls):
    """
    Return a set of domains confirmed dangerous.

    Tries Google Safe Browsing when a key is set; on no key / error / timeout
    it falls back to config.KNOWN_BAD_DOMAINS. Always returns a set, never raises.
    """
    domains = {_domain_of(u) for u in urls}
    offline_bad = {d for d in domains if d in config.KNOWN_BAD_DOMAINS}

    key = os.getenv("GOOGLE_SAFE_BROWSING_API_KEY")
    if not key:
        return offline_bad  # offline fallback

    try:
        body = {
            "client": {"clientId": "scamknight", "clientVersion": "0.1"},
            "threatInfo": {
                "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING"],
                "platformTypes": ["ANY_PLATFORM"],
                "threatEntryTypes": ["URL"],
                "threatEntries": [{"url": u} for u in urls],
            },
        }
        resp = requests.post(
            _SAFE_BROWSING_URL, params={"key": key}, json=body,
            timeout=config.SAFE_BROWSING_TIMEOUT,
        )
        resp.raise_for_status()
        matches = resp.json().get("matches", [])
        online_bad = {_domain_of(m["threat"]["url"]) for m in matches}
        return offline_bad | online_bad
    except Exception:
        return offline_bad  # API failed -> fall back, never crash


def check(text: str) -> dict:
    raw = text or ""
    urls = [u for u in _URL_RE.findall(raw) if _looks_like_url(u)]
    if not urls:
        return {"score": 0, "reason": ""}

    dangerous = check_url_safety(urls)
    if dangerous:
        return {"score": CONFIRMED_DANGEROUS,
                "reason": "Contains a link flagged as dangerous"}

    score = 0
    reason = "Contains a suspicious link"
    for url in urls:
        domain = _domain_of(url)

        if any(s in domain for s in config.LINK_SHORTENERS):
            score += SHORTENER_POINTS
            reason = "Uses a link shortener that hides its destination"
            continue

        is_lookalike = (
            any(b.replace(" ", "") in domain.replace("-", "")
                for b in ("maybank", "cimb", "lhdn", "jpj", "poslaju", "tnb",
                          "shopee", "pdrm"))
            and domain not in config.OFFICIAL_DOMAINS
        )
        if is_lookalike:
            score += LOOKALIKE_POINTS
            reason = "Link mimics a known brand's website"
            continue

        if any(domain.endswith(tld) for tld in config.SUSPICIOUS_TLDS):
            score += SUSPICIOUS_TLD_POINTS
            reason = "Link uses a suspicious web address"
            continue

        if domain not in config.OFFICIAL_DOMAINS:
            score += UNKNOWN_LINK_POINTS

    score = int(min(score, 100))
    if score == 0:
        reason = ""
    return {"score": score, "reason": reason}
