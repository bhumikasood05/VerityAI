import { useCallback, useEffect, useState } from 'react'
import { ShieldCheck, Trash2 } from 'lucide-react'
import { api } from './api'
import type { Claim, ResearchRun, SourceSnapshot } from './types'
import { NewAnalysisPage } from './pages/NewAnalysisPage'
import { ComparisonPage } from './pages/ComparisonPage'
import { ClaimsExplorerPage } from './pages/ClaimsExplorerPage'
import { SourcesPage } from './pages/SourcesPage'
import { EvaluationPage } from './pages/EvaluationPage'
import { EvidenceDrawer } from './components/EvidenceDrawer'

type Tab = 'new' | 'matrix' | 'claims' | 'sources' | 'eval'

export default function App() {
  const [tab, setTab] = useState<Tab>('new')
  const [runs, setRuns] = useState<ResearchRun[]>([])
  const [activeRunId, setActiveRunId] = useState<string | null>(null)
  const [claims, setClaims] = useState<Claim[]>([])
  const [sources, setSources] = useState<SourceSnapshot[]>([])
  const [selectedClaim, setSelectedClaim] = useState<Claim | null>(null)

  const activeRun = runs.find((r) => r.id === activeRunId) || null

  const refreshRuns = useCallback(async () => {
    try {
      const list = await api.listRuns()
      setRuns(list)
    } catch {
      // backend starting up
    }
  }, [])

  const refreshRunData = useCallback(async (runId: string) => {
    try {
      const [cls, srcs] = await Promise.all([api.listClaims({ run_id: runId }), api.listSources(runId)])
      setClaims(cls)
      setSources(srcs)
    } catch {
      // keep existing UI state on transient backend hiccup
    }
  }, [])

  useEffect(() => {
    refreshRuns()
  }, [refreshRuns])

  useEffect(() => {
    if (!activeRunId) return
    refreshRunData(activeRunId)
  }, [activeRunId, refreshRunData])

  useEffect(() => {
    if (!activeRun || (activeRun.status !== 'PENDING' && activeRun.status !== 'RUNNING')) return
    const timer = setInterval(async () => {
      try {
        const updated = await api.getRun(activeRun.id)
        setRuns((prev) => prev.map((r) => (r.id === updated.id ? updated : r)))
        if (updated.status === 'COMPLETED' || updated.status === 'FAILED') {
          refreshRunData(updated.id)
        }
      } catch {
        // retry on next poll tick
      }
    }, 2000)
    return () => clearInterval(timer)
  }, [activeRun, refreshRunData])

  const handleRunCreated = (run: ResearchRun) => {
    setRuns((prev) => [run, ...prev])
    setActiveRunId(run.id)
    setTab('matrix')
  }

  const handleDeleteRun = async (id: string) => {
    await api.deleteRun(id)
    setRuns((prev) => prev.filter((r) => r.id !== id))
    if (activeRunId === id) {
      setActiveRunId(null)
      setClaims([])
      setSources([])
    }
  }

  const navItems: Array<{ id: Tab; label: string }> = [
    { id: 'new', label: 'New Research' },
    { id: 'matrix', label: 'Matrix' },
    { id: 'claims', label: 'Claims' },
    { id: 'sources', label: 'Snapshots' },
    { id: 'eval', label: 'Evaluation' },
  ]

  return (
    <div className="min-h-screen bg-[#F8F8F6] text-stone-900">
      {/* Crisp Editorial Top Navigation */}
      <header className="sticky top-0 z-30 border-b border-stone-200/80 bg-[#F8F8F6]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-3.5">
          {/* Brand */}
          <button onClick={() => setTab('new')} className="flex items-center gap-2.5 text-left">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-stone-900 text-white">
              <ShieldCheck className="h-4 w-4" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight text-stone-900">VerityAI</div>
              <div className="text-[10px] leading-none text-stone-500">Evidence-first intelligence</div>
            </div>
          </button>

          {/* Center Nav Pills */}
          <nav className="flex items-center gap-1 rounded-full border border-stone-200 bg-white p-1 shadow-sm">
            {navItems.map((item) => {
              const active = tab === item.id
              return (
                <button
                  key={item.id}
                  onClick={() => setTab(item.id)}
                  className={`rounded-full px-4 py-1.5 text-xs font-medium transition ${
                    active ? 'bg-stone-900 text-white' : 'text-stone-600 hover:text-stone-900'
                  }`}
                >
                  {item.label}
                </button>
              )
            })}
          </nav>

          {/* Right Run Switcher */}
          <div className="flex items-center gap-2">
            {runs.length > 0 && (
              <>
                <select
                  value={activeRunId || ''}
                  onChange={(e) => {
                    const id = e.target.value || null
                    setActiveRunId(id)
                    if (id && (tab === 'new' || tab === 'eval')) setTab('matrix')
                  }}
                  className="max-w-[200px] truncate rounded-full border border-stone-200 bg-white px-3.5 py-1.5 text-xs font-medium text-stone-700 focus:border-stone-900 focus:outline-none"
                >
                  <option value="">Select saved run…</option>
                  {runs.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.title} ({r.stats?.total_claims || 0})
                    </option>
                  ))}
                </select>
                {activeRunId && (
                  <button
                    onClick={() => handleDeleteRun(activeRunId)}
                    title="Delete run"
                    className="rounded-full p-1.5 text-stone-400 hover:bg-rose-50 hover:text-rose-600"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                )}
              </>
            )}
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-7xl px-6 py-8">
        {tab === 'new' && <NewAnalysisPage onRunCreated={handleRunCreated} />}
        {tab === 'matrix' && <ComparisonPage run={activeRun} claims={claims} onSelectClaim={setSelectedClaim} />}
        {tab === 'claims' && <ClaimsExplorerPage run={activeRun} claims={claims} onSelectClaim={setSelectedClaim} />}
        {tab === 'sources' && <SourcesPage sources={sources} />}
        {tab === 'eval' && <EvaluationPage />}
      </main>

      <EvidenceDrawer claim={selectedClaim} onClose={() => setSelectedClaim(null)} />
    </div>
  )
}
