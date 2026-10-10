"""
Aggregator tests.

HARD requirements (must always hold):
  - output matches the contract
  - weights sum to exactly 100
  - every genuine message scores Low  (the safety-critical false-positive rule:
    a real bank/delivery alert must NOT be flagged)
  - clearly multi-signal scams score at least Medium
  - no input crashes the engine

DOCUMENTED known misses: S4 ("give your OTP") and S6 ("won a free iPhone")
currently land Low under the pure weighted average (only 2-3 weak signals fire).
These are reported honestly, not tuned around -- see the Step 6 notes / the
Step 11 weight-sensitivity analysis. test_scam_detection_rate encodes the
current 4/6 so a regression below that fails the suite.
"""

from engine import config
from engine.aggregator import assess_message
from tests.sample_messages import SCAMS, GENUINE, EDGE_CASES


def test_contract_shape():
    r = assess_message("hello there")
    assert set(["risk_score", "risk_level", "reasons", "breakdown"]).issubset(r)
    assert 0 <= r["risk_score"] <= 100
    assert r["risk_level"] in ("Low", "Medium", "High")
    assert set(r["breakdown"]) == set(config.WEIGHTS)
    assert isinstance(r["reasons"], list) and r["reasons"]


def test_weights_sum_to_100():
    assert sum(config.WEIGHTS.values()) == 100


def test_all_genuine_messages_are_low():
    for i, msg in enumerate(GENUINE):
        r = assess_message(msg)
        assert r["risk_level"] == "Low", (
            f"Genuine G{i+1} flagged {r['risk_level']} ({r['risk_score']}): {msg!r}"
        )


def test_strong_scams_at_least_medium():
    # S1, S2, S3, S5 trigger multiple signals and must clear Medium.
    for idx in (0, 1, 2, 4):
        r = assess_message(SCAMS[idx])
        assert r["risk_score"] >= config.BAND_MEDIUM_MIN, (
            f"Scam S{idx+1} scored {r['risk_score']} (<Medium)"
        )


def test_scam_detection_rate_not_regressed():
    hits = sum(assess_message(m)["risk_level"] != "Low" for m in SCAMS)
    assert hits >= 4, f"Scam detection regressed to {hits}/6"


def test_edge_cases_never_crash():
    for t in EDGE_CASES:
        r = assess_message(t)
        assert 0 <= r["risk_score"] <= 100
        assert r["risk_level"] in ("Low", "Medium", "High")
