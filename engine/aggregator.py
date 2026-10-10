"""
Step 6 - Scoring engine (the heart of ScamKnight).

Combines the five checks into one explainable verdict. Design choices to defend
in the report:

    - TRANSPARENT: the score is a plain WEIGHTED AVERAGE of the five check
      scores. Weights live in config.WEIGHTS and sum to exactly 100, so the
      final score is itself on a 0-100 scale and anyone can recompute it by hand.
    - EXPLAINABLE: we collect the reason string from every check that fired,
      ordered by how much it contributed to the score.
    - ONE DOCUMENTED OVERRIDE (from the proposal): a link CONFIRMED dangerous is
      hard evidence, so it forces the result up to at least High. Everything
      else is pure weighted average -- we do NOT silently special-case messages.

Public contract (do not change keys without asking EDO):

    assess_message(text) -> {
        "risk_score": int 0-100,
        "risk_level": "Low" | "Medium" | "High",
        "reasons": [str, ...],
        "breakdown": {"urgency", "impersonation", "money_request",
                      "suspicious_link", "spelling"},
    }
"""

from engine import config
from engine.checks import urgency, impersonation, money, link, spelling

# Map each breakdown key to the function that computes it.
CHECKS = {
    "urgency": urgency.check,
    "impersonation": impersonation.check,
    "money_request": money.check,
    "suspicious_link": link.check,
    "spelling": spelling.check,
}


def _risk_level(score: int) -> str:
    if score >= config.BAND_HIGH_MIN:
        return "High"
    if score >= config.BAND_MEDIUM_MIN:
        return "Medium"
    return "Low"


def assess_message(text: str) -> dict:
    """Run all five checks and combine them into the final verdict."""
    text = text or ""

    # 1) Run each independent check -> {"score", "reason"}.
    results = {name: fn(text) for name, fn in CHECKS.items()}

    # 2) Weighted average. Weights sum to 100, so dividing by 100 keeps the
    #    result on a 0-100 scale.
    breakdown = {name: int(results[name]["score"]) for name in CHECKS}
    risk_score = sum(breakdown[name] * config.WEIGHTS[name] for name in CHECKS) / 100
    risk_score = int(round(risk_score))

    # 3) Documented overrides (hard evidence the weighted average under-weights).
    #    (a) A confirmed-dangerous link -> at least High (from the proposal).
    if "dangerous" in results["suspicious_link"]["reason"].lower():
        risk_score = max(risk_score, config.BAND_HIGH_MIN)
    #    (b) A request to SHARE your OTP/TAC/PIN -> at least Medium. A legitimate
    #        bank NEVER asks you to share these, so this single tell warrants a
    #        warning even when few other signals fire. The money check already
    #        excluded "never share your OTP" reminders, so genuine security
    #        messages are not caught here.
    if results["money_request"].get("otp_share"):
        risk_score = max(risk_score, config.BAND_MEDIUM_MIN)

    risk_score = max(0, min(100, risk_score))

    # 4) Reasons, ordered by each check's contribution (weight * score).
    fired = [name for name in CHECKS if results[name]["reason"]]
    fired.sort(key=lambda n: breakdown[n] * config.WEIGHTS[n], reverse=True)
    reasons = [results[name]["reason"] for name in fired]
    if not reasons:
        reasons = ["No common scam signals were detected."]

    return {
        "risk_score": risk_score,
        "risk_level": _risk_level(risk_score),
        "reasons": reasons,
        "breakdown": breakdown,
    }
