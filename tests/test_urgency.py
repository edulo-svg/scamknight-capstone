from engine.checks import urgency


def test_fires_on_time_pressure():
    r = urgency.check("Your account will be closed within 24 hours, act now")
    assert r["score"] > 0
    assert r["reason"] != ""


def test_quiet_on_casual_message():
    r = urgency.check("Bro dinner at 8 tonight? Mamak near the office.")
    assert r["reason"] == ""


def test_malay_phrase_fires():
    r = urgency.check("Sila buat pembayaran dengan segera")
    assert r["score"] > 0
