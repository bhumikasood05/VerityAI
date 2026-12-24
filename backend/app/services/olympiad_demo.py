import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models import ResearchRun, Competitor, SourceSnapshot, Claim, EvidencePassage
from app.services.snapshot_store import save_snapshot_files, classify_freshness
from app.services.source_dedup import cluster_dependent_sources
from app.services.evidence_matcher import verify_quote_exists
from app.services.verification_engine import verify_claim
from app.services.url_validator import extract_domain

# Clearly labeled synthetic fixtures for reproducible 3-minute IRYS AI Olympiad judge demos.
# Zero real competitor prices or features are fabricated or hardcoded.
DEMO_FIXTURES = [
    {
        "name": "ApexMail (Demo)",
        "official_url": "https://apexmail.example",
        "sources": [
            {
                "url": "https://apexmail.example/pricing",
                "title": "ApexMail Pricing — Official Plans",
                "publisher": "ApexMail",
                "source_category": "OFFICIAL",
                "published_at": "2026-11-20",
                "clean_text": (
                    "ApexMail offers a Free plan for up to 500 subscribers and 1,000 monthly emails. "
                    "ApexMail Starter plan starts at $15/mo billed monthly. "
                    "ApexMail is the fastest email marketing platform in the industry."
                ),
            },
            {
                "url": "https://www.capterra.com/p/apexmail-demo/",
                "title": "ApexMail Reviews & Pricing — Capterra",
                "publisher": "Capterra",
                "source_category": "THIRD_PARTY",
                "published_at": "2026-10-15",
                "clean_text": (
                    "Independent review notes ApexMail supports automated workflows including welcome series "
                    "and abandoned cart sequences. Starter tier verified at $15/mo."
                ),
            },
            {
                "url": "https://www.getapp.com/p/apexmail-demo/",
                "title": "ApexMail Software Profile — GetApp",
                "publisher": "GetApp",
                "source_category": "THIRD_PARTY",
                "published_at": "2026-10-18",
                "clean_text": (
                    "GetApp listing confirms ApexMail supports automated workflows and Shopify integration "
                    "for ecommerce teams."
                ),
            },
            {
                "url": "https://oldmartech.example/apexmail-2022-review",
                "title": "ApexMail Review (2022 Archive)",
                "publisher": "OldMarTech Blog",
                "source_category": "THIRD_PARTY",
                "published_at": "2022-03-10",
                "clean_text": "As of early 2022, ApexMail does not offer a free plan and requires a credit card after 14 days.",
            },
        ],
        "claims": [
            {
                "category": "PRICING",
                "claim_text": "ApexMail offers a free plan for up to 500 subscribers.",
                "plan_tier": "Free",
                "contact_or_sending_tier": "500 subscribers",
                "candidates": [
                    (0, "SUPPORTING", "ApexMail offers a Free plan for up to 500 subscribers and 1,000 monthly emails.", "Current official pricing confirms free tier limits."),
                    (3, "CONTRADICTING", "As of early 2022, ApexMail does not offer a free plan and requires a credit card after 14 days.", "2022 review states no free plan existed at that time."),
                ],
            },
            {
                "category": "AUTOMATION",
                "claim_text": "ApexMail supports automated workflows.",
                "plan_tier": "Starter",
                "contact_or_sending_tier": None,
                "candidates": [
                    (1, "SUPPORTING", "ApexMail supports automated workflows including welcome series and abandoned cart sequences.", "Capterra review confirms automated workflows."),
                    (2, "SUPPORTING", "GetApp listing confirms ApexMail supports automated workflows and Shopify integration", "GetApp listing also mentions automated workflows (shared Gartner Digital Markets owner)."),
                ],
            },
            {
                "category": "FEATURES",
                "claim_text": "ApexMail is the fastest email marketing platform.",
                "plan_tier": None,
                "contact_or_sending_tier": None,
                "candidates": [
                    (0, "SUPPORTING", "ApexMail is the fastest email marketing platform in the industry.", "Vendor self-published marketing claim."),
                ],
            },
            {
                "category": "LIMITS",
                "claim_text": "ApexMail includes unlimited SMS messages on the Free plan.",
                "plan_tier": "Free",
                "contact_or_sending_tier": "Unlimited SMS",
                "candidates": [
                    (0, "SUPPORTING", "ApexMail Free plan includes unlimited SMS messages worldwide with zero charges.", "Hallucinated quote intentionally injected to test snapshot rejection."),
                ],
            },
        ],
    },
    {
        "name": "PulseSend (Demo)",
        "official_url": "https://pulsesend.example",
        "sources": [
            {
                "url": "https://pulsesend.example/pricing",
                "title": "PulseSend Pricing & Plans",
                "publisher": "PulseSend",
                "source_category": "OFFICIAL",
                "published_at": "2026-11-28",
                "clean_text": (
                    "PulseSend Growth plan is priced at $19/mo billed monthly with 2,500 contacts. "
                    "PulseSend is a paid-only platform with a 14-day trial and no free plan."
                ),
            },
            {
                "url": "https://saastracker.example/pulsesend-checkout-audit",
                "title": "SaaSTracker Checkout Price Audit — PulseSend",
                "publisher": "SaaSTracker Independent",
                "source_category": "THIRD_PARTY",
                "published_at": "2026-12-01",
                "clean_text": (
                    "During live checkout verification in December 2026, PulseSend Growth plan was billed at $24/mo monthly "
                    "for 2,500 contacts."
                ),
            },
        ],
        "claims": [
            {
                "category": "PRICING",
                "claim_text": "PulseSend Growth plan costs $19/mo billed monthly.",
                "plan_tier": "Growth",
                "contact_or_sending_tier": "2,500 contacts",
                "candidates": [
                    (0, "SUPPORTING", "PulseSend Growth plan is priced at $19/mo billed monthly with 2,500 contacts.", "Official pricing page lists $19/mo."),
                    (1, "CONTRADICTING", "PulseSend Growth plan was billed at $24/mo monthly for 2,500 contacts.", "Independent checkout audit recorded $24/mo."),
                ],
            },
            {
                "category": "PRICING",
                "claim_text": "PulseSend offers a permanent free plan.",
                "plan_tier": "Free",
                "contact_or_sending_tier": None,
                "candidates": [
                    (0, "CONTRADICTING", "PulseSend is a paid-only platform with a 14-day trial and no free plan.", "Official site explicitly states no free plan is offered."),
                ],
            },
        ],
    },
    {
        "name": "RelayBox (Demo)",
        "official_url": "https://relaybox.example",
        "sources": [
            {
                "url": "https://relaybox.example/integrations",
                "title": "RelayBox Official Integrations",
                "publisher": "RelayBox",
                "source_category": "OFFICIAL",
                "published_at": "2026-11-10",
                "clean_text": (
                    "RelayBox integrates natively with Shopify, Stripe, and Zapier for real-time event triggers. "
                    "Overage sends above plan limits are billed at $1.00 per 1,000 additional emails."
                ),
            },
            {
                "url": "https://newsdesk-a.example/relaybox-shopify",
                "title": "RelayBox Announces Shopify Sync",
                "publisher": "NewsDesk A",
                "source_category": "THIRD_PARTY",
                "published_at": "2026-11-12",
                "clean_text": (
                    "Today RelayBox announced native Shopify sync for automated abandoned cart emails, "
                    "real time order tracking, and revenue attribution across online storefronts."
                ),
            },
            {
                "url": "https://newsdesk-b.example/reprint-relaybox-shopify",
                "title": "Press Reprint: RelayBox Shopify Sync",
                "publisher": "NewsDesk B (Syndicated)",
                "source_category": "THIRD_PARTY",
                "published_at": "2026-11-13",
                "clean_text": (
                    "Today RelayBox announced native Shopify sync for automated abandoned cart emails, "
                    "real time order tracking, and revenue attribution across online storefronts."
                ),
            },
        ],
        "claims": [
            {
                "category": "INTEGRATIONS",
                "claim_text": "RelayBox integrates natively with Shopify.",
                "plan_tier": None,
                "contact_or_sending_tier": None,
                "candidates": [
                    (0, "SUPPORTING", "RelayBox integrates natively with Shopify, Stripe, and Zapier for real-time event triggers.", "Official integrations documentation confirms Shopify."),
                    (1, "SUPPORTING", "Today RelayBox announced native Shopify sync for automated abandoned cart emails", "Independent press report confirms Shopify."),
                    (2, "SUPPORTING", "Today RelayBox announced native Shopify sync for automated abandoned cart emails", "Syndicated reprint — detected as duplicate text cluster."),
                ],
            },
            {
                "category": "OVERAGE",
                "claim_text": "RelayBox charges $1.00 per 1,000 additional emails over plan limits.",
                "plan_tier": None,
                "contact_or_sending_tier": "1,000 emails",
                "candidates": [
                    (0, "SUPPORTING", "Overage sends above plan limits are billed at $1.00 per 1,000 additional emails.", "Official documentation specifies exact overage rate."),
                ],
            },
        ],
    },
]


