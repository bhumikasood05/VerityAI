from app.services.evidence_matcher import verify_quote_exists


def test_exact_quote_verified():
    snapshot = "Our Starter plan starts at $15/mo for 1,000 contacts."
    ok, method, offset = verify_quote_exists("Starter plan starts at $15/mo", snapshot)
    assert ok is True
    assert method == "EXACT"
    assert offset == 4


def test_normalized_quote_verified():
    snapshot = "Our   Starter plan\nstarts at $15/mo."
    ok, method, _ = verify_quote_exists("starter plan starts at $15/mo.", snapshot)
    assert ok is True
    assert method == "NORMALIZED"


def test_fabricated_quote_rejected():
    snapshot = "Our Free plan includes basic email templates."
    ok, method, offset = verify_quote_exists("Free plan includes unlimited SMS globally.", snapshot)
    assert ok is False
    assert method == "NOT_FOUND"
    assert offset is None
