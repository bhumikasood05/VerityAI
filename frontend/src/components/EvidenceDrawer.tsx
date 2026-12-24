import { X, ExternalLink, ShieldCheck, ShieldAlert, Clock, Layers, CheckCircle2, AlertTriangle } from 'lucide-react'
import type { Claim } from '../types'
import { VerdictBadge } from './VerdictBadge'
import { SourceTypeBadge } from './SourceTypeBadge'
import { FreshnessBadge } from './FreshnessBadge'

interface Props {
  claim: Claim | null
  onClose: () => void
}

export function EvidenceDrawer({ claim, onClose }: Props) {
  if (!claim) return null

  const verifiedCount = claim.evidences.filter((e) => e.quote_verified).length
  const auditChecks = [
    {
      label: 'Quote Exists',
      ok: verifiedCount > 0,
      detail: verifiedCount > 0 ? `${verifiedCount} exact/normalized match` : 'No verified quote',
    },
    {
      label: 'Source Independence',
      ok: claim.supporting_independent_sources > 0 || claim.contradicting_independent_sources > 0,
      detail: `+${claim.supporting_independent_sources} / -${claim.contradicting_independent_sources} clusters`,
    },
    {
      label: 'Freshness Status',
      ok: claim.freshness_status === 'CURRENT',
      detail: claim.freshness_status,
    },
    {
      label: 'Claim Objectivity',
      ok: claim.claim_nature !== 'SUPERLATIVE',
      detail: claim.claim_nature,
    },
  ]

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-stone-900/30 backdrop-blur-[2px]" onClick={onClose}>
      <div
        className="flex h-full w-full max-w-2xl flex-col border-l border-stone-200 bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between border-b border-stone-200 px-6 py-5">
          <div className="space-y-2 pr-4">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-stone-900 px-2.5 py-0.5 text-[11px] font-medium text-white">
                {claim.competitor_name}
              </span>
              <span className="rounded-full border border-stone-200 bg-stone-50 px-2.5 py-0.5 text-[11px] font-medium text-stone-600">
                {claim.category}
              </span>
              <span className="font-mono text-[11px] text-stone-400">{claim.id}</span>
            </div>
            <h2 className="font-serif text-2xl leading-snug text-stone-900">{claim.claim_text}</h2>
          </div>
          <button
            onClick={onClose}
            className="rounded-full p-2 text-stone-400 transition hover:bg-stone-100 hover:text-stone-900"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 space-y-6 overflow-y-auto px-6 py-6">
          {/* Four separate verification fields */}
          <div className="grid grid-cols-2 gap-3 rounded-2xl border border-stone-200 bg-[#F7F7F4] p-4 sm:grid-cols-4">
            <div>
              <div className="text-[10px] font-semibold uppercase tracking-widest text-stone-400">Verdict</div>
              <div className="mt-2">
                <VerdictBadge verdict={claim.verdict} />
              </div>
            </div>
            <div>
              <div className="text-[10px] font-semibold uppercase tracking-widest text-stone-400">Source Type</div>
              <div className="mt-2">
                <SourceTypeBadge sourceType={claim.source_type} />
              </div>
            </div>
            <div>
              <div className="text-[10px] font-semibold uppercase tracking-widest text-stone-400">Supporting Ind.</div>
              <div className="mt-1 font-mono text-2xl font-semibold text-emerald-700">
                +{claim.supporting_independent_sources}
              </div>
            </div>
            <div>
              <div className="text-[10px] font-semibold uppercase tracking-widest text-stone-400">Contradicting Ind.</div>
              <div className="mt-1 font-mono text-2xl font-semibold text-rose-700">
                -{claim.contradicting_independent_sources}
              </div>
            </div>
          </div>

          {/* 4-Step Audit Checklist */}
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
            {auditChecks.map((ch) => (
              <div key={ch.label} className="rounded-xl border border-stone-200 bg-white p-3">
                <div className="flex items-center gap-1.5 text-[11px] font-semibold text-stone-800">
                  {ch.ok ? (
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                  ) : (
                    <AlertTriangle className="h-3.5 w-3.5 text-amber-500" />
                  )}
                  {ch.label}
                </div>
                <div className="mt-1 font-mono text-[10px] text-stone-500">{ch.detail}</div>
              </div>
            ))}
          </div>

          {/* Reasoning & Freshness */}
          <div className="space-y-3 rounded-2xl border border-stone-200 bg-white p-5 shadow-soft">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold uppercase tracking-widest text-stone-500">
                Verification Reasoning
              </h3>
              <FreshnessBadge status={claim.freshness_status} />
            </div>
            <p className="text-sm leading-relaxed text-stone-700">{claim.reasoning}</p>
            {claim.outdated_vs_contradiction_note && (
              <div className="flex gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                <Clock className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                <span>{claim.outdated_vs_contradiction_note}</span>
              </div>
            )}
            <div className="grid grid-cols-2 gap-x-4 gap-y-2 border-t border-stone-100 pt-3 text-xs text-stone-600 sm:grid-cols-3">
              <div><span className="text-stone-400">Plan:</span> {claim.plan_tier || 'Any'}</div>
              <div><span className="text-stone-400">Region:</span> {claim.country || '—'}</div>
              <div><span className="text-stone-400">Billing:</span> {claim.billing_cycle || '—'}</div>
              <div><span className="text-stone-400">Currency:</span> {claim.currency || '—'}</div>
              <div><span className="text-stone-400">Tier:</span> {claim.contact_or_sending_tier || '—'}</div>
              <div><span className="text-stone-400">Nature:</span> {claim.claim_nature}</div>
            </div>
          </div>

          {/* Evidence Passages */}
          <div className="space-y-3">
            <h3 className="text-xs font-semibold uppercase tracking-widest text-stone-500">
              Evidence Passages ({claim.evidences.length})
            </h3>
            {claim.evidences.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-stone-300 bg-stone-50 p-8 text-center text-sm text-stone-500">
                No verified passages retrieved from saved snapshots for this claim.
              </div>
            ) : (
              claim.evidences.map((ev) => (
                <div
                  key={ev.id}
                  className={`rounded-2xl border p-4 ${
                    ev.stance === 'SUPPORTING'
                      ? 'border-emerald-200 bg-emerald-50/40'
                      : ev.stance === 'CONTRADICTING'
                      ? 'border-rose-200 bg-rose-50/40'
                      : 'border-stone-200 bg-stone-50'
                  }`}
                >
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${
                          ev.stance === 'SUPPORTING'
                            ? 'bg-emerald-600 text-white'
                            : ev.stance === 'CONTRADICTING'
                            ? 'bg-rose-600 text-white'
                            : 'bg-stone-600 text-white'
                        }`}
                      >
                        {ev.stance}
                      </span>
                      <span className="text-[11px] font-medium text-stone-500">{ev.source_category}</span>
                      {ev.quote_verified ? (
                        <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-white px-2 py-0.5 text-[11px] font-medium text-emerald-700">
                          <ShieldCheck className="h-3 w-3" /> Verified ({ev.quote_match_method})
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full border border-rose-200 bg-white px-2 py-0.5 text-[11px] font-medium text-rose-700">
                          <ShieldAlert className="h-3 w-3" /> Unverified
                        </span>
                      )}
                      {ev.is_outdated && (
                        <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                          Stale Source
                        </span>
                      )}
                    </div>
                    <span className="inline-flex items-center gap-1 font-mono text-[11px] text-stone-400">
                      <Layers className="h-3 w-3" /> {ev.dependency_cluster_id || 'unique'}
                    </span>
                  </div>

                  <blockquote className="my-2.5 border-l-2 border-stone-400 pl-3.5 text-sm italic leading-relaxed text-stone-800">
                    “{ev.quote}”
                  </blockquote>
                  {ev.rationale && <p className="text-xs text-stone-600">{ev.rationale}</p>}

                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-stone-200/70 pt-2.5 text-xs text-stone-500">
                    <span>
                      {ev.source_publisher || ev.source_title}
                      {ev.source_date ? ` · ${ev.source_date}` : ' · Date unknown'}
                    </span>
                    {ev.source_url && (
                      <a
                        href={ev.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 font-medium text-stone-900 underline decoration-stone-300 underline-offset-2 hover:decoration-stone-900"
                      >
                        Open source <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
