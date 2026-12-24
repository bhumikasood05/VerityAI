from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import SourceSnapshot, Competitor
from app.schemas import SourceSnapshotOut
from app.services.snapshot_store import read_snapshot_text

router = APIRouter(prefix="/api/sources", tags=["sources"])


@router.get("", response_model=list[SourceSnapshotOut])
def list_sources(
    run_id: str = Query(...),
    competitor_id: Optional[str] = None,
    source_category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(SourceSnapshot).filter(SourceSnapshot.run_id == run_id)
    if competitor_id:
        q = q.filter(SourceSnapshot.competitor_id == competitor_id)
    if source_category:
        q = q.filter(SourceSnapshot.source_category == source_category.upper())

    sources = q.order_by(SourceSnapshot.source_category.asc(), SourceSnapshot.retrieved_at.desc()).all()
    comps = db.query(Competitor).filter(Competitor.run_id == run_id).all()
    comp_map = {c.id: c.name for c in comps}

    return [
        SourceSnapshotOut(
            id=s.id,
            run_id=s.run_id,
            competitor_id=s.competitor_id,
            competitor_name=comp_map.get(s.competitor_id),
            url=s.url,
            canonical_url=s.canonical_url,
            domain=s.domain,
            title=s.title,
            publisher=s.publisher,
            source_category=s.source_category,
            retrieved_at=s.retrieved_at,
            published_at=s.published_at,
            freshness_status=s.freshness_status,
            http_status=s.http_status,
            fetch_status=s.fetch_status,
            content_hash=s.content_hash,
            text_length=s.text_length,
            dependency_cluster_id=s.dependency_cluster_id,
            is_independent_primary=s.is_independent_primary,
            dependency_reason=s.dependency_reason,
            extracted_passages=s.extracted_passages or [],
        )
        for s in sources
    ]


@router.get("/{source_id}/snapshot")
def get_snapshot_content(source_id: str, db: Session = Depends(get_db)):
    src = db.query(SourceSnapshot).filter(SourceSnapshot.id == source_id).first()
    if not src:
        raise HTTPException(status_code=404, detail="Source snapshot not found.")
    # Prefer durable database-stored snapshot text; fallback to disk file for older local runs
    text = src.snapshot_text if src.snapshot_text else read_snapshot_text(src.snapshot_text_path)
    return {
        "id": src.id,
        "url": src.url,
        "title": src.title,
        "publisher": src.publisher,
        "content_hash": src.content_hash,
        "retrieved_at": src.retrieved_at,
        "published_at": src.published_at,
        "freshness_status": src.freshness_status,
        "fetch_status": src.fetch_status,
        "text_length": src.text_length,
        "content_text": text[:30000],
    }
