import shutil
import uuid
from pathlib import Path
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models import ResearchRun, Competitor, Claim, SourceSnapshot, EvidencePassage
from app.schemas import CreateRunRequest, ResearchRunOut, CompetitorOut, RunSummaryStats
from app.services.url_validator import validate_url
from app.services.pipeline import execute_research_run
from app.services.olympiad_demo import seed_olympiad_demo_run

router = APIRouter(prefix="/api/runs", tags=["runs"])


def _build_run_out(run: ResearchRun, db: Session) -> ResearchRunOut:
    comps = db.query(Competitor).filter(Competitor.run_id == run.id).all()
    claims = db.query(Claim).filter(Claim.run_id == run.id).all()
    sources = db.query(SourceSnapshot).filter(SourceSnapshot.run_id == run.id).all()
    evs = db.query(EvidencePassage).filter(EvidencePassage.run_id == run.id).all()

    comp_outs = [
        CompetitorOut(
            id=c.id,
            name=c.name,
            official_url=c.official_url,
            domain=c.domain,
            confirmed_by_user=c.confirmed_by_user,
            research_notes=c.research_notes,
            source_count=sum(1 for s in sources if s.competitor_id == c.id),
            claim_count=sum(1 for cl in claims if cl.competitor_id == c.id),
        )
        for c in comps
    ]

    cluster_ids = {}
    for s in sources:
        if s.dependency_cluster_id:
            cluster_ids[s.dependency_cluster_id] = cluster_ids.get(s.dependency_cluster_id, 0) + 1
    dup_clusters = sum(1 for count in cluster_ids.values() if count > 1)

    stats = RunSummaryStats(
        total_claims=len(claims),
        supported=sum(1 for c in claims if c.verdict == "SUPPORTED"),
        contradicted=sum(1 for c in claims if c.verdict == "CONTRADICTED"),
        conflicting=sum(1 for c in claims if c.verdict == "CONFLICTING"),
        insufficient=sum(1 for c in claims if c.verdict == "INSUFFICIENT"),
        total_sources=len(sources),
        official_sources=sum(1 for s in sources if s.source_category == "OFFICIAL"),
        third_party_sources=sum(1 for s in sources if s.source_category == "THIRD_PARTY"),
        duplicate_clusters=dup_clusters,
        verified_quotes=sum(1 for e in evs if e.quote_verified),
        total_quotes=len(evs),
    )

    return ResearchRunOut(
        id=run.id,
        title=run.title,
        status=run.status,
        progress_pct=run.progress_pct,
        progress_message=run.progress_message,
        country=run.country,
        currency=run.currency,
        billing_cycle=run.billing_cycle,
        mode=run.mode,
        error_message=run.error_message,
        created_at=run.created_at,
        completed_at=run.completed_at,
        competitors=comp_outs,
        stats=stats,
    )


@router.get("", response_model=list[ResearchRunOut])
def list_runs(db: Session = Depends(get_db)):
    runs = db.query(ResearchRun).order_by(ResearchRun.created_at.desc()).all()
    return [_build_run_out(r, db) for r in runs]


@router.get("/{run_id}", response_model=ResearchRunOut)
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = db.query(ResearchRun).filter(ResearchRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Research run not found.")
    return _build_run_out(run, db)


@router.post("", response_model=ResearchRunOut, status_code=201)
def create_run(
    payload: CreateRunRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Validate 3 competitors & confirmed official URLs, then launch the research pipeline."""
    validated_comps = []
    for c in payload.competitors:
        if not c.confirmed_by_user:
            raise HTTPException(
                status_code=400,
                detail=f"Official website for '{c.name}' must be confirmed before research begins.",
            )
        valid, norm_url, domain, err = validate_url(c.official_url)
        if not valid or not norm_url or not domain:
            raise HTTPException(status_code=400, detail=f"Invalid URL for '{c.name}': {err}")
        validated_comps.append((c.name.strip(), norm_url, domain, c.confirmed_by_user))

    run_id = f"run_{uuid.uuid4().hex[:10]}"
    title = payload.title or " vs ".join(v[0] for v in validated_comps)

    run = ResearchRun(
        id=run_id,
        title=title,
        status="PENDING",
        progress_pct=0,
        progress_message="Queued for live research and verification",
        country=payload.country,
        currency=payload.currency,
        billing_cycle=payload.billing_cycle.value,
        mode="LIVE",
    )
    db.add(run)
    db.flush()

    for name, norm_url, domain, confirmed in validated_comps:
        db.add(
            Competitor(
                id=f"cmp_{uuid.uuid4().hex[:8]}",
                run_id=run_id,
                name=name,
                official_url=norm_url,
                domain=domain,
                confirmed_by_user=confirmed,
            )
        )
    db.commit()
    db.refresh(run)

    background_tasks.add_task(
        execute_research_run,
        run_id=run_id,
        include_third_party=payload.include_third_party,
        max_pages_per_competitor=payload.max_pages_per_competitor,
    )

    return _build_run_out(run, db)


@router.post("/seed-olympiad-demo", response_model=ResearchRunOut, status_code=201)
def create_olympiad_demo(db: Session = Depends(get_db)):
    """Seed an honest, archived synthetic benchmark run through the real VerityAI pipeline."""
    run = seed_olympiad_demo_run(db)
    return _build_run_out(run, db)


@router.delete("/{run_id}")
def delete_run(run_id: str, db: Session = Depends(get_db)):
    run = db.query(ResearchRun).filter(ResearchRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Research run not found.")
    db.delete(run)
    db.commit()
    snap_dir = Path(settings.SNAPSHOT_DIR) / run_id
    if snap_dir.exists():
        shutil.rmtree(snap_dir, ignore_errors=True)
    return {"deleted": True, "id": run_id}
