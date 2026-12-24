from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Claim, Competitor, EvidencePassage, SourceSnapshot
from app.schemas import ClaimOut, EvidenceOut

router = APIRouter(prefix="/api/claims", tags=["claims"])


def _serialize_claim(claim: Claim, comp_map: dict, src_map: dict, evs: list[EvidencePassage]) -> ClaimOut:
    ev_outs = []
    for e in evs:
        src = src_map.get(e.source_id)
        ev_outs.append(
            EvidenceOut(
                id=e.id,
                source_id=e.source_id,
                claim_id=e.claim_id,
                stance=e.stance,
                quote=e.quote,
                quote_verified=e.quote_verified,
                quote_match_method=e.quote_match_method,
                char_offset=e.char_offset,
                relevance_score=e.relevance_score,
                rationale=e.rationale,
                source_date=e.source_date,
                is_outdated=e.is_outdated,
                source_url=src.url if src else None,
                source_title=src.title if src else None,
                source_publisher=src.publisher if src else None,
                source_category=src.source_category if src else None,
                dependency_cluster_id=src.dependency_cluster_id if src else None,
                is_independent_primary=src.is_independent_primary if src else None,
            )
        )

    return ClaimOut(
        id=claim.id,
        run_id=claim.run_id,
        competitor_id=claim.competitor_id,
        competitor_name=comp_map.get(claim.competitor_id),
        category=claim.category,
        claim_text=claim.claim_text,
        claim_nature=claim.claim_nature,
        plan_tier=claim.plan_tier,
        country=claim.country,
        currency=claim.currency,
        billing_cycle=claim.billing_cycle,
        contact_or_sending_tier=claim.contact_or_sending_tier,
        retrieved_at=claim.retrieved_at,
        verdict=claim.verdict,
        source_type=claim.source_type,
        supporting_independent_sources=claim.supporting_independent_sources,
        contradicting_independent_sources=claim.contradicting_independent_sources,
        freshness_status=claim.freshness_status,
        outdated_vs_contradiction_note=claim.outdated_vs_contradiction_note,
        reasoning=claim.reasoning,
        confidence_note=claim.confidence_note,
        supporting_evidence_ids=claim.supporting_evidence_ids or [],
        contradicting_evidence_ids=claim.contradicting_evidence_ids or [],
        evidences=ev_outs,
    )


@router.get("", response_model=list[ClaimOut])
def list_claims(
    run_id: str = Query(...),
    competitor_id: Optional[str] = None,
    verdict: Optional[str] = None,
    category: Optional[str] = None,
    source_type: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(Claim).filter(Claim.run_id == run_id)
    if competitor_id:
        q = q.filter(Claim.competitor_id == competitor_id)
    if verdict:
        q = q.filter(Claim.verdict == verdict.upper())
    if category:
        q = q.filter(Claim.category == category.upper())
    if source_type:
        q = q.filter(Claim.source_type == source_type.upper())
    if search:
        q = q.filter(Claim.claim_text.ilike(f"%{search}%"))

    claims = q.order_by(Claim.category.asc(), Claim.verdict.asc()).all()
    comps = db.query(Competitor).filter(Competitor.run_id == run_id).all()
    comp_map = {c.id: c.name for c in comps}
    srcs = db.query(SourceSnapshot).filter(SourceSnapshot.run_id == run_id).all()
    src_map = {s.id: s for s in srcs}
    evs = db.query(EvidencePassage).filter(EvidencePassage.run_id == run_id).all()
    ev_by_claim: dict[str, list[EvidencePassage]] = {}
    for e in evs:
        ev_by_claim.setdefault(e.claim_id, []).append(e)

    return [_serialize_claim(c, comp_map, src_map, ev_by_claim.get(c.id, [])) for c in claims]


@router.get("/{claim_id}", response_model=ClaimOut)
def get_claim(claim_id: str, db: Session = Depends(get_db)):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found.")
    comps = db.query(Competitor).filter(Competitor.run_id == claim.run_id).all()
    comp_map = {c.id: c.name for c in comps}
    srcs = db.query(SourceSnapshot).filter(SourceSnapshot.run_id == claim.run_id).all()
    src_map = {s.id: s for s in srcs}
    evs = db.query(EvidencePassage).filter(EvidencePassage.claim_id == claim.id).all()
    return _serialize_claim(claim, comp_map, src_map, evs)
