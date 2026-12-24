import { Shield } from 'lucide-react'

export function LoadingScreen({ message = 'Initializing NETRATRACE Command Centre...' }: { message?: string }) {
  return (
    <div className="min-h-screen bg-navy-950 cyber-grid-bg flex flex-col items-center justify-center p-6">
      <div className="relative flex items-center justify-center mb-6">
        <div className="absolute h-24 w-24 rounded-full border border-cyber-blue/30 animate-ping" />
        <div className="h-16 w-16 rounded-2xl bg-gradient-to-br from-cyber-accent to-cyan-500 flex items-center justify-center shadow-glow">
          <Shield className="h-9 w-9 text-white" />
        </div>
      </div>
      <h1 className="text-2xl font-extrabold tracking-[0.2em] text-white">NETRATRACE</h1>
      <p className="text-xs text-cyber-blue/90 tracking-widest uppercase mt-1">
        TN Police Hackathon 2026 · Cyber Intelligence
      </p>
      <p className="text-sm text-slate-400 mt-5 animate-pulse">{message}</p>
    </div>
  )
}

export function PageLoader({ label = 'Loading intelligence data...' }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-slate-400">
      <div className="h-9 w-9 rounded-full border-2 border-navy-600 border-t-cyber-blue animate-spin mb-3" />
      <span className="text-xs tracking-wide">{label}</span>
    </div>
  )
}
