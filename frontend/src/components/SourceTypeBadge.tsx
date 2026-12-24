import type { SourceType } from '../types'

const STYLES: Record<SourceType, { cls: string; label: string }> = {
  OFFICIAL: { cls: 'bg-sky-50 text-sky-800 border-sky-200/80', label: 'Official' },
  THIRD_PARTY: { cls: 'bg-violet-50 text-violet-800 border-violet-200/80', label: '3rd Party' },
  BOTH: { cls: 'bg-stone-900 text-white border-stone-900', label: 'Official + 3rd' },
  NONE: { cls: 'bg-stone-100 text-stone-500 border-stone-200', label: 'No Source' },
}

export function SourceTypeBadge({ sourceType }: { sourceType: SourceType }) {
  const st = STYLES[sourceType] || STYLES.NONE
  return (
    <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium ${st.cls}`}>
      {st.label}
    </span>
  )
}
