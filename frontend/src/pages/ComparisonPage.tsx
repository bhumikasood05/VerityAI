import { useState } from 'react'
import { Layers, ShieldCheck, FileText, Download } from 'lucide-react'
import type { Claim, ResearchRun } from '../types'
import { VerdictBadge } from '../components/VerdictBadge'
import { SourceTypeBadge } from '../components/SourceTypeBadge'

interface Props {
  run: ResearchRun | null
  claims: Claim[]
  onSelectClaim: (claim: Claim) => void
}

const CATEGORIES = ['PRICING', 'LIMITS', 'AUTOMATION', 'INTEGRATIONS', 'OVERAGE', 'FEATURES']

function exportMarkdownBrief(run: ResearchRun, claims: Claim[]) {
  const lines: string[] = [
    `# VerityAI Evidence Brief — ${run.title}`,
    ``,
    `- **Run ID:** \`${run.id}\``,
    `- **Region / Currency / Billing:** ${run.country} · ${run.currency} · ${run.billing_cycle}`,
    `- **Total Claims:** ${claims.length}`,
    ``,
  ]

  for (const comp of run.competitors) {
    lines.push(`## ${comp.name} (${comp.domain})`)
    lines.push(``)
    const compClaims = claims.filter((c) => c.competitor_id === comp.id)
    if (!compClaims.length) {
      lines.push(`_No claims extracted._\n`)
      continue
    }
    for (const c of compClaims) {
      lines.push(
        `- **[${c.verdict}]** (${c.category} · ${c.source_type} · +${c.supporting_independent_sources}/-${c.contradicting_independent_sources}) ${c.claim_text}`
      )
      lines.push(`  - *Reasoning:* ${c.reasoning}`)
      for (const ev of c.evidences.filter((e) => e.quote_verified).slice(0, 2)) {
        lines.push(`  - *Verified ${ev.stance} Quote:* "${ev.quote}" — ${ev.source_url || ev.source_publisher}`)
      }
    }
    lines.push(``)
  }

  const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `verityai-brief-${run.id}.md`
  a.click()
  URL.revokeObjectURL(url)
}

