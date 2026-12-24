import { Clock } from 'lucide-react'

export function FreshnessBadge({ status }: { status: string }) {
  const s = (status || 'UNKNOWN').toUpperCase()
  const style =
    s === 'CURRENT'
      ? 'text-emerald-700 bg-emerald-50/70 border-emerald-200/70'
      : s === 'STALE'
      ? 'text-amber-800 bg-amber-50 border-amber-200'
      : s === 'MIXED'
      ? 'text-orange-800 bg-orange-50 border-orange-200'
      : 'text-stone-500 bg-stone-100 border-stone-200'

  const label = s.charAt(0) + s.slice(1).toLowerCase()

  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium ${style}`}>
      <Clock className="h-3 w-3" />
      {label}
    </span>
  )
}
