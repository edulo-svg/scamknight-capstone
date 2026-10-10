"""
Check 3 - Money / OTP request.

Fraud ends in a money or credential move. Pure rules here (no model), because
these patterns are concrete and explainable. We look at four buckets, each
adding to the score:

    OTP / TAC / PIN ....... strongest (a bank NEVER asks you to share these)
    transfer / bank details
    payment / fee / prize / refund
    secrecy ("do not tell anyone")

Includes Malay terms (TAC, bayar, pindahkan). Returns {"score", "reason"}.
"""

import re

from engine import config

OTP_POINTS = 55
TRANSFER_POINTS = 35
PAYMENT_POINTS = 25
SECRECY_POINTS = 20

# A CONTIGUOUS 10-16 digit run that looks like a card/account number.
# Contiguous (no spaces/dashes) on purpose: it avoids matching formatted phone
# numbers like "03-5891 4744", which were causing false positives on genuine
# bank alerts ("...Not you? Call 03-5891 4744").
_ACCOUNT_RE = re.compile(r"\b\d{10,16}\b")


def _any(lowered: str, terms) -> bool:
    return any(t in lowered for t in terms)


def check(text: str) -> dict:
    lowered = (text or "").lower()
    score = 0
    reasons = []

    otp_present = _any(lowered, config.MONEY_OTP_TERMS)
    if otp_present:
        score += OTP_POINTS
        reasons.append("Asks for your OTP/TAC/PIN")

    # Precise "asks you to SHARE an OTP" signal, used by the aggregator's
    # credential-share override. Excludes legit "never share your OTP" warnings.
    otp_share = (
        otp_present
        and any(v in lowered for v in config.MONEY_SOLICIT_VERBS)
        and not any(neg in lowered for neg in config.MONEY_OTP_NEGATIONS)
    )

    if _any(lowered, config.MONEY_TRANSFER_TERMS) or _ACCOUNT_RE.search(text or ""):
        score += TRANSFER_POINTS
        reasons.append("Asks for a transfer or your bank/card details")

    if _any(lowered, config.MONEY_PAYMENT_TERMS):
        score += PAYMENT_POINTS
        reasons.append("Asks you to pay a fee or claim money/a prize")

    if _any(lowered, config.MONEY_SECRECY_TERMS):
        score += SECRECY_POINTS
        reasons.append("Tells you to keep it secret")

    score = int(min(score, 100))
    # Surface the single strongest reason to the user (OTP first by ordering).
    reason = reasons[0] if reasons else ""
    return {"score": score, "reason": reason, "otp_share": otp_share}
