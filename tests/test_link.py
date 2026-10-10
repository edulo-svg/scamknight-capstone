from engine.checks import link


def test_no_url_scores_zero():
    r = link.check("Bro dinner at 8 tonight? Mamak near the office.")
    assert r["score"] == 0
    assert r["reason"] == ""


def test_shortener_flagged():
    r = link.check("Verify at bit.ly/mbk-secure now")
    assert r["score"] > 0
    assert "shortener" in r["reason"].lower()


def test_known_bad_domain_is_confirmed_dangerous():
    # In the offline fallback, a known-bad domain overrides to 100.
    r = link.check("Confirm bank details here: lhdn-refund.xyz")
    assert r["score"] == 100
    assert "dangerous" in r["reason"].lower()


def test_suspicious_tld_flagged():
    r = link.check("Open https://random-shop.buzz/win today")
    assert r["score"] > 0


def test_edge_cases_never_crash():
    for t in ["", "   ", "a" * 10000, "🎉🎉🎉", "five " * 2000]:
        r = link.check(t)
        assert 0 <= r["score"] <= 100
