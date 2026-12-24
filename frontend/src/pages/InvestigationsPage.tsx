import { useEffect, useState } from 'react'
import {
  Bot,
  CheckCircle2,
  Clock,
  Cpu,
  Play,
  Terminal,
} from 'lucide-react'
import { apiFetch } from '@/lib/api'
import type { Complaint, Investigation } from '@/lib/types'
import { formatDateTime } from '@/lib/utils'
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Progress,
  Select,
} from '@/components/ui'
import { RiskBadge } from '@/components/RiskBadge'
import { SimulationBanner } from '@/components/SimulationBanner'
import { PageLoader } from '@/components/LoadingScreen'

interface EngineStatus {
  ollama: { available: boolean; reason: string; base_url: string; models: string[] }
  nlp: { spacy_installed: boolean; spacy_model_loaded: boolean; sklearn_classifier_ready: boolean; mode: string }
  agents: { step: number; name: string; role: string }[]
}

export function InvestigationsPage() {
  const [investigations, setInvestigations] = useState<Investigation[]>([])
  const [complaints, setComplaints] = useState<Complaint[]>([])
  const [engine, setEngine] = useState<EngineStatus | null>(null)
  const [selectedComplaintId, setSelectedComplaintId] = useState<string>('')
  const [activeInv, setActiveInv] = useState<Investigation | null>(null)
  const [useOllama, setUseOllama] = useState(true)
  const [running, setRunning] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = async () => {
    setLoading(true)
    try {
      const [invs, comps, eng] = await Promise.all([
        apiFetch<Investigation[]>('/api/investigations'),
        apiFetch<Complaint[]>('/api/complaints'),
        apiFetch<EngineStatus>('/api/investigations/engine-status'),
      ])
      setInvestigations(invs)
      setComplaints(comps)
      setEngine(eng)
      if (!selectedComplaintId && comps.length > 0) setSelectedComplaintId(String(comps[0].id))
      if (!activeInv && invs.length > 0) setActiveInv(invs[0])
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const runOrchestrator = async () => {
    if (!selectedComplaintId) return
    setRunning(true)
    setError(null)
    try {
      const inv = await apiFetch<Investigation>('/api/investigations/run', {
        method: 'POST',
        body: JSON.stringify({ complaint_id: Number(selectedComplaintId), use_ollama: useOllama }),
      })
      setActiveInv(inv)
      const list = await apiFetch<Investigation[]>('/api/investigations')
      setInvestigations(list)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setRunning(false)
    }
  }

  if (loading && !engine) return <PageLoader label="Initializing multi-agent orchestrator..." />

  return (
    <div className="space-y-5">
      <SimulationBanner text="Local-first Multi-Agent AI Orchestrator: Uses local Ollama LLM when available; cleanly falls back to deterministic rule-based synthesis so confidential complaint data never leaves the premises." />

      {error && (
        <div className="px-4 py-2.5 rounded-lg bg-red-500/15 border border-red-500/40 text-red-200 text-xs">{error}</div>
      )}

      {/* Orchestrator Control Bar */}
      <Card className="border-cyber-blue/30">
        <CardContent className="p-5 flex flex-wrap items-end justify-between gap-4">
          <div className="flex-1 min-w-[260px]">
            <div className="flex items-center gap-2 mb-2">
              <Cpu className="h-4 w-4 text-cyber-blue" />
              <span className="text-xs font-semibold uppercase tracking-wider text-cyber-blue">
                AI Orchestrator Launch Console
              </span>
              <Badge variant={engine?.ollama.available ? 'emerald' : 'amber'}>
                Ollama: {engine?.ollama.available ? `Online (${engine.ollama.models.length} models)` : 'Offline — Local Fallback Active'}
              </Badge>
              <Badge variant="blue">NLP: {engine?.nlp.mode}</Badge>
            </div>
            <Select
              value={selectedComplaintId}
              onChange={(e) => setSelectedComplaintId(e.target.value)}
            >
              {complaints.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.case_number} — {c.title} ({c.risk_level})
                </option>
              ))}
            </Select>
          </div>
          <div className="flex items-center gap-3">
            <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={useOllama}
                onChange={(e) => setUseOllama(e.target.checked)}
                className="rounded border-navy-600 bg-navy-950 text-cyber-accent"
              />
              Prefer Local Ollama LLM
            </label>
            <Button onClick={runOrchestrator} disabled={running || !selectedComplaintId}>
              <Play className="h-4 w-4" />
              {running ? 'Executing 6 Agents...' : 'Run 6-Agent Investigation'}
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Main Split View */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        {/* Left: Investigation History */}
        <Card className="xl:col-span-1">
          <CardHeader>
            <CardTitle>Execution History ({investigations.length})</CardTitle>
          </CardHeader>
          <CardContent className="p-0 max-h-[680px] overflow-y-auto divide-y divide-navy-700/60">
            {investigations.map((inv) => (
              <button
                key={inv.id}
                onClick={() => setActiveInv(inv)}
                className={`w-full text-left p-4 transition-colors ${
                  activeInv?.id === inv.id
                    ? 'bg-cyber-accent/15 border-l-2 border-cyber-blue'
                    : 'hover:bg-navy-850/60'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-semibold text-cyber-blue">{inv.investigation_code}</span>
                  <RiskBadge level={inv.risk_level} score={inv.risk_score} />
                </div>
                <p className="text-xs font-medium text-slate-100 mt-1 truncate">{inv.complaint_title || inv.case_number}</p>
                <div className="flex items-center gap-2 mt-1.5 text-[10px] text-slate-400">
                  <span>{inv.llm_provider}</span>
                  <span>·</span>
                  <span>{formatDateTime(inv.started_at)}</span>
                  {inv.is_simulated && <Badge variant="amber" className="text-[9px]">SIM</Badge>}
                </div>
              </button>
            ))}
            {investigations.length === 0 && (
              <p className="p-6 text-xs text-slate-400 text-center">Run your first multi-agent investigation above.</p>
            )}
          </CardContent>
        </Card>

        {/* Right: Active Agent Pipeline */}
        <div className="xl:col-span-2 space-y-4">
          {activeInv ? (
            <>
              <Card>
                <CardHeader className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <CardTitle className="flex items-center gap-2">
                      <Bot className="h-4 w-4 text-cyber-blue" />
                      {activeInv.investigation_code} — {activeInv.case_number}
                    </CardTitle>
                    <p className="text-xs text-slate-400 mt-0.5">{activeInv.complaint_title}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant={activeInv.llm_provider === 'ollama' ? 'emerald' : 'blue'}>
                      {activeInv.llm_provider} ({activeInv.llm_model})
                    </Badge>
                    <RiskBadge level={activeInv.risk_level} score={activeInv.risk_score} />
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <div className="flex justify-between text-xs mb-1.5">
                      <span className="text-slate-400">Orchestration Progress</span>
                      <span className="font-mono text-cyber-blue">{activeInv.progress_percent}%</span>
                    </div>
                    <Progress value={activeInv.progress_percent} />
                  </div>

                  {/* 6 Specialized Agent Cards */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {activeInv.agent_steps.map((st) => (
                      <div key={st.step} className="p-3.5 rounded-xl bg-navy-950/75 border border-navy-700/80 space-y-2">
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <div className="text-[10px] uppercase tracking-wider text-cyber-blue font-semibold">
                              Agent {st.step} · {st.role}
                            </div>
                            <div className="text-sm font-semibold text-white mt-0.5">{st.agent_name}</div>
                          </div>
                          <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
                        </div>
                        <p className="text-xs text-slate-300 leading-relaxed">{st.summary}</p>
                        <div className="flex items-center gap-2 text-[10px] text-slate-500 font-mono">
                          <Clock className="h-3 w-3" /> {st.duration_ms} ms
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              {/* Executive Summary */}
              {activeInv.executive_summary && (
                <Card>
                  <CardHeader>
                    <CardTitle>Synthesized Investigation Brief</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <pre className="text-xs text-slate-200 whitespace-pre-wrap font-sans leading-relaxed bg-navy-950/70 p-4 rounded-lg border border-cyber-blue/20">
                      {activeInv.executive_summary}
                    </pre>
                  </CardContent>
                </Card>
              )}

              {/* Activity Logs */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Terminal className="h-4 w-4 text-cyan-400" />
                    Agent Activity Audit Trace
                  </CardTitle>
                </CardHeader>
                <CardContent className="p-3 bg-navy-950/90 max-h-56 overflow-y-auto font-mono text-[11px] space-y-1.5">
                  {activeInv.activity_logs.map((log, i) => (
                    <div key={i} className="flex gap-2.5">
                      <span className="text-slate-500 shrink-0">{log.timestamp.slice(11, 19)}</span>
                      <span className="text-cyber-blue shrink-0">[{log.agent}]</span>
                      <span className="text-slate-300">{log.message}</span>
                    </div>
                  ))}
                </CardContent>
              </Card>
            </>
          ) : (
            <Card className="p-10 text-center text-slate-400 text-sm">
              Select an investigation from history or launch a new 6-agent run.
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}
