import { Info } from 'lucide-react'

export function SimulationBanner({ text }: { text?: string }) {
  return (
    <div className="flex items-center gap-2.5 px-3.5 py-2 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-200 text-xs">
      <Info className="h-4 w-4 shrink-0 text-amber-400" />
      <span>
        {text ||
          'Demo Notice: Fictional/simulated hackathon data is labeled SIMULATED and separated from verified live intelligence. Preliminary risk scores are not proof of criminal activity.'}
      </span>
    </div>
  )
}
