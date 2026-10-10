from engine.checks import money


def test_otp_request_scores_high():
    r = money.check("Please give your OTP to unlock your account")
    assert r["score"] >= 50
    assert "OTP" in r["reason"]


def test_fee_request_fires():
    r = money.check("pay RM2.50 redelivery fee to release your parcel")
    assert r["score"] > 0


def test_quiet_on_casual_message():
    r = money.check("Bro dinner at 8 tonight? Mamak near the office.")
    assert r["score"] == 0
    assert r["reason"] == ""


def test_malay_terms_fire():
    r = money.check("Sila bayar yuran dan pindahkan wang ke akaun ini")
    assert r["score"] > 0


def test_otp_share_flag_set_when_asked_to_share():
    assert money.check("Please give your OTP to unlock")["otp_share"] is True


def test_otp_share_flag_not_set_on_security_reminder():
    # "never share your OTP" is a legit warning, not a request.
    assert money.check("Never share your OTP with anyone")["otp_share"] is False
