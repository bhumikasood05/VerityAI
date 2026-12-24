from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class Verdict(str, Enum):
    SUPPORTED = "SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    CONFLICTING = "CONFLICTING"
    INSUFFICIENT = "INSUFFICIENT"


class SourceType(str, Enum):
    OFFICIAL = "OFFICIAL"
    THIRD_PARTY = "THIRD_PARTY"
    BOTH = "BOTH"
    NONE = "NONE"


class BillingCycle(str, Enum):
    MONTHLY = "MONTHLY"
    ANNUAL = "ANNUAL"


class CompetitorInput(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    official_url: str = Field(..., min_length=4, max_length=512)
    confirmed_by_user: bool = True


class CompetitorSuggestRequest(BaseModel):
    names: list[str] = Field(..., min_length=1, max_length=5)


class CompetitorSuggestion(BaseModel):
    name: str
    suggested_url: Optional[str] = None
    domain: Optional[str] = None
    is_valid_url: bool = False
    validation_error: Optional[str] = None
    confidence: str = "LOW"  # HIGH, MEDIUM, LOW


class ValidateUrlRequest(BaseModel):
    url: str


class ValidateUrlResponse(BaseModel):
    url: str
    normalized_url: Optional[str] = None
    domain: Optional[str] = None
    is_valid: bool
    error: Optional[str] = None


class CreateRunRequest(BaseModel):
    title: Optional[str] = None
    competitors: list[CompetitorInput] = Field(..., min_length=3, max_length=3)
    country: str = "United States"
    currency: str = "USD"
    billing_cycle: BillingCycle = BillingCycle.MONTHLY
    include_third_party: bool = True
    max_pages_per_competitor: int = Field(default=6, ge=1, le=12)


class EvidenceOut(BaseModel):
    id: str
    source_id: str
    claim_id: str
    stance: str
    quote: str
    quote_verified: bool
    quote_match_method: str
    char_offset: Optional[int] = None
    relevance_score: float
    rationale: Optional[str] = None
    source_date: Optional[str] = None
    is_outdated: bool
    source_url: Optional[str] = None
    source_title: Optional[str] = None
    source_publisher: Optional[str] = None
    source_category: Optional[str] = None
    dependency_cluster_id: Optional[str] = None
    is_independent_primary: Optional[bool] = None

    class Config:
        from_attributes = True


class ClaimOut(BaseModel):
    id: str
    run_id: str
    competitor_id: str
    competitor_name: Optional[str] = None
    category: str
    claim_text: str
    claim_nature: str
    plan_tier: Optional[str] = None
    country: Optional[str] = None
    currency: Optional[str] = None
    billing_cycle: Optional[str] = None
    contact_or_sending_tier: Optional[str] = None
    retrieved_at: datetime

    verdict: Verdict
    source_type: SourceType
    supporting_independent_sources: int
    contradicting_independent_sources: int

    freshness_status: str
    outdated_vs_contradiction_note: Optional[str] = None
    reasoning: str
    confidence_note: str

    supporting_evidence_ids: list[str] = []
    contradicting_evidence_ids: list[str] = []
    evidences: list[EvidenceOut] = []

    class Config:
        from_attributes = True


class SourceSnapshotOut(BaseModel):
    id: str
    run_id: str
    competitor_id: str
    competitor_name: Optional[str] = None
    url: str
    canonical_url: Optional[str] = None
    domain: str
    title: str
    publisher: str
    source_category: str
    retrieved_at: datetime
    published_at: Optional[str] = None
    freshness_status: str
    http_status: Optional[int] = None
    fetch_status: str
    content_hash: str
    text_length: int
    dependency_cluster_id: Optional[str] = None
    is_independent_primary: bool
    dependency_reason: Optional[str] = None
    extracted_passages: list[str] = []

    class Config:
        from_attributes = True


class CompetitorOut(BaseModel):
    id: str
    name: str
    official_url: str
    domain: str
    confirmed_by_user: bool
    research_notes: Optional[str] = None
    source_count: int = 0
    claim_count: int = 0

    class Config:
        from_attributes = True


class RunSummaryStats(BaseModel):
    total_claims: int = 0
    supported: int = 0
    contradicted: int = 0
    conflicting: int = 0
    insufficient: int = 0
    total_sources: int = 0
    official_sources: int = 0
    third_party_sources: int = 0
    duplicate_clusters: int = 0
    verified_quotes: int = 0
    total_quotes: int = 0


class ResearchRunOut(BaseModel):
    id: str
    title: str
    status: str
    progress_pct: int
    progress_message: str
    country: str
    currency: str
    billing_cycle: str
    mode: str
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    competitors: list[CompetitorOut] = []
    stats: Optional[RunSummaryStats] = None

    class Config:
        from_attributes = True


class EvaluationOut(BaseModel):
    id: str
    created_at: datetime
    total_cases: int
    verdict_accuracy: float
    quote_verification_rate: float
    dedup_accuracy: float
    freshness_disambiguation_rate: float
    per_verdict_metrics: dict
    case_results: list[dict]

    class Config:
        from_attributes = True
