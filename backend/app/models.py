from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class ResearchRun(Base):
    __tablename__ = "research_runs"

    id = Column(String(64), primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    status = Column(String(32), default="PENDING", index=True)  # PENDING, RUNNING, COMPLETED, FAILED
    progress_pct = Column(Integer, default=0)
    progress_message = Column(String(500), default="Queued")

    country = Column(String(64), default="United States")
    currency = Column(String(16), default="USD")
    billing_cycle = Column(String(32), default="MONTHLY")  # MONTHLY, ANNUAL

    mode = Column(String(32), default="LIVE")  # LIVE, DEMO_OFFLINE
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    competitors = relationship("Competitor", back_populates="run", cascade="all, delete-orphan")
    sources = relationship("SourceSnapshot", back_populates="run", cascade="all, delete-orphan")
    claims = relationship("Claim", back_populates="run", cascade="all, delete-orphan")


class Competitor(Base):
    __tablename__ = "competitors"

    id = Column(String(64), primary_key=True, index=True)
    run_id = Column(String(64), ForeignKey("research_runs.id", ondelete="CASCADE"), index=True)
    name = Column(String(128), nullable=False)
    official_url = Column(String(512), nullable=False)
    domain = Column(String(255), nullable=False, index=True)
    confirmed_by_user = Column(Boolean, default=True)
    research_notes = Column(Text, nullable=True)

    run = relationship("ResearchRun", back_populates="competitors")
    sources = relationship("SourceSnapshot", back_populates="competitor", cascade="all, delete-orphan")
    claims = relationship("Claim", back_populates="competitor", cascade="all, delete-orphan")


class SourceSnapshot(Base):
    __tablename__ = "source_snapshots"

    id = Column(String(64), primary_key=True, index=True)
    run_id = Column(String(64), ForeignKey("research_runs.id", ondelete="CASCADE"), index=True)
    competitor_id = Column(String(64), ForeignKey("competitors.id", ondelete="CASCADE"), index=True)

    url = Column(String(1024), nullable=False)
    canonical_url = Column(String(1024), nullable=True)
    domain = Column(String(255), nullable=False, index=True)
    title = Column(String(512), nullable=False)
    publisher = Column(String(255), nullable=False)
    source_category = Column(String(32), nullable=False)  # OFFICIAL, THIRD_PARTY

    retrieved_at = Column(DateTime(timezone=True), default=utcnow)
    published_at = Column(String(64), nullable=True)  # ISO date string if extracted
    freshness_status = Column(String(32), default="UNKNOWN")  # CURRENT, STALE, UNKNOWN

    http_status = Column(Integer, nullable=True)
    fetch_status = Column(String(32), default="FETCHED")  # FETCHED, BLOCKED, FAILED, ARCHIVED_DEMO
    content_hash = Column(String(64), nullable=False, index=True)
    snapshot_html_path = Column(String(512), nullable=True)
    snapshot_text_path = Column(String(512), nullable=True)
    # Durable DB-backed snapshot storage (ensures cross-instance access on Vercel serverless)
    snapshot_html = Column(Text, nullable=True)
    snapshot_text = Column(Text, nullable=True)
    text_length = Column(Integer, default=0)

    # Dependency / deduplication tracking
    dependency_cluster_id = Column(String(64), nullable=True, index=True)
    is_independent_primary = Column(Boolean, default=True)
    dependency_reason = Column(Text, nullable=True)
    extracted_passages = Column(JSON, default=list)

    run = relationship("ResearchRun", back_populates="sources")
    competitor = relationship("Competitor", back_populates="sources")
    evidences = relationship("EvidencePassage", back_populates="source", cascade="all, delete-orphan")


class EvidencePassage(Base):
    __tablename__ = "evidence_passages"

    id = Column(String(64), primary_key=True, index=True)
    run_id = Column(String(64), ForeignKey("research_runs.id", ondelete="CASCADE"), index=True)
    source_id = Column(String(64), ForeignKey("source_snapshots.id", ondelete="CASCADE"), index=True)
    claim_id = Column(String(64), ForeignKey("claims.id", ondelete="CASCADE"), index=True)

    stance = Column(String(32), nullable=False)  # SUPPORTING, CONTRADICTING, NEUTRAL
    quote = Column(Text, nullable=False)
    quote_verified = Column(Boolean, default=False)
    quote_match_method = Column(String(32), default="UNVERIFIED")  # EXACT, NORMALIZED, NOT_FOUND
    char_offset = Column(Integer, nullable=True)

    relevance_score = Column(Float, default=0.0)
    rationale = Column(Text, nullable=True)
    source_date = Column(String(64), nullable=True)
    is_outdated = Column(Boolean, default=False)

    source = relationship("SourceSnapshot", back_populates="evidences")
    claim = relationship("Claim", back_populates="evidences")


class Claim(Base):
    __tablename__ = "claims"

    id = Column(String(64), primary_key=True, index=True)
    run_id = Column(String(64), ForeignKey("research_runs.id", ondelete="CASCADE"), index=True)
    competitor_id = Column(String(64), ForeignKey("competitors.id", ondelete="CASCADE"), index=True)

    category = Column(String(64), nullable=False, index=True)
    claim_text = Column(Text, nullable=False)
    claim_nature = Column(String(32), default="FACTUAL_OBJECTIVE")  # FACTUAL_OBJECTIVE, SELF_PUBLISHED, SUPERLATIVE

    # Context dimensions
    plan_tier = Column(String(128), nullable=True)
    country = Column(String(64), nullable=True)
    currency = Column(String(16), nullable=True)
    billing_cycle = Column(String(32), nullable=True)
    contact_or_sending_tier = Column(String(128), nullable=True)
    retrieved_at = Column(DateTime(timezone=True), default=utcnow)

    # Four core VerityAI verification fields
    verdict = Column(String(32), nullable=False, index=True)  # SUPPORTED, CONTRADICTED, CONFLICTING, INSUFFICIENT
    source_type = Column(String(32), nullable=False)  # OFFICIAL, THIRD_PARTY, BOTH, NONE
    supporting_independent_sources = Column(Integer, default=0)
    contradicting_independent_sources = Column(Integer, default=0)

    # Freshness & temporal discrepancy metadata
    freshness_status = Column(String(32), default="UNKNOWN")  # CURRENT, STALE, MIXED, UNKNOWN
    outdated_vs_contradiction_note = Column(Text, nullable=True)
    reasoning = Column(Text, nullable=False)
    confidence_note = Column(String(64), default="EVIDENCE_BASED")

    supporting_evidence_ids = Column(JSON, default=list)
    contradicting_evidence_ids = Column(JSON, default=list)

    run = relationship("ResearchRun", back_populates="claims")
    competitor = relationship("Competitor", back_populates="claims")
    evidences = relationship("EvidencePassage", back_populates="claim", cascade="all, delete-orphan")


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id = Column(String(64), primary_key=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    total_cases = Column(Integer, default=0)
    verdict_accuracy = Column(Float, default=0.0)
    quote_verification_rate = Column(Float, default=0.0)
    dedup_accuracy = Column(Float, default=0.0)
    freshness_disambiguation_rate = Column(Float, default=0.0)
    per_verdict_metrics = Column(JSON, default=dict)
    case_results = Column(JSON, default=list)
