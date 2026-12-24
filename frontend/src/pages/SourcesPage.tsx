import { useState } from 'react'
import { ExternalLink, FileText, Layers, ShieldAlert, X } from 'lucide-react'
import { api } from '../api'
import type { SnapshotContent, SourceSnapshot } from '../types'
import { FreshnessBadge } from '../components/FreshnessBadge'

interface Props {
  sources: SourceSnapshot[]
}

export function SourcesPage({ sources }: Props) {
  const [activeSnapshot, setActiveSnapshot] = useState<SnapshotContent | null>(null)
  const [loadingId, setLoadingId] = useState<string | null>(null)

  const openSnapshot = async (sourceId: string) => {
    setLoadingId(sourceId)
    try {
      const snap = await api.getSnapshotContent(sourceId)
      setActiveSnapshot(snap)
    } finally {
      setLoadingId(null)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <div className="text-[11px] font-semibold uppercase tracking-widest text-stone-400">Immutable Evidence Archive</div>
        <h1 className="mt-1 font-serif text-4xl text-stone-900">
          Source Snapshots <span className="text-2xl text-stone-400">({sources.length})</span>
        </h1>
      </div>

      {sources.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-stone-300 bg-white p-16 text-center text-stone-500">
          No source snapshots archived yet. Launch a research run to collect live pages.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {sources.map((src) => (
            <div key={src.id} className="flex flex-col justify-between rounded-2xl border border-stone-200 bg-white p-5 shadow-soft">
              <div className="space-y-2.5">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="rounded-full bg-stone-900 px-2.5 py-0.5 text-[10px] font-semibold text-white">
                    {src.competitor_name}
                  </span>
                  <span className="rounded-full border border-stone-200 bg-stone-50 px-2.5 py-0.5 text-[10px] font-semibold text-stone-600">
                    {src.source_category}
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-semibold ${
                      src.fetch_status === 'FETCHED'
                        ? 'bg-emerald-50 text-emerald-700'
                        : src.fetch_status === 'BLOCKED'
                        ? 'bg-amber-50 text-amber-800'
                        : 'bg-rose-50 text-rose-700'
                    }`}
                  >
                    {src.fetch_status}
                  </span>
                  <FreshnessBadge status={src.freshness_status} />
                </div>

                <h3 className="text-sm font-semibold text-stone-900">{src.title}</h3>
                <div className="text-xs text-stone-500">
                  {src.publisher} · Published: {src.published_at || 'Unknown'}
                </div>
                <div className="font-mono text-[11px] text-stone-400">
                  SHA-256: {src.content_hash.slice(0, 20)}… · {src.text_length.toLocaleString()} chars
                </div>

                {!src.is_independent_primary && src.dependency_reason && (
                  <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-2.5 text-[11px] text-amber-900">
                    <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                    <span>Dependent source: {src.dependency_reason}</span>
                  </div>
                )}
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-stone-100 pt-3">
                <span className="inline-flex items-center gap-1 font-mono text-[11px] text-stone-400">
                  <Layers className="h-3 w-3" /> {src.dependency_cluster_id || 'unique'}
                </span>
                <div className="flex items-center gap-3">
                  <a
                    href={src.url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-xs font-medium text-stone-500 hover:text-stone-900"
                  >
                    URL <ExternalLink className="h-3 w-3" />
                  </a>
                  {src.fetch_status === 'FETCHED' && (
                    <button
                      onClick={() => openSnapshot(src.id)}
                      disabled={loadingId === src.id}
                      className="inline-flex items-center gap-1.5 rounded-full bg-stone-900 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-stone-800"
                    >
                      <FileText className="h-3 w-3" />
                      {loadingId === src.id ? 'Loading…' : 'Inspect'}
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {activeSnapshot && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-stone-900/40 p-4 backdrop-blur-[2px]"
          onClick={() => setActiveSnapshot(null)}
        >
          <div
            className="flex max-h-[85vh] w-full max-w-4xl flex-col rounded-2xl border border-stone-200 bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between border-b border-stone-200 px-6 py-4">
              <div>
                <h3 className="font-serif text-2xl text-stone-900">{activeSnapshot.title}</h3>
                <p className="mt-0.5 font-mono text-[11px] text-stone-400">
                  SHA-256: {activeSnapshot.content_hash}
                </p>
              </div>
              <button
                onClick={() => setActiveSnapshot(null)}
                className="rounded-full p-1.5 text-stone-400 hover:bg-stone-100 hover:text-stone-900"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <pre className="flex-1 overflow-auto whitespace-pre-wrap bg-[#F8F8F6] p-6 font-mono text-xs leading-relaxed text-stone-700">
              {activeSnapshot.content_text || '(Empty snapshot text)'}
            </pre>
          </div>
        </div>
      )}
    </div>
  )
}
