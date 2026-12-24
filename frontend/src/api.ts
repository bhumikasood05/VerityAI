import type {
  BillingCycle,
  Claim,
  CompetitorSuggestion,
  EvaluationResult,
  ResearchRun,
  SnapshotContent,
  SourceSnapshot,
} from './types'

const BASE = '/api'

async function req<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || `API error ${res.status}`)
  }
  return res.json()
}

export const api = {
  health: () => req<{ status: string; app: string; tagline: string; llm_enabled: boolean; search_api: string }>('/health'),

  suggestCompetitors: (names: string[]) =>
    req<CompetitorSuggestion[]>('/competitors/suggest', {
      method: 'POST',
      body: JSON.stringify({ names }),
    }),

  validateUrl: (url: string) =>
    req<{ url: string; normalized_url: string | null; domain: string | null; is_valid: boolean; error: string | null }>(
      '/competitors/validate-url',
      { method: 'POST', body: JSON.stringify({ url }) }
    ),

  listRuns: () => req<ResearchRun[]>('/runs'),
  getRun: (runId: string) => req<ResearchRun>(`/runs/${runId}`),
  createRun: (payload: {
    title?: string
    competitors: Array<{ name: string; official_url: string; confirmed_by_user: boolean }>
    country: string
    currency: string
    billing_cycle: BillingCycle
    include_third_party: boolean
    max_pages_per_competitor: number
  }) => req<ResearchRun>('/runs', { method: 'POST', body: JSON.stringify(payload) }),
  seedOlympiadDemo: () => req<ResearchRun>('/runs/seed-olympiad-demo', { method: 'POST' }),
  deleteRun: (runId: string) => req<{ deleted: boolean }>(`/runs/${runId}`, { method: 'DELETE' }),

  listClaims: (params: {
    run_id: string
    competitor_id?: string
    verdict?: string
    category?: string
    source_type?: string
    search?: string
  }) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v)
    })
    return req<Claim[]>(`/claims?${qs.toString()}`)
  },

  listSources: (runId: string, competitorId?: string) => {
    const qs = new URLSearchParams({ run_id: runId })
    if (competitorId) qs.set('competitor_id', competitorId)
    return req<SourceSnapshot[]>(`/sources?${qs.toString()}`)
  },

  getSnapshotContent: (sourceId: string) => req<SnapshotContent>(`/sources/${sourceId}/snapshot`),

  runEvaluation: () => req<EvaluationResult>('/evaluation/run', { method: 'POST' }),
  latestEvaluation: () => req<EvaluationResult | null>('/evaluation/latest'),
}
