from engine.checks import impersonation


def test_brand_plus_action_scores_high():
    r = impersonation.check("Maybank: verify your account now")
    assert r["score"] >= 80
    assert "Maybank" in r["reason"]


def test_brand_without_org_backup_on_plain_text():
    # No brand and no obvious ORG -> should not fire.
    r = impersonation.check("see you at lunch tomorrow")
    assert r["score"] == 0
    assert r["reason"] == ""


def test_government_brand_detected():
    r = impersonation.check("PDRM notice: call this number immediately")
    assert r["score"] > 0
    assert "PDRM" in r["reason"]
