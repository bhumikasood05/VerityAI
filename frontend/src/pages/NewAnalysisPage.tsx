import { useState } from 'react'
import {
  Check,
  Globe,
  Loader2,
  ArrowRight,
  Sparkles,
  AlertCircle,
  ShieldCheck,
  FileSearch,
  Layers,
  Clock,
  CheckCircle2,
  XCircle,
} from 'lucide-react'
import { api } from '../api'
import type { BillingCycle, ResearchRun } from '../types'

interface CompetitorDraft {
  name: string
  official_url: string
  confirmed_by_user: boolean
  is_valid: boolean | null
  error: string | null
  confidence: string | null
}

interface Props {
  onRunCreated: (run: ResearchRun) => void
}

const INITIAL_COMPETITORS: CompetitorDraft[] = [
  { name: 'Mailchimp', official_url: '', confirmed_by_user: false, is_valid: null, error: null, confidence: null },
  { name: 'Brevo', official_url: '', confirmed_by_user: false, is_valid: null, error: null, confidence: null },
  { name: 'MailerLite', official_url: '', confirmed_by_user: false, is_valid: null, error: null, confidence: null },
]

const AVATAR_TONES = [
  'bg-amber-100 text-amber-900 border-amber-200',
  'bg-emerald-100 text-emerald-900 border-emerald-200',
  'bg-sky-100 text-sky-900 border-sky-200',
]

function getMonogram(name: string, idx: number): string {
  const clean = name.trim()
  if (!clean) return `0${idx + 1}`
  const parts = clean.split(/\s+/)
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase()
  return clean.slice(0, 2).toUpperCase()
}

