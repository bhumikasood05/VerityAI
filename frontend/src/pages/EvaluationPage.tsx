import { useEffect, useState } from 'react'
import { CheckCircle2, Loader2, Play, XCircle, TrendingUp } from 'lucide-react'
import { api } from '../api'
import type { EvaluationResult } from '../types'

export function EvaluationPage() {
  const [result, setResult] = useState<EvaluationResult | null>(null)
  const [running, setRunning] = useState(false)

  useEffect(() => {
    api.latestEvaluation().then(setResult).catch(() => {})
  }, [])

  const handleRun = async () => {
    setRunning(true)
    try {
      const res = await api.runEvaluation()
      setResult(res)
    } finally {
      setRunning(false)
    }
  }

  const baseline = result?.per_verdict_metrics?._baseline_comparison

  const comparisonRows = result
    ? [
        {
          label: 'Verdict Accuracy',
          verity: result.verdict_accuracy,
          base: baseline?.verdict_accuracy ?? 0.5,
          desc: 'Correctly classifies SUPPORTED, CONTRADICTED, CONFLICTING, INSUFFICIENT.',
        },
        {
          label: 'Hallucination / Quote Rejection',
          verity: result.quote_verification_rate,
          base: baseline?.quote_verification_rate ?? 0.0,
          desc: 'Blocks fabricated quotes that do not exist in saved SHA-256 snapshots.',
        },
        {
          label: 'Source Independence Accuracy',
          verity: result.dedup_accuracy,
          base: baseline?.dedup_accuracy ?? 0.625,
          desc: 'Prevents copied reprints & shared-owner domains from inflating counts.',
        },
        {
          label: 'Freshness Disambiguation',
          verity: result.freshness_disambiguation_rate,
          base: baseline?.freshness_disambiguation_rate ?? 0.0,
          desc: 'Separates stale historical posts from active current contradictions.',
        },
      ]
    : []

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4 border-b border-stone-200 pb-6">
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-widest text-stone-400">
            Deterministic Invariant Regression Suite (8 Cases)
          </div>
          <h1 className="mt-1 font-serif text-4xl text-stone-900 sm:text-5xl">Evaluation Harness</h1>
          <p className="mt-1 max-w-2xl text-sm text-stone-500">
            An <strong>8-case deterministic regression suite</strong> (not a large-scale real-world study) comparing VerityAI against a naive unverified workflow on identical synthetic fixtures.
          </p>
        </div>
        <button
          onClick={handleRun}
          disabled={running}
          className="inline-flex items-center gap-2 rounded-full bg-stone-900 px-6 py-2.5 text-sm font-semibold text-white shadow-soft transition hover:bg-stone-800 disabled:opacity-50"
        >
          {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
          Run Regression Suite
        </button>
      </div>

      {!result && (
        <div className="rounded-3xl border border-dashed border-stone-300 bg-white p-14 text-center">
          <p className="font-serif text-2xl text-stone-800">Ready to benchmark VerityAI</p>
          <p className="mt-1 text-sm text-stone-500">
            Click <strong>Run Head-to-Head Benchmark</strong> above to evaluate all 8 labeled test cases.
          </p>
        </div>
      )}

      {result && (
        <>
          {/* Head-to-Head Proof Card */}
          <div className="rounded-3xl border border-stone-200 bg-white p-6 shadow-soft">
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-emerald-600" />
                <h2 className="text-base font-semibold text-stone-900">
                  VerityAI vs. Basic Unverified LLM Workflow
                </h2>
              </div>
              <div className="flex items-center gap-4 text-[11px] font-medium">
                <span className="inline-flex items-center gap-1.5 text-stone-500">
                  <span className="h-2.5 w-2.5 rounded-full bg-stone-300" /> Basic LLM Baseline
                </span>
                <span className="inline-flex items-center gap-1.5 text-emerald-800">
                  <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" /> VerityAI Engine
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
              {comparisonRows.map((row) => (
                <div key={row.label} className="rounded-2xl border border-stone-100 bg-[#F7F7F4] p-4">
                  <div className="flex items-baseline justify-between gap-2">
                    <span className="text-xs font-semibold text-stone-900">{row.label}</span>
                    <span className="font-mono text-xs">
                      <span className="text-stone-400">{(row.base * 100).toFixed(0)}%</span>
                      <span className="mx-1.5 text-stone-300">→</span>
                      <span className="font-bold text-emerald-700">{(row.verity * 100).toFixed(0)}%</span>
                    </span>
                  </div>
                  <div className="mt-3 space-y-1.5">
                    <div className="h-2 w-full overflow-hidden rounded-full bg-stone-200">
                      <div className="h-full rounded-full bg-stone-400" style={{ width: `${row.base * 100}%` }} />
                    </div>
                    <div className="h-2.5 w-full overflow-hidden rounded-full bg-emerald-100">
                      <div className="h-full rounded-full bg-emerald-500" style={{ width: `${row.verity * 100}%` }} />
                    </div>
                  </div>
                  <p className="mt-2.5 text-[11px] leading-relaxed text-stone-500">{row.desc}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Case-by-case table */}
          <div className="overflow-x-auto rounded-2xl border border-stone-200 bg-white shadow-soft">
            <table className="w-full min-w-[780px] text-left text-xs">
              <thead className="border-b border-stone-200 bg-[#F8F8F6] text-[10px] font-semibold uppercase tracking-widest text-stone-500">
                <tr>
                  <th className="p-4">Test Case</th>
                  <th className="p-4">Expected</th>
                  <th className="p-4">Predicted</th>
                  <th className="p-4">Ind. Counts</th>
                  <th className="p-4">Quotes</th>
                  <th className="p-4">Result</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stone-100">
                {result.case_results.map((c) => {
                  const ok = c.verdict_match && c.dedup_match && c.quotes_check_ok
                  return (
                    <tr key={c.id} className="hover:bg-stone-50/60">
                      <td className="p-4">
                        <div className="font-semibold text-stone-900">{c.name}</div>
                        <div className="mt-0.5 text-stone-500">{c.reasoning}</div>
                      </td>
                      <td className="p-4 font-mono text-stone-600">{c.expected_verdict}</td>
                      <td className="p-4 font-mono font-semibold text-stone-900">{c.predicted_verdict}</td>
                      <td className="p-4 font-mono text-stone-600">{c.predicted_counts}</td>
                      <td className="p-4 font-medium">{c.quotes_check_ok ? 'PASS' : 'FAIL'}</td>
                      <td className="p-4">
                        {ok ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 font-semibold text-emerald-700">
                            <CheckCircle2 className="h-3.5 w-3.5" /> PASS
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 font-semibold text-rose-700">
                            <XCircle className="h-3.5 w-3.5" /> FAIL
                          </span>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
