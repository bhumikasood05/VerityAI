import uuid
from datetime import datetime, timezone
from app.database import SessionLocal
from app.models import (
    ResearchRun,
    Competitor,
    SourceSnapshot,
    Claim,
    EvidencePassage,
)
from app.services.research_engine import collect_competitor_pages
from app.services.snapshot_store import (
    extract_metadata_and_text,
    save_snapshot_files,
    classify_freshness,
)
from app.services.source_dedup import cluster_dependent_sources
from app.services.claim_extractor import extract_claims_with_optional_llm
from app.services.evidence_matcher import find_evidence_for_claim
from app.services.verification_engine import verify_claim
from app.services.url_validator import extract_domain


def _update_run_progress(db, run_id: str, pct: int, message: str, status: str = "RUNNING"):
    run = db.query(ResearchRun).filter(ResearchRun.id == run_id).first()
    if run:
        run.progress_pct = pct
        run.progress_message = message
        run.status = status
        db.commit()


async def execute_research_run(run_id: str, include_third_party: bool = True, max_pages_per_competitor: int = 6):
    """Execute the full VerityAI research, snapshotting, dedup, extraction, and verification pipeline."""
    db = SessionLocal()
    try:
        run = db.query(ResearchRun).filter(ResearchRun.id == run_id).first()
        if not run:
            return

        competitors = db.query(Competitor).filter(Competitor.run_id == run_id).all()
        _update_run_progress(db, run_id, 5, f"Starting research for {len(competitors)} competitors...")

        total_comps = max(1, len(competitors))
        for idx, comp in enumerate(competitors):
            base_pct = int(10 + (idx / total_comps) * 75)
            _update_run_progress(db, run_id, base_pct, f"Collecting sources for {comp.name}...")

            raw_pages = await collect_competitor_pages(
                competitor_name=comp.name,
                official_url=comp.official_url,
                country=run.country,
                currency=run.currency,
                billing_cycle=run.billing_cycle,
                include_third_party=include_third_party,
                max_pages=max_pages_per_competitor,
            )

            # Parse and save snapshots
            source_dicts: list[dict] = []
            fetched_count = 0
            blocked_count = 0
            for raw in raw_pages:
                source_id = f"src_{uuid.uuid4().hex[:10]}"
                url = raw.get("url") or comp.official_url
                domain = extract_domain(url)
                fetch_status = raw.get("fetch_status", "FAILED")

                if fetch_status == "FETCHED":
                    fetched_count += 1
                    parsed = extract_metadata_and_text(raw.get("html", ""), fallback_title=f"{comp.name} ({domain})")
                    clean_text = parsed["clean_text"]
                    title = parsed["title"]
                    publisher = parsed["publisher"] or domain
                    published_at = parsed["published_at"]
                    canonical_url = parsed["canonical_url"]
                    passages = parsed["passages"]
                else:
                    blocked_count += 1
                    clean_text = ""
                    title = f"[{fetch_status}] {domain}"
                    publisher = domain
                    published_at = None
                    canonical_url = None
                    passages = []

                retrieved_at = datetime.now(timezone.utc)
                freshness = classify_freshness(published_at, retrieved_at)
                html_path, text_path, content_hash = save_snapshot_files(
                    run_id=run_id,
                    source_id=source_id,
                    raw_html=raw.get("html", ""),
                    clean_text=clean_text,
                )

                source_dicts.append(
                    {
                        "id": source_id,
                        "url": url,
                        "canonical_url": canonical_url,
                        "domain": domain,
                        "title": title,
                        "publisher": publisher,
                        "source_category": raw.get("source_category", "THIRD_PARTY"),
                        "retrieved_at": retrieved_at,
                        "published_at": published_at,
                        "freshness_status": freshness,
                        "http_status": raw.get("http_status"),
                        "fetch_status": fetch_status,
                        "content_hash": content_hash,
                        "snapshot_html_path": html_path,
                        "snapshot_text_path": text_path,
                        "snapshot_html": raw.get("html", "")[:200000],
                        "clean_text": clean_text,
                        "text_length": len(clean_text),
                        "passages": passages,
                        "error": raw.get("error"),
                    }
                )

            # Cluster duplicate/dependent sources
            cluster_dependent_sources(source_dicts)

            # Persist source snapshots
            for sd in source_dicts:
                db.add(
                    SourceSnapshot(
                        id=sd["id"],
                        run_id=run_id,
                        competitor_id=comp.id,
                        url=sd["url"],
                        canonical_url=sd["canonical_url"],
                        domain=sd["domain"],
                        title=sd["title"],
                        publisher=sd["publisher"],
                        source_category=sd["source_category"],
                        retrieved_at=sd["retrieved_at"],
                        published_at=sd["published_at"],
                        freshness_status=sd["freshness_status"],
                        http_status=sd["http_status"],
                        fetch_status=sd["fetch_status"],
                        content_hash=sd["content_hash"],
                        snapshot_html_path=sd["snapshot_html_path"],
                        snapshot_text_path=sd["snapshot_text_path"],
                        snapshot_html=sd.get("snapshot_html", ""),
                        snapshot_text=sd.get("clean_text", "")[:200000],
                        text_length=sd["text_length"],
                        dependency_cluster_id=sd.get("dependency_cluster_id"),
                        is_independent_primary=sd.get("is_independent_primary", True),
                        dependency_reason=sd.get("dependency_reason"),
                        extracted_passages=sd.get("passages", [])[:25],
                    )
                )
            db.commit()

            comp.research_notes = f"Fetched {fetched_count} page(s); {blocked_count} blocked/unavailable."
            db.commit()

            # Extract atomic claims from fetched snapshots only
            fetched_sources = [s for s in source_dicts if s["fetch_status"] == "FETCHED" and s["clean_text"]]
            _update_run_progress(db, run_id, base_pct + 12, f"Extracting and verifying claims for {comp.name}...")

            extracted_claims = await extract_claims_with_optional_llm(
                competitor_name=comp.name,
                sources=fetched_sources,
                country=run.country,
                currency=run.currency,
                billing_cycle=run.billing_cycle,
                max_claims=12,
            )

            for raw_claim in extracted_claims:
                claim_id = f"clm_{uuid.uuid4().hex[:10]}"
                evidence_candidates = find_evidence_for_claim(
                    claim_text=raw_claim["claim_text"],
                    category=raw_claim["category"],
                    sources=fetched_sources,
                )

                # Assign evidence IDs and run VerityAI verification engine
                sup_ids = []
                con_ids = []
                persisted_evs = []
                for ev in evidence_candidates:
                    ev_id = f"ev_{uuid.uuid4().hex[:10]}"
                    ev["id"] = ev_id
                    if ev["quote_verified"] and ev["stance"] == "SUPPORTING":
                        sup_ids.append(ev_id)
                    elif ev["quote_verified"] and ev["stance"] == "CONTRADICTING":
                        con_ids.append(ev_id)
                    persisted_evs.append(ev)

                verdict_res = verify_claim(
                    claim_text=raw_claim["claim_text"],
                    category=raw_claim["category"],
                    evidence_items=evidence_candidates,
                )

                db.add(
                    Claim(
                        id=claim_id,
                        run_id=run_id,
                        competitor_id=comp.id,
                        category=raw_claim["category"],
                        claim_text=raw_claim["claim_text"],
                        claim_nature=verdict_res["claim_nature"],
                        plan_tier=raw_claim.get("plan_tier"),
                        country=raw_claim.get("country"),
                        currency=raw_claim.get("currency"),
                        billing_cycle=raw_claim.get("billing_cycle"),
                        contact_or_sending_tier=raw_claim.get("contact_or_sending_tier"),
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

                for ev in persisted_evs:
                    db.add(
                        EvidencePassage(
                            id=ev["id"],
                            run_id=run_id,
                            source_id=ev["source_id"],
                            claim_id=claim_id,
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

        run = db.query(ResearchRun).filter(ResearchRun.id == run_id).first()
        if run:
            run.status = "COMPLETED"
            run.progress_pct = 100
            run.progress_message = "Research and evidence verification complete."
            run.completed_at = datetime.now(timezone.utc)
            db.commit()

    except Exception as exc:
        run = db.query(ResearchRun).filter(ResearchRun.id == run_id).first()
        if run:
            run.status = "FAILED"
            run.error_message = str(exc)[:500]
            run.progress_message = f"Failed: {str(exc)[:200]}"
            db.commit()
    finally:
        db.close()