def seed_olympiad_demo_run(db: Session) -> ResearchRun:
    """
    Create a fully persisted, real-pipeline demo run using clearly labeled synthetic fixtures.
    Runs real SHA-256 snapshotting, real source deduplication, real exact-quote verification,
    and the real 4-field VerityAI verification engine.
    """
    run_id = f"run_demo_{uuid.uuid4().hex[:6]}"
    now = datetime.now(timezone.utc)

    run = ResearchRun(
        id=run_id,
        title="Olympiad Judge Demo (Synthetic Benchmark)",
        status="COMPLETED",
        progress_pct=100,
        progress_message="Archived demo verified through full live pipeline.",
        country="United States",
        currency="USD",
        billing_cycle="MONTHLY",
        mode="DEMO_BENCHMARK",
        created_at=now,
        completed_at=now,
    )
    db.add(run)
    db.flush()

    for fixture in DEMO_FIXTURES:
        comp_id = f"cmp_{uuid.uuid4().hex[:8]}"
        comp = Competitor(
            id=comp_id,
            run_id=run_id,
            name=fixture["name"],
            official_url=fixture["official_url"],
            domain=extract_domain(fixture["official_url"]),
            confirmed_by_user=True,
            research_notes="Synthetic archived benchmark fixture for 3-minute judge demo.",
        )
        db.add(comp)
        db.flush()

        source_dicts = []
        for s in fixture["sources"]:
            src_id = f"src_{uuid.uuid4().hex[:10]}"
            raw_html = f"<html><head><title>{s['title']}</title></head><body><p>{s['clean_text']}</p></body></html>"
            html_path, text_path, content_hash = save_snapshot_files(
                run_id=run_id,
                source_id=src_id,
                raw_html=raw_html,
                clean_text=s["clean_text"],
            )
            freshness = classify_freshness(s["published_at"], now)
            source_dicts.append(
                {
                    "id": src_id,
                    "url": s["url"],
                    "canonical_url": s["url"],
                    "domain": extract_domain(s["url"]),
                    "title": s["title"],
                    "publisher": s["publisher"],
                    "source_category": s["source_category"],
                    "published_at": s["published_at"],
                    "freshness_status": freshness,
                    "http_status": 200,
                    "fetch_status": "ARCHIVED_DEMO",
                    "content_hash": content_hash,
                    "snapshot_html_path": html_path,
                    "snapshot_text_path": text_path,
                    "snapshot_html": raw_html,
                    "clean_text": s["clean_text"],
                    "text_length": len(s["clean_text"]),
                    "passages": [s["clean_text"]],
                }
            )

        # Real dependency & publisher ownership clustering
        cluster_dependent_sources(source_dicts)

        for sd in source_dicts:
            db.add(
                SourceSnapshot(
                    id=sd["id"],
                    run_id=run_id,
                    competitor_id=comp_id,
                    url=sd["url"],
                    canonical_url=sd["canonical_url"],
                    domain=sd["domain"],
                    title=sd["title"],
                    publisher=sd["publisher"],
                    source_category=sd["source_category"],
                    retrieved_at=now,
                    published_at=sd["published_at"],
                    freshness_status=sd["freshness_status"],
                    http_status=sd["http_status"],
                    fetch_status=sd["fetch_status"],
                    content_hash=sd["content_hash"],
                    snapshot_html_path=sd["snapshot_html_path"],
                    snapshot_text_path=sd["snapshot_text_path"],
                    snapshot_html=sd.get("snapshot_html", ""),
                    snapshot_text=sd.get("clean_text", ""),
                    text_length=sd["text_length"],
                    dependency_cluster_id=sd.get("dependency_cluster_id"),
                    is_independent_primary=sd.get("is_independent_primary", True),
                    dependency_reason=sd.get("dependency_reason"),
                    extracted_passages=sd.get("passages", []),
                )
            )
        db.commit()

        # Real quote verification + real 4-field verification engine
        for clm_def in fixture["claims"]:
            clm_id = f"clm_{uuid.uuid4().hex[:10]}"
            ev_items = []
            sup_ids = []
            con_ids = []

            for src_idx, stance, quote, rationale in clm_def["candidates"]:
                sd = source_dicts[src_idx]
                ok, method, offset = verify_quote_exists(quote, sd["clean_text"])
                ev_id = f"ev_{uuid.uuid4().hex[:10]}"
                if ok and stance == "SUPPORTING":
                    sup_ids.append(ev_id)
                elif ok and stance == "CONTRADICTING":
                    con_ids.append(ev_id)
                ev_items.append(
                    {
                        "id": ev_id,
                        "source_id": sd["id"],
                        "source_category": sd["source_category"],
                        "dependency_cluster_id": sd["dependency_cluster_id"],
                        "is_independent_primary": sd["is_independent_primary"],
                        "freshness_status": sd["freshness_status"],
                        "published_at": sd["published_at"],
                        "stance": stance,
                        "quote": quote,
                        "quote_verified": ok,
                        "quote_match_method": method,
                        "char_offset": offset,
                        "relevance_score": 0.92 if ok else 0.15,
                        "rationale": rationale,
                        "is_outdated": sd["freshness_status"] == "STALE",
                    }
                )

            verdict_res = verify_claim(clm_def["claim_text"], clm_def["category"], ev_items)

            db.add(
                Claim(
                    id=clm_id,
                    run_id=run_id,
                    competitor_id=comp_id,
                    category=clm_def["category"],
                    claim_text=clm_def["claim_text"],
                    claim_nature=verdict_res["claim_nature"],
                    plan_tier=clm_def.get("plan_tier"),
                    country="United States",
                    currency="USD",
                    billing_cycle="MONTHLY",
                    contact_or_sending_tier=clm_def.get("contact_or_sending_tier"),
                    verdict=verdict_res["verdict"],
                    source_type=verdict_res["source_type"],
                    supporting_independent_sources=verdict_res["supporting_independent_sources"],
                    contradicting_independent_sources=verdict_res["contradicting_independent_sources"],
                    freshness_status=verdict_res["freshness_status"],
                    outdated_vs_contradiction_note=verdict_res["outdated_vs_contradiction_note"],
                    reasoning=verdict_res["reasoning"],
                    confidence_note=verdict_res["confidence_note"],
                    supporting_evidence_ids=sup_ids,
                    contradicting_evidence_ids=con_ids,
                )
            )
            db.flush()

            for ev in ev_items:
                db.add(
                    EvidencePassage(
                        id=ev["id"],
                        run_id=run_id,
                        source_id=ev["source_id"],
                        claim_id=clm_id,
                        stance=ev["stance"],
                        quote=ev["quote"],
                        quote_verified=ev["quote_verified"],
                        quote_match_method=ev["quote_match_method"],
                        char_offset=ev["char_offset"],
                        relevance_score=ev["relevance_score"],
                        rationale=ev["rationale"],
                        source_date=ev["published_at"],
                        is_outdated=ev["is_outdated"],
                    )
                )
        db.commit()

    db.refresh(run)
    return run
