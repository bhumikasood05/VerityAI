from app.services.source_dedup import cluster_dependent_sources
from app.services.snapshot_store import compute_sha256


def test_shared_publisher_ownership_clusters_sources():
    sources = [
        {
            "id": "s1",
            "url": "https://www.capterra.com/p/acme/",
            "domain": "capterra.com",
            "source_category": "THIRD_PARTY",
            "clean_text": "Capterra review of Acme email marketing automation.",
            "content_hash": compute_sha256("a"),
        },
        {
            "id": "s2",
            "url": "https://www.getapp.com/p/acme/",
            "domain": "getapp.com",
            "source_category": "THIRD_PARTY",
            "clean_text": "GetApp listing of Acme email marketing pricing.",
            "content_hash": compute_sha256("b"),
        },
    ]
    cluster_dependent_sources(sources)
    assert sources[0]["dependency_cluster_id"] == sources[1]["dependency_cluster_id"]
    assert sum(1 for s in sources if s["is_independent_primary"]) == 1


def test_copied_text_clusters_sources():
    text = "Acme announced today that it now integrates with Shopify for real time order syncing and automated email flows across stores."
    sources = [
        {
            "id": "s1",
            "url": "https://news-a.test/post",
            "domain": "news-a.test",
            "source_category": "THIRD_PARTY",
            "clean_text": text,
            "content_hash": compute_sha256(text),
        },
        {
            "id": "s2",
            "url": "https://news-b.test/reprint",
            "domain": "news-b.test",
            "source_category": "THIRD_PARTY",
            "clean_text": text + " Read more.",
            "content_hash": compute_sha256(text + " Read more."),
        },
    ]
    cluster_dependent_sources(sources)
    assert sources[0]["dependency_cluster_id"] == sources[1]["dependency_cluster_id"]
