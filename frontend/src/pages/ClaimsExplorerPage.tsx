import { useMemo, useState } from 'react'
import { Search, ArrowUpRight } from 'lucide-react'
import type { Claim, ResearchRun } from '../types'
import { VerdictBadge } from '../components/VerdictBadge'
import { SourceTypeBadge } from '../components/SourceTypeBadge'
import { FreshnessBadge } from '../components/FreshnessBadge'

interface Props {
  run: ResearchRun | null
  claims: Claim[]
  onSelectClaim: (claim: Claim) => void
}

const VERDICTS = ['', 'SUPPORTED', 'CONTRADICTED', 'CONFLICTING', 'INSUFFICIENT']

export function ClaimsExplorerPage({ run, claims, onSelectClaim }: Props) {
  const [search, setSearch] = useState('')
  const [verdictFilter, setVerdictFilter] = useState('')
  const [compFilter, setCompFilter] = useState('')

  const filtered = useMemo(() => {
    return claims.filter((c) => {
      if (verdictFilter && c.verdict !== verdictFilter) return false
      if (compFilter && c.competitor_id !== compFilter) return false
      if (search && !c.claim_text.toLowerCase().includes(search.toLowerCase())) return false
      return true
    })
  }, [claims, search, verdictFilter, compFilter])

  if (!run) {
    return (
      <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-16 text-center text-stone-500">
        Select a research run to inspect atomic claims.
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <div className="text-[11px] font-semibold uppercase tracking-widest text-stone-400">Claim Audit Log</div>
        <h1 className="mt-1 font-serif text-4xl text-stone-900">Claims Explorer</h1>
      </div>

      {/* Pill Filter Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5">
          {VERDICTS.map((v) => {
            const count = v ? claims.filter((c) => c.verdict === v).length : claims.length
            const active = verdictFilter === v
            return (
              <button
                key={v || 'ALL'}
                onClick={() => setVerdictFilter(v)}
                className={`rounded-full border px-3.5 py-1.5 text-xs font-medium transition ${
                  active
                    ? 'border-stone-900 bg-stone-900 text-white'
                    : 'border-stone-200 bg-white text-stone-600 hover:border-stone-400'
                }`}
              >
                {v ? v.charAt(0) + v.slice(1).toLowerCase() : 'All'}{' '}
                <span className={`ml-1 font-mono ${active ? 'text-stone-300' : 'text-stone-400'}`}>{count}</span>
              </button>
            )
          })}
        </div>

        <div className="flex items-center gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-stone-400" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search claims…"
              className="rounded-full border border-stone-200 bg-white py-1.5 pl-8 pr-4 text-xs text-stone-900 focus:border-stone-900 focus:outline-none"
            />
          </div>
          <select
            value={compFilter}
            onChange={(e) => setCompFilter(e.target.value)}
            className="rounded-full border border-stone-200 bg-white px-3.5 py-1.5 text-xs text-stone-700 focus:border-stone-900 focus:outline-none"
          >
            <option value="">All competitors</option>
            {run.competitors.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="overflow-x-auto rounded-2xl border border-stone-200 bg-white shadow-soft">
        <table className="w-full min-w-[900px] text-left text-sm">
          <thead className="border-b border-stone-200 bg-[#F8F8F6] text-[10px] font-semibold uppercase tracking-widest text-stone-500">
            <tr>
              <th className="p-4">Competitor</th>
              <th className="p-4">Atomic Claim</th>
              <th className="p-4">Verdict</th>
              <th className="p-4">Source Type</th>
              <th className="p-4 text-center">Ind. Counts</th>
              <th className="p-4">Freshness</th>
              <th className="p-4"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-stone-100">
            {filtered.map((cl) => (
              <tr
                key={cl.id}
                onClick={() => onSelectClaim(cl)}
                className="cursor-pointer transition hover:bg-stone-50"
              >
                <td className="p-4 font-semibold text-stone-900">
                  {cl.competitor_name}
                  <div className="text-[11px] font-normal text-stone-400">{cl.category}</div>
                </td>
                <td className="max-w-md p-4 text-xs leading-relaxed text-stone-700">
                  {cl.claim_text}
                  {cl.outdated_vs_contradiction_note && (
                    <div className="mt-1 text-[11px] font-medium text-amber-700">
                      {cl.outdated_vs_contradiction_note}
                    </div>
                  )}
                </td>
                <td className="p-4"><VerdictBadge verdict={cl.verdict} /></td>
                <td className="p-4"><SourceTypeBadge sourceType={cl.source_type} /></td>
                <td className="p-4 text-center font-mono text-xs font-semibold">
                  <span className="text-emerald-700">+{cl.supporting_independent_sources}</span>
                  <span className="mx-1 text-stone-300">/</span>
                  <span className="text-rose-700">-{cl.contradicting_independent_sources}</span>
                </td>
                <td className="p-4"><FreshnessBadge status={cl.freshness_status} /></td>
                <td className="p-4 text-right text-stone-400">
                  <ArrowUpRight className="inline h-4 w-4" />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {filtered.length === 0 && (
          <div className="p-10 text-center text-sm text-stone-400">No claims match the current filters.</div>
        )}
      </div>
    </div>
  )
}
