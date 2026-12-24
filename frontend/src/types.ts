export type Verdict = 'SUPPORTED' | 'CONTRADICTED' | 'CONFLICTING' | 'INSUFFICIENT'
export type SourceType = 'OFFICIAL' | 'THIRD_PARTY' | 'BOTH' | 'NONE'
export type BillingCycle = 'MONTHLY' | 'ANNUAL'

export interface CompetitorSuggestion {
  name: string
  suggested_url: string | null
  domain: string | null
  is_valid_url: boolean
  validation_error: string | null
  confidence: string
}

export interface Competitor {
  id: string
  name: string
  official_url: string
  domain: string
  confirmed_by_user: boolean
  research_notes: string | null
  source_count: number
  claim_count: number
}

export interface RunSummaryStats {
  total_claims: number
  supported: number
  contradicted: number
  conflicting: number
  insufficient: number
  total_sources: number
  official_sources: number
  third_party_sources: number
  duplicate_clusters: number
  verified_quotes: number
  total_quotes: number
}

export interface ResearchRun {
  id: string
  title: string
  status: string
  progress_pct: number
  progress_message: string
  country: string
  currency: string
  billing_cycle: BillingCycle
  mode: string
  error_message: string | null
  created_at: string
  completed_at: string | null
  competitors: Competitor[]
  stats: RunSummaryStats | null
}

export interface EvidencePassage {
  id: string
  source_id: string
  claim_id: string
  stance: 'SUPPORTING' | 'CONTRADICTING' | 'NEUTRAL'
  quote: string
  quote_verified: boolean
  quote_match_method: string
  char_offset: number | null
  relevance_score: number
  rationale: string | null
  source_date: string | null
  is_outdated: boolean
  source_url: string | null
  source_title: string | null
  source_publisher: string | null
  source_category: string | null
  dependency_cluster_id: string | null
  is_independent_primary: boolean | null
}

export interface Claim {
  id: string
  run_id: string
  competitor_id: string
  competitor_name: string | null
  category: string
  claim_text: string
  claim_nature: string
  plan_tier: string | null
  country: string | null
  currency: string | null
  billing_cycle: string | null
  contact_or_sending_tier: string | null
  retrieved_at: string
  verdict: Verdict
  source_type: SourceType
  supporting_independent_sources: number
  contradicting_independent_sources: number
  freshness_status: string
  outdated_vs_contradiction_note: string | null
  reasoning: string
  confidence_note: string
  supporting_evidence_ids: string[]
  contradicting_evidence_ids: string[]
  evidences: EvidencePassage[]
}

export interface SourceSnapshot {
  id: string
  run_id: string
  competitor_id: string
  competitor_name: string | null
  url: string
  canonical_url: string | null
  domain: string
  title: string
  publisher: string
  source_category: 'OFFICIAL' | 'THIRD_PARTY'
  retrieved_at: string
  published_at: string | null
  freshness_status: string
  http_status: number | null
  fetch_status: string
  content_hash: string
  text_length: number
  dependency_cluster_id: string | null
  is_independent_primary: boolean
  dependency_reason: string | null
  extracted_passages: string[]
}

export interface SnapshotContent {
  id: string
  url: string
  title: string
  publisher: string
  content_hash: string
  retrieved_at: string
  published_at: string | null
  freshness_status: string
  fetch_status: string
  text_length: number
  content_text: string
}

export interface EvaluationResult {
  id: string
  created_at: string
  total_cases: number
  verdict_accuracy: number
  quote_verification_rate: number
  dedup_accuracy: number
  freshness_disambiguation_rate: number
  per_verdict_metrics: Record<string, Record<string, number>>
  case_results: Array<{
    id: string
    name: string
    expected_verdict: string
    predicted_verdict: string
    verdict_match: boolean
    expected_source_type: string
    predicted_source_type: string
    expected_counts: string
    predicted_counts: string
    dedup_match: boolean
    quotes_check_ok: boolean
    reasoning: string
  }>
}
