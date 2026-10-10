from engine.checks import spelling


def test_misspelling_fires():
    r = spelling.check("Dear Costumer, you account is block. Please give your OTP to unlock.")
    assert r["score"] > 0
    assert r["reason"] != ""


def test_casual_manglish_not_penalised():
    # bro/mamak are whitelisted; everything else is spelled correctly.
    r = spelling.check("Bro dinner at 8 tonight? Mamak near the office.")
    assert r["score"] == 0


def test_empty_text_safe():
    assert spelling.check("")["score"] == 0
    assert spelling.check("   ")["score"] == 0