export function ComparisonPage({ run, claims, onSelectClaim }: Props) {
  const [categoryFilter, setCategoryFilter] = useState<string>('ALL')

  if (!run) {
    return (
      <div className="rounded-3xl border border-dashed border-stone-300 bg-white p-16 text-center shadow-soft">
        <p className="font-serif text-3xl text-stone-800">No active research run</p>
        <p className="mt-2 text-sm text-stone-500">
          Start a new comparison in <strong>New Research</strong> to populate the live matrix.
        </p>
      </div>
    )
  }

  const stats = run.stats
  const comps = run.competitors
  const total = Math.max(1, stats?.total_claims || 0)
  const visibleCategories = CATEGORIES.filter(
    (cat) => (categoryFilter === 'ALL' || categoryFilter === cat) && claims.some((cl) => cl.category === cat)
  )

  return (
    <div className="space-y-7">
      {/* Report Header */}
      <div className="flex flex-wrap items-end justify-between gap-4 border-b border-stone-200 pb-6">
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-widest text-stone-400">
            Comparison Report · {run.country} · {run.currency} · {run.billing_cycle}
          </div>
          <h1 className="mt-1 font-serif text-4xl text-stone-900 sm:text-5xl">{run.title}</h1>
        </div>
        <div className="flex items-center gap-3">
          {(run.status === 'RUNNING' || run.status === 'PENDING') && (
            <div className="min-w-[230px] rounded-xl border border-stone-200 bg-white p-3 shadow-soft">
              <div className="flex justify-between text-xs font-medium text-stone-700">
                <span className="truncate pr-2">{run.progress_message}</span>
                <span className="font-mono">{run.progress_pct}%</span>
              </div>
              <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-stone-100">
                <div
                  className="h-full rounded-full bg-emerald-600 transition-all duration-500"
                  style={{ width: `${run.progress_pct}%` }}
                />
              </div>
            </div>
          )}
          <button
            onClick={() => exportMarkdownBrief(run, claims)}
            disabled={claims.length === 0}
            className="inline-flex items-center gap-2 rounded-full border border-stone-300 bg-white px-4 py-2 text-xs font-semibold text-stone-800 shadow-sm transition hover:border-stone-900 disabled:opacity-40"
          >
            <Download className="h-3.5 w-3.5" />
            Export Brief (.md)
          </button>
        </div>
      </div>

      {/* Explicit banner for archived synthetic demo runs */}
      {run.mode === 'DEMO_BENCHMARK' && (
        <div className="rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
          <strong>Demonstration Data:</strong> This run uses clearly labeled synthetic email-marketing fixtures (<span className="font-mono">ApexMail</span>, <span className="font-mono">PulseSend</span>, <span className="font-mono">RelayBox</span>) executed through the real VerityAI snapshotting, deduplication, quote-verification, and verdict pipeline. It does <strong>not</strong> represent live pricing for real companies.
        </div>
      )}

      {/* Verdict Breakdown Bar & Metrics */}
      {stats && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <div className="rounded-2xl border border-stone-200 bg-white p-5 shadow-soft lg:col-span-7">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold uppercase tracking-widest text-stone-400">Verdict Distribution</span>
              <span className="font-mono text-stone-600">{stats.total_claims} claims verified</span>
            </div>
            <div className="mt-3 flex h-3 w-full overflow-hidden rounded-full bg-stone-100">
              <div className="bg-emerald-500 transition-all" style={{ width: `${(stats.supported / total) * 100}%` }} />
              <div className="bg-rose-500 transition-all" style={{ width: `${(stats.contradicted / total) * 100}%` }} />
              <div className="bg-amber-400 transition-all" style={{ width: `${(stats.conflicting / total) * 100}%` }} />
              <div className="bg-stone-300 transition-all" style={{ width: `${(stats.insufficient / total) * 100}%` }} />
            </div>
            <div className="mt-4 grid grid-cols-4 gap-2 text-xs">
              <div>
                <div className="font-mono text-2xl font-semibold text-emerald-700">{stats.supported}</div>
                <div className="text-stone-500">Supported</div>
              </div>
              <div>
                <div className="font-mono text-2xl font-semibold text-rose-700">{stats.contradicted}</div>
                <div className="text-stone-500">Contradicted</div>
              </div>
              <div>
                <div className="font-mono text-2xl font-semibold text-amber-700">{stats.conflicting}</div>
                <div className="text-stone-500">Conflicting</div>
              </div>
              <div>
                <div className="font-mono text-2xl font-semibold text-stone-600">{stats.insufficient}</div>
                <div className="text-stone-500">Insufficient</div>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3 lg:col-span-5">
            <div className="rounded-2xl border border-stone-200 bg-white p-4 shadow-soft">
              <FileText className="h-4 w-4 text-sky-600" />
              <div className="mt-3 font-mono text-2xl font-semibold text-stone-900">{stats.total_sources}</div>
              <div className="text-[11px] text-stone-500">Snapshots Saved</div>
            </div>
            <div className="rounded-2xl border border-stone-200 bg-white p-4 shadow-soft">
              <ShieldCheck className="h-4 w-4 text-emerald-600" />
              <div className="mt-3 font-mono text-2xl font-semibold text-stone-900">
                {stats.verified_quotes}/{stats.total_quotes}
              </div>
              <div className="text-[11px] text-stone-500">Quotes Verified</div>
            </div>
            <div className="rounded-2xl border border-stone-200 bg-white p-4 shadow-soft">
              <Layers className="h-4 w-4 text-amber-600" />
              <div className="mt-3 font-mono text-2xl font-semibold text-stone-900">{stats.duplicate_clusters}</div>
              <div className="text-[11px] text-stone-500">Dup Clusters</div>
            </div>
          </div>
        </div>
      )}

      {/* Category Jump Filter Pills */}
      <div className="flex flex-wrap gap-1.5">
        {['ALL', ...CATEGORIES].map((cat) => {
          const active = categoryFilter === cat
          return (
            <button
              key={cat}
              onClick={() => setCategoryFilter(cat)}
              className={`rounded-full border px-3.5 py-1.5 text-xs font-medium transition ${
                active
                  ? 'border-stone-900 bg-stone-900 text-white'
                  : 'border-stone-200 bg-white text-stone-600 hover:border-stone-400'
              }`}
            >
              {cat === 'ALL' ? 'All Categories' : cat.charAt(0) + cat.slice(1).toLowerCase()}
            </button>
          )
        })}
      </div>

      {/* Editorial Comparison Matrix */}
      <div className="overflow-x-auto rounded-2xl border border-stone-200 bg-white shadow-soft">
        <table className="w-full min-w-[840px] border-collapse text-left">
          <thead>
            <tr className="border-b border-stone-200 bg-[#F8F8F6]">
              <th className="w-36 p-4 text-[11px] font-semibold uppercase tracking-widest text-stone-500">
                Category
              </th>
              {comps.map((c) => {
                const cClaims = claims.filter((cl) => cl.competitor_id === c.id)
                const ct = Math.max(1, cClaims.length)
                const sup = cClaims.filter((cl) => cl.verdict === 'SUPPORTED').length
                const con = cClaims.filter((cl) => cl.verdict === 'CONTRADICTED').length
                const cnf = cClaims.filter((cl) => cl.verdict === 'CONFLICTING').length
                const ins = cClaims.filter((cl) => cl.verdict === 'INSUFFICIENT').length
                return (
                  <th key={c.id} className="border-l border-stone-200 p-4 align-top">
                    <div className="font-serif text-2xl font-normal text-stone-900">{c.name}</div>
                    <div className="text-[11px] font-medium text-stone-500">{c.domain}</div>
                    <div className="mt-2.5 flex h-1.5 w-full overflow-hidden rounded-full bg-stone-200/70">
                      <div className="bg-emerald-500" style={{ width: `${(sup / ct) * 100}%` }} />
                      <div className="bg-rose-500" style={{ width: `${(con / ct) * 100}%` }} />
                      <div className="bg-amber-400" style={{ width: `${(cnf / ct) * 100}%` }} />
                      <div className="bg-stone-400" style={{ width: `${(ins / ct) * 100}%` }} />
                    </div>
                    <div className="mt-1 font-mono text-[10px] text-stone-400">
                      {sup}✓ · {con}✕ · {cnf}! · {ins}?
                    </div>
                  </th>
                )
              })}
            </tr>
          </thead>
          <tbody>
            {visibleCategories.map((cat) => (
              <tr key={cat} className="border-b border-stone-100 align-top last:border-b-0">
                <td className="p-4 text-[11px] font-semibold uppercase tracking-widest text-stone-500">{cat}</td>
                {comps.map((comp) => {
                  const cellClaims = claims.filter((cl) => cl.competitor_id === comp.id && cl.category === cat)
                  return (
                    <td key={comp.id} className="border-l border-stone-100 p-3">
                      {cellClaims.length === 0 ? (
                        <span className="text-xs italic text-stone-300">—</span>
                      ) : (
                        <div className="space-y-2.5">
                          {cellClaims.map((cl) => (
                            <button
                              key={cl.id}
                              onClick={() => onSelectClaim(cl)}
                              className="w-full rounded-xl border border-stone-200 bg-[#FDFDFC] p-3 text-left transition hover:-translate-y-0.5 hover:border-stone-400 hover:bg-white hover:shadow-sm"
                            >
                              <p className="text-xs leading-relaxed text-stone-800">{cl.claim_text}</p>
                              <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                                <VerdictBadge verdict={cl.verdict} />
                                <SourceTypeBadge sourceType={cl.source_type} />
                                <span className="ml-auto font-mono text-[11px] font-semibold">
                                  <span className="text-emerald-700">+{cl.supporting_independent_sources}</span>
                                  <span className="text-stone-300"> / </span>
                                  <span className="text-rose-700">-{cl.contradicting_independent_sources}</span>
                                </span>
                              </div>
                            </button>
                          ))}
                        </div>
                      )}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
        {claims.length === 0 && (
          <div className="p-12 text-center text-sm text-stone-500">
            {run.status === 'RUNNING' || run.status === 'PENDING'
              ? 'Researching live sources and verifying extracted claims…'
              : 'No claims extracted for this run.'}
          </div>
        )}
      </div>
    </div>
  )
}