export function NewAnalysisPage({ onRunCreated }: Props) {
  const [competitors, setCompetitors] = useState<CompetitorDraft[]>(INITIAL_COMPETITORS)
  const [country, setCountry] = useState('United States')
  const [currency, setCurrency] = useState('USD')
  const [billingCycle, setBillingCycle] = useState<BillingCycle>('MONTHLY')
  const [includeThirdParty, setIncludeThirdParty] = useState(true)
  const [maxPages, setMaxPages] = useState(6)

  const [suggesting, setSuggesting] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [loadingDemo, setLoadingDemo] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleLoadJudgeDemo = async () => {
    setError(null)
    setLoadingDemo(true)
    try {
      const run = await api.seedOlympiadDemo()
      onRunCreated(run)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load Olympiad demo.')
    } finally {
      setLoadingDemo(false)
    }
  }

  const handleSuggest = async () => {
    setError(null)
    setSuggesting(true)
    try {
      const results = await api.suggestCompetitors(competitors.map((c) => c.name.trim()))
      setCompetitors((prev) =>
        prev.map((c, idx) => {
          const s = results[idx]
          if (!s) return c
          return {
            ...c,
            official_url: s.suggested_url || c.official_url,
            is_valid: s.is_valid_url,
            error: s.validation_error,
            confidence: s.confidence,
            confirmed_by_user: false,
          }
        })
      )
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to suggest websites.')
    } finally {
      setSuggesting(false)
    }
  }

  const handleValidateSingle = async (idx: number, url: string) => {
    if (!url.trim()) return
    try {
      const res = await api.validateUrl(url)
      setCompetitors((prev) =>
        prev.map((c, i) =>
          i === idx ? { ...c, official_url: res.normalized_url || url, is_valid: res.is_valid, error: res.error } : c
        )
      )
    } catch {
      // ignore transient error
    }
  }

  const confirmedCount = competitors.filter(
    (c) => c.name.trim() && c.official_url.trim() && c.confirmed_by_user && c.is_valid !== false
  ).length
  const allConfirmed = confirmedCount === 3

  const handleStartResearch = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!allConfirmed) {
      setError('Please suggest or enter valid URLs and confirm all 3 official websites.')
      return
    }
    setSubmitting(true)
    try {
      const run = await api.createRun({
        competitors: competitors.map((c) => ({
          name: c.name.trim(),
          official_url: c.official_url.trim(),
          confirmed_by_user: c.confirmed_by_user,
        })),
        country,
        currency,
        billing_cycle: billingCycle,
        include_third_party: includeThirdParty,
        max_pages_per_competitor: maxPages,
      })
      onRunCreated(run)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start research run.')
    } finally {
      setSubmitting(false)
    }
  }

  const pipelineSteps = [
    { icon: Globe, title: 'Snapshot', desc: 'Immutable HTML + SHA-256 hash' },
    { icon: FileSearch, title: 'Atomic Claims', desc: 'Single-fact structured extraction' },
    { icon: ShieldCheck, title: 'Quote Audit', desc: 'Exact substring match required' },
    { icon: Layers, title: 'Independence', desc: 'Dedup & ownership clustering' },
  ]

  return (
    <div className="mx-auto max-w-6xl space-y-10 pb-10">
      {/* Architectural Hero */}
      <section className="animate-fade-up relative overflow-hidden rounded-3xl border border-stone-200/90 bg-white bg-editorial-grid p-8 shadow-soft sm:p-10">
        <div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-emerald-100/50 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 left-1/3 h-64 w-64 rounded-full bg-amber-100/40 blur-3xl" />

        <div className="relative grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-end">
          <div className="space-y-5 lg:col-span-8">
            <div className="inline-flex items-center gap-2 rounded-full border border-emerald-200/80 bg-emerald-50/90 px-3.5 py-1 text-xs font-semibold text-emerald-800">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              Email Marketing Intelligence · Evidence-First Engine
            </div>
            <h1 className="font-serif text-5xl leading-[1.03] tracking-tight text-stone-900 sm:text-6xl">
              Don’t just trust AI.<br />
              <span className="italic text-stone-500">Verify the evidence.</span>
            </h1>
            <p className="max-w-2xl text-base leading-relaxed text-stone-600">
              A citation is not proof. VerityAI archives live competitor pages, extracts atomic claims, checks that every quote literally exists, and separates independent consensus from recycled marketing copy.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-1">
              <button
                type="button"
                onClick={handleLoadJudgeDemo}
                disabled={loadingDemo}
                className="inline-flex items-center gap-2 rounded-full bg-stone-900 px-5 py-2.5 text-xs font-semibold text-white shadow-soft transition hover:-translate-y-0.5 hover:bg-stone-800 disabled:opacity-50"
              >
                {loadingDemo ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />}
                Launch 3-Min Judge Demo
              </button>
              <span className="text-[11px] text-stone-500">
                Uses archived synthetic fixtures run through the real pipeline
              </span>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2.5 lg:col-span-4">
            {pipelineSteps.map((s, i) => {
              const Icon = s.icon
              return (
                <div
                  key={s.title}
                  className="rounded-2xl border border-stone-200/80 bg-white/90 p-3.5 shadow-sm backdrop-blur-sm"
                >
                  <div className="flex items-center justify-between">
                    <Icon className="h-4 w-4 text-stone-800" />
                    <span className="font-mono text-[10px] text-stone-400">0{i + 1}</span>
                  </div>
                  <div className="mt-2.5 text-xs font-semibold text-stone-900">{s.title}</div>
                  <div className="mt-0.5 text-[11px] leading-snug text-stone-500">{s.desc}</div>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      <form onSubmit={handleStartResearch} className="space-y-8">
        {/* Step 1: 3-column competitor cards */}
        <section className="space-y-4">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-widest text-stone-400">Step 01 · Targets</div>
              <h2 className="mt-1 text-xl font-semibold tracking-tight text-stone-900">
                Select &amp; confirm three competitors
              </h2>
            </div>
            <button
              type="button"
              onClick={handleSuggest}
              disabled={suggesting}
              className="inline-flex items-center gap-2 rounded-full border border-stone-300 bg-white px-4 py-2 text-xs font-semibold text-stone-800 shadow-sm transition hover:-translate-y-0.5 hover:border-stone-900 disabled:opacity-50"
            >
              {suggesting ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Sparkles className="h-3.5 w-3.5 text-amber-500" />
              )}
              Suggest Official Websites
            </button>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            {competitors.map((comp, idx) => (
              <div
                key={idx}
                className={`group flex flex-col justify-between rounded-2xl border bg-white p-5 shadow-soft transition duration-200 hover:-translate-y-0.5 hover:shadow-elevated ${
                  comp.confirmed_by_user
                    ? 'border-emerald-400 ring-2 ring-emerald-100'
                    : 'border-stone-200 hover:border-stone-300'
                }`}
              >
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <div
                      className={`flex h-10 w-10 items-center justify-center rounded-xl border font-mono text-xs font-bold ${AVATAR_TONES[idx]}`}
                    >
                      {getMonogram(comp.name, idx)}
                    </div>
                    <div className="flex items-center gap-1.5">
                      {comp.confidence && (
                        <span className="rounded-full bg-stone-100 px-2 py-0.5 text-[10px] font-semibold text-stone-600">
                          {comp.confidence}
                        </span>
                      )}
                      {comp.confirmed_by_user && (
                        <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                          Ready
                        </span>
                      )}
                    </div>
                  </div>

                  <div>
                    <label className="text-[11px] font-medium text-stone-400">Competitor Name</label>
                    <input
                      value={comp.name}
                      onChange={(e) => {
                        const val = e.target.value
                        setCompetitors((prev) =>
                          prev.map((c, i) => (i === idx ? { ...c, name: val, confirmed_by_user: false } : c))
                        )
                      }}
                      placeholder="e.g. Mailchimp"
                      className="mt-1 w-full border-b border-stone-200 bg-transparent pb-1.5 text-xl font-semibold tracking-tight text-stone-900 placeholder:text-stone-300 focus:border-stone-900 focus:outline-none"
                    />
                  </div>

                  <div>
                    <label className="text-[11px] font-medium text-stone-400">Official Website URL</label>
                    <div className="relative mt-1.5">
                      <Globe className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-stone-400" />
                      <input
                        value={comp.official_url}
                        onChange={(e) => {
                          const val = e.target.value
                          setCompetitors((prev) =>
                            prev.map((c, i) =>
                              i === idx
                                ? { ...c, official_url: val, is_valid: null, error: null, confirmed_by_user: false }
                                : c
                            )
                          )
                        }}
                        onBlur={() => handleValidateSingle(idx, comp.official_url)}
                        placeholder="https://example.com"
                        className="w-full rounded-xl border border-stone-200 bg-[#F7F7F4] py-2 pl-8 pr-3 text-xs text-stone-800 placeholder:text-stone-400 focus:border-stone-900 focus:bg-white focus:outline-none"
                      />
                    </div>
                    {comp.error && <p className="mt-1.5 text-[11px] font-medium text-rose-600">{comp.error}</p>}
                    {comp.is_valid && !comp.error && (
                      <p className="mt-1.5 inline-flex items-center gap-1 text-[11px] font-medium text-emerald-700">
                        <CheckCircle2 className="h-3 w-3" /> Validated domain
                      </p>
                    )}
                  </div>
                </div>

                <button
                  type="button"
                  disabled={!comp.official_url.trim()}
                  onClick={() =>
                    setCompetitors((prev) =>
                      prev.map((c, i) => (i === idx ? { ...c, confirmed_by_user: !c.confirmed_by_user } : c))
                    )
                  }
                  className={`mt-5 flex w-full items-center justify-center gap-2 rounded-xl border py-2.5 text-xs font-semibold transition disabled:cursor-not-allowed disabled:opacity-40 ${
                    comp.confirmed_by_user
                      ? 'border-emerald-600 bg-emerald-600 text-white shadow-sm'
                      : 'border-stone-200 bg-stone-50 text-stone-700 hover:border-stone-900 hover:bg-stone-100'
                  }`}
                >
                  {comp.confirmed_by_user ? <Check className="h-3.5 w-3.5" /> : null}
                  {comp.confirmed_by_user ? 'Official Site Confirmed' : 'Confirm Official Site'}
                </button>
              </div>
            ))}
          </div>
        </section>

        {/* Step 2: Research Scope */}
        <section className="rounded-3xl border border-stone-200 bg-white p-6 shadow-soft">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-widest text-stone-400">Step 02 · Scope</div>
              <h2 className="mt-1 text-xl font-semibold tracking-tight text-stone-900">
                Market, currency &amp; billing basis
              </h2>
            </div>
            <label className="flex cursor-pointer items-center gap-2.5 rounded-full border border-stone-200 bg-[#F7F7F4] px-4 py-2 text-xs font-medium text-stone-700 transition hover:border-stone-400">
              <input
                type="checkbox"
                checked={includeThirdParty}
                onChange={(e) => setIncludeThirdParty(e.target.checked)}
                className="h-3.5 w-3.5 rounded accent-stone-900"
              />
              Cross-check with 3rd-party independent reviews
            </label>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
            <div>
              <label className="text-[11px] font-medium text-stone-500">Country / Region</label>
              <select
                value={country}
                onChange={(e) => setCountry(e.target.value)}
                className="mt-1 w-full rounded-xl border border-stone-200 bg-[#F7F7F4] px-3 py-2.5 text-sm text-stone-900 focus:border-stone-900 focus:bg-white focus:outline-none"
              >
                <option>United States</option>
                <option>United Kingdom</option>
                <option>European Union</option>
                <option>India</option>
                <option>Canada</option>
                <option>Australia</option>
                <option>Global</option>
              </select>
            </div>

            <div>
              <label className="text-[11px] font-medium text-stone-500">Currency</label>
              <select
                value={currency}
                onChange={(e) => setCurrency(e.target.value)}
                className="mt-1 w-full rounded-xl border border-stone-200 bg-[#F7F7F4] px-3 py-2.5 text-sm text-stone-900 focus:border-stone-900 focus:bg-white focus:outline-none"
              >
                <option>USD</option>
                <option>EUR</option>
                <option>GBP</option>
                <option>INR</option>
                <option>CAD</option>
                <option>AUD</option>
              </select>
            </div>

            <div>
              <label className="text-[11px] font-medium text-stone-500">Billing Cycle</label>
              <div className="mt-1 grid grid-cols-2 rounded-xl border border-stone-200 bg-[#F7F7F4] p-1">
                {(['MONTHLY', 'ANNUAL'] as BillingCycle[]).map((cycle) => (
                  <button
                    key={cycle}
                    type="button"
                    onClick={() => setBillingCycle(cycle)}
                    className={`rounded-lg py-1.5 text-xs font-semibold transition ${
                      billingCycle === cycle
                        ? 'bg-white text-stone-900 shadow-sm'
                        : 'text-stone-500 hover:text-stone-800'
                    }`}
                  >
                    {cycle === 'MONTHLY' ? 'Monthly' : 'Annual'}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="text-[11px] font-medium text-stone-500">Crawl Depth</label>
              <select
                value={maxPages}
                onChange={(e) => setMaxPages(Number(e.target.value))}
                className="mt-1 w-full rounded-xl border border-stone-200 bg-[#F7F7F4] px-3 py-2.5 text-sm text-stone-900 focus:border-stone-900 focus:bg-white focus:outline-none"
              >
                <option value={4}>4 pages / company</option>
                <option value={6}>6 pages / company</option>
                <option value={8}>8 pages / company</option>
              </select>
            </div>
          </div>

          {error && (
            <div className="mt-5 flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-xs font-medium text-rose-800">
              <AlertCircle className="h-4 w-4 shrink-0" />
              {error}
            </div>
          )}

          <div className="mt-6 flex flex-wrap items-center justify-between gap-4 border-t border-stone-100 pt-5">
            <div className="flex items-center gap-3 text-xs text-stone-500">
              <div className="flex gap-1">
                {[0, 1, 2].map((i) => (
                  <span
                    key={i}
                    className={`h-2 w-6 rounded-full transition ${
                      i < confirmedCount ? 'bg-emerald-500' : 'bg-stone-200'
                    }`}
                  />
                ))}
              </div>
              <span>
                <strong className="text-stone-900">{confirmedCount}/3</strong> websites confirmed
              </span>
            </div>

            <button
              type="submit"
              disabled={!allConfirmed || submitting}
              className="inline-flex items-center gap-2.5 rounded-full bg-stone-900 px-7 py-3.5 text-sm font-semibold text-white shadow-elevated transition hover:-translate-y-0.5 hover:bg-stone-800 disabled:translate-y-0 disabled:cursor-not-allowed disabled:bg-stone-300 disabled:shadow-none"
            >
              {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
              Start Live Verification
              {!submitting && <ArrowRight className="h-4 w-4" />}
            </button>
          </div>
        </section>
      </form>

      {/* Illustrative Verification Mechanics Showcase */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="text-[11px] font-semibold uppercase tracking-widest text-stone-400">
              How VerityAI Thinks
            </div>
            <h3 className="mt-1 text-base font-semibold text-stone-900">
              Why a citation alone is never enough
            </h3>
          </div>
          <span className="rounded-full border border-stone-200 bg-white px-3 py-1 text-[11px] text-stone-500">
            Illustrative mechanics preview · No live prices assumed
          </span>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-soft">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-50 px-2.5 py-0.5 text-[11px] font-semibold text-rose-700">
                <XCircle className="h-3.5 w-3.5" /> Quote Rejected
              </span>
              <span className="font-mono text-[10px] text-stone-400">HALLUCINATION</span>
            </div>
            <p className="mt-3 text-xs font-medium text-stone-800">
              “Free plan includes unlimited SMS globally.”
            </p>
            <p className="mt-2 text-[11px] leading-relaxed text-stone-500">
              Quote string not found in saved SHA-256 snapshot text. Excluded from verdict → downgraded to{' '}
              <strong className="text-stone-700">INSUFFICIENT</strong>.
            </p>
          </div>

          <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-soft">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800">
                <Layers className="h-3.5 w-3.5" /> Clustered: 1
              </span>
              <span className="font-mono text-[10px] text-stone-400">OWNERSHIP DEDUP</span>
            </div>
            <p className="mt-3 text-xs font-medium text-stone-800">
              Capterra + GetApp both list automated workflows.
            </p>
            <p className="mt-2 text-[11px] leading-relaxed text-stone-500">
              Both domains share the same parent owner (Gartner Digital Markets). Counted as{' '}
              <strong className="text-emerald-700">+1 independent source</strong>, not 2.
            </p>
          </div>

          <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-soft">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700">
                <Clock className="h-3.5 w-3.5" /> Stale Flagged
              </span>
              <span className="font-mono text-[10px] text-stone-400">TEMPORAL CHECK</span>
            </div>
            <p className="mt-3 text-xs font-medium text-stone-800">
              2022 blog disagrees with current official pricing page.
            </p>
            <p className="mt-2 text-[11px] leading-relaxed text-stone-500">
              Identified as an <strong className="text-stone-700">outdated source discrepancy</strong>, not an active contradiction.
            </p>
          </div>
        </div>
      </section>
    </div>
  )
}
