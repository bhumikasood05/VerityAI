import { Check, X, AlertTriangle, Minus } from 'lucide-react'
import type { Verdict } from '../types'

const CONFIG: Record<
  Verdict,
  { bg: string; text: string; dot: string; border: string; icon: typeof Check; label: string }
> = {
  SUPPORTED: {
    bg: 'bg-emerald-50',
    text: 'text-emerald-800',
    dot: 'bg-emerald-500',
    border: 'border-emerald-200/80',
    icon: Check,
    label: 'Supported',
  },
  CONTRADICTED: {
    bg: 'bg-rose-50',
    text: 'text-rose-800',
    dot: 'bg-rose-500',
    border: 'border-rose-200/80',
    icon: X,
    label: 'Contradicted',
  },
  CONFLICTING: {
    bg: 'bg-amber-50',
    text: 'text-amber-800',
    dot: 'bg-amber-500',
    border: 'border-amber-200/80',
    icon: AlertTriangle,
    label: 'Conflicting',
  },
  INSUFFICIENT: {
    bg: 'bg-stone-100',
    text: 'text-stone-600',
    dot: 'bg-stone-400',
    border: 'border-stone-200',
    icon: Minus,
    label: 'Insufficient',
  },
}

export function VerdictBadge({ verdict }: { verdict: Verdict }) {
  const cfg = CONFIG[verdict] || CONFIG.INSUFFICIENT
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${cfg.bg} ${cfg.text} ${cfg.border}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${cfg.dot}`} />
      {cfg.label}
    </span>
  )
}
