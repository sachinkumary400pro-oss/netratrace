import { cn, riskBarColor, riskColorClasses } from '@/lib/utils'

export function RiskBadge({ level, score }: { level: string; score?: number }) {
  const lvl = (level || 'LOW').toUpperCase()
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 px-2.5 py-0.5 text-[11px] font-semibold rounded-full border tracking-wide',
        riskColorClasses(lvl)
      )}
    >
      <span
        className={cn(
          'h-1.5 w-1.5 rounded-full',
          lvl === 'CRITICAL'
            ? 'bg-red-400 animate-pulse'
            : lvl === 'HIGH'
              ? 'bg-amber-400'
              : lvl === 'MEDIUM'
                ? 'bg-sky-400'
                : 'bg-emerald-400'
        )}
      />
      {lvl}
      {typeof score === 'number' ? ` · ${score.toFixed(0)}` : ''}
    </span>
  )
}

export function RiskMeter({ score, level }: { score: number; level: string }) {
  const clamped = Math.max(0, Math.min(100, score || 0))
  return (
    <div className="flex items-center gap-2 min-w-[110px]">
      <div className="h-1.5 flex-1 rounded-full bg-navy-950 overflow-hidden border border-navy-700">
        <div className={cn('h-full rounded-full transition-all duration-300', riskBarColor(level))} style={{ width: `${clamped}%` }} />
      </div>
      <span className="text-xs font-mono text-slate-300 w-8 text-right">{clamped.toFixed(0)}</span>
    </div>
  )
}
