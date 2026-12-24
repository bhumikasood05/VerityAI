from app.services.verification_engine import verify_claim


def test_supported_official_claim():
    evidence = [
        {
            "source_id": "s1",
            "source_category": "OFFICIAL",
            "dependency_cluster_id": "c1",
            "freshness_status": "CURRENT",
            "stance": "SUPPORTING",
            "quote_verified": True,
        }
    ]
    res = verify_claim("Acme lists a Starter plan starting at $15/mo.", "PRICING", evidence)
    assert res["verdict"] == "SUPPORTED"
    assert res["source_type"] == "OFFICIAL"
    assert res["supporting_independent_sources"] == 1
    assert res["contradicting_independent_sources"] == 0


def test_superlative_requires_independent_source():
    evidence = [
        {
            "source_id": "s1",
            "source_category": "OFFICIAL",
            "dependency_cluster_id": "c1",
            "freshness_status": "CURRENT",
            "stance": "SUPPORTING",
            "quote_verified": True,
        }
    ]
    res = verify_claim("Acme is the fastest email marketing platform.", "FEATURES", evidence)
    assert res["verdict"] == "INSUFFICIENT"
    assert res["claim_nature"] == "SUPERLATIVE"


def test_outdated_contradiction_resolved():
    evidence = [
        {
            "source_id": "s1",
            "source_category": "OFFICIAL",
            "dependency_cluster_id": "c1",
            "freshness_status": "CURRENT",
            "stance": "SUPPORTING",
            "quote_verified": True,
        },
        {
            "source_id": "s2",
            "source_category": "THIRD_PARTY",
            "dependency_cluster_id": "c2",
            "freshness_status": "STALE",
            "stance": "CONTRADICTING",
            "quote_verified": True,
        },
    ]
    res = verify_claim("Acme offers a free plan.", "PRICING", evidence)
    assert res["verdict"] == "SUPPORTED"
    assert res["source_type"] == "BOTH"
    assert res["outdated_vs_contradiction_note"] is not None


def test_credible_conflict():
    evidence = [
        {
            "source_id": "s1",
            "source_category": "OFFICIAL",
            "dependency_cluster_id": "c1",
            "freshness_status": "CURRENT",
            "stance": "SUPPORTING",
            "quote_verified": True,
        },
        {
            "source_id": "s2",
            "source_category": "THIRD_PARTY",
            "dependency_cluster_id": "c2",
            "freshness_status": "CURRENT",
            "stance": "CONTRADICTING",
            "quote_verified": True,
        },
    ]
    res = verify_claim("Acme Starter plan costs $19/mo.", "PRICING", evidence)
    assert res["verdict"] == "CONFLICTING"
    assert res["supporting_independent_sources"] == 1
    assert res["contradicting_independent_sources"] == 1
