import React, { useEffect, useState } from 'react'
import {
  Bell,
  Clock,
  Link2,
  Play,
  Plus,
  Power,
  Radar,
} from 'lucide-react'
import { apiFetch } from '@/lib/api'
import type { AlertItem, DuplicateIndicator, PatrolRun, PatrolSource } from '@/lib/types'
import { formatDateTime } from '@/lib/utils'
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Label,
  Modal,
  Select,
  Textarea,
} from '@/components/ui'
import { RiskBadge } from '@/components/RiskBadge'
import { SimulationBanner } from '@/components/SimulationBanner'
import { PageLoader } from '@/components/LoadingScreen'

interface PatrolOverview {
  sources: PatrolSource[]
  runs: PatrolRun[]
  duplicates: DuplicateIndicator[]
  alerts: AlertItem[]
}

export function PatrolPage() {
  const [data, setData] = useState<PatrolOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [running, setRunning] = useState(false)
  const [urlBatch, setUrlBatch] = useState('')
  const [showAddSource, setShowAddSource] = useState(false)
  const [toast, setToast] = useState<string | null>(null)

  // Add source fields
  const [srcName, setSrcName] = useState('')
  const [srcType, setSrcType] = useState('public_feed')
  const [srcUrl, setSrcUrl] = useState('')
  const [srcInterval, setSrcInterval] = useState('60')
  const [srcDesc, setSrcDesc] = useState('')

  const load = () => {
    setLoading(true)
    apiFetch<PatrolOverview>('/api/patrol/overview')
      .then(setData)
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    load()
  }, [])

  const runPatrol = async (sourceId?: number) => {
    setRunning(true)
    setToast(null)
    try {
      const urls = urlBatch
        .split('\n')
        .map((u) => u.trim())
        .filter(Boolean)
      const res = await apiFetch<any>('/api/patrol/run', {
        method: 'POST',
        body: JSON.stringify({ source_id: sourceId || null, urls: sourceId ? [] : urls }),
      })
      setToast(`Patrol ${res.run_code} completed: ${res.urls_analyzed} URL(s) analysed, ${res.duplicates_detected} duplicate indicator(s), ${res.alerts_created} alert(s) created.`)
      setUrlBatch('')
      load()
    } catch (e: any) {
      setToast(`Error: ${e.message}`)
    } finally {
      setRunning(false)
    }
  }

  const toggleSource = async (id: number) => {
    await apiFetch(`/api/patrol/sources/${id}/toggle`, { method: 'PATCH' })
    load()
  }

  const createSource = async (e: React.FormEvent) => {
    e.preventDefault()
    await apiFetch('/api/patrol/sources', {
      method: 'POST',
      body: JSON.stringify({
        name: srcName,
        source_type: srcType,
        source_url: srcUrl || null,
        schedule_interval_minutes: Number(srcInterval) || 60,
        description: srcDesc,
      }),
    })
    setShowAddSource(false)
    setSrcName('')
    setSrcUrl('')
    setSrcDesc('')
    load()
  }

  if (loading && !data) return <PageLoader label="Loading cyber patrol telemetry..." />

  return (
    <div className="space-y-5">
      <SimulationBanner text="Automated Cyber Patrolling monitors authorised intelligence sources and submitted suspicious URLs. Simulated hackathon feeds are clearly tagged SIMULATED." />

      {toast && (
        <div className="px-4 py-2.5 rounded-lg bg-sky-500/15 border border-sky-500/40 text-sky-200 text-xs">{toast}</div>
      )}

      {/* Manual URL Patrol Trigger */}
      <Card className="border-cyber-blue/30">
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <Radar className="h-4 w-4 text-cyber-blue" />
            On-Demand Cyber Patrol & Batch URL Inspection
          </CardTitle>
          <Button size="sm" variant="secondary" onClick={() => setShowAddSource(true)}>
            <Plus className="h-3.5 w-3.5" /> Add Intel Source
          </Button>
        </CardHeader>
        <CardContent className="space-y-3">
          <Textarea
            rows={3}
            value={urlBatch}
            onChange={(e) => setUrlBatch(e.target.value)}
            placeholder="Paste one suspicious URL per line (or leave empty to patrol the simulated TN Cyber Watchlist)..."
            className="font-mono text-xs"
          />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-[11px] text-slate-400">
              Automatically detects duplicate cross-case indicators and emits alerts for HIGH/CRITICAL findings.
            </span>
            <Button onClick={() => runPatrol()} disabled={running}>
              <Play className="h-4 w-4" />
              {running ? 'Running Patrol Sweep...' : 'Execute Patrol Sweep'}
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Sources */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {data?.sources.map((s) => (
          <Card key={s.id} className="p-4 flex flex-col justify-between gap-3">
            <div>
              <div className="flex items-start justify-between gap-2">
                <h4 className="text-sm font-semibold text-white">{s.name}</h4>
                <Badge variant={s.is_active ? 'emerald' : 'default'}>
                  {s.is_active ? 'ACTIVE' : 'PAUSED'}
                </Badge>
              </div>
              <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">{s.description || 'Monitoring source'}</p>
              <div className="flex flex-wrap gap-2 mt-3 text-[10px] text-slate-400 font-mono">
                <span className="flex items-center gap-1"><Clock className="h-3 w-3" /> Every {s.schedule_interval_minutes}m</span>
                <span>Checked: {s.items_checked}</span>
                <span>Alerts: {s.alerts_generated}</span>
                {s.is_simulated && <Badge variant="amber" className="text-[9px]">SIMULATED</Badge>}
              </div>
            </div>
            <div className="flex items-center justify-between pt-2 border-t border-navy-700/60">
              <Button size="sm" variant="outline" onClick={() => toggleSource(s.id)}>
                <Power className="h-3 w-3" /> {s.is_active ? 'Pause' : 'Enable'}
              </Button>
              <Button size="sm" onClick={() => runPatrol(s.id)} disabled={running}>
                <Play className="h-3 w-3" /> Run Now
              </Button>
            </div>
          </Card>
        ))}
      </div>

      {/* Duplicate Indicators & Alert Queue */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Link2 className="h-4 w-4 text-amber-400" />
              Duplicate Suspicious Indicators ({data?.duplicates.length || 0})
            </CardTitle>
          </CardHeader>
          <CardContent className="p-0 max-h-96 overflow-y-auto divide-y divide-navy-700/60">
            {data?.duplicates.map((d, i) => (
              <div key={i} className="p-3.5 flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <Badge variant={d.is_suspicious ? 'red' : 'blue'}>{d.indicator_type.toUpperCase()}</Badge>
                    <span className="font-mono text-xs text-white truncate">{d.value}</span>
                  </div>
                  <p className="text-[11px] text-slate-400 mt-1">{d.note}</p>
                </div>
                <Badge variant="amber" className="shrink-0">{d.occurrence_count} cases</Badge>
              </div>
            ))}
            {(data?.duplicates.length || 0) === 0 && (
              <p className="p-6 text-xs text-slate-400 text-center">No duplicate indicators detected.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Bell className="h-4 w-4 text-red-400" />
              Monitoring Alert Queue ({data?.alerts.length || 0})
            </CardTitle>
          </CardHeader>
          <CardContent className="p-0 max-h-96 overflow-y-auto divide-y divide-navy-700/60">
            {data?.alerts.map((a) => (
              <div key={a.id} className="p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <RiskBadge level={a.severity} />
                  <span className="text-[10px] text-slate-500">{formatDateTime(a.created_at)}</span>
                </div>
                <p className="text-xs font-semibold text-white mt-1.5">{a.title}</p>
                <p className="text-[11px] text-slate-400 mt-0.5">{a.message}</p>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      {/* Monitoring History */}
      <Card>
        <CardHeader>
          <CardTitle>Patrol Monitoring History ({data?.runs.length || 0})</CardTitle>
        </CardHeader>
        <CardContent className="p-0 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-navy-950/70 uppercase tracking-wider text-slate-400 border-b border-navy-700">
              <tr>
                <th className="px-4 py-3">Run ID</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">URLs Analysed</th>
                <th className="px-4 py-3">Duplicates</th>
                <th className="px-4 py-3">Alerts</th>
                <th className="px-4 py-3">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-700/60">
              {data?.runs.map((r) => (
                <tr key={r.id} className="hover:bg-navy-850/60">
                  <td className="px-4 py-3 font-mono text-cyber-blue">
                    {r.run_code}
                    {r.is_simulated && <Badge variant="amber" className="ml-2 text-[9px]">SIM</Badge>}
                  </td>
                  <td className="px-4 py-3 text-slate-200">{r.source_name}</td>
                  <td className="px-4 py-3 font-mono">{r.urls_analyzed}</td>
                  <td className="px-4 py-3 font-mono">{r.duplicates_detected}</td>
                  <td className="px-4 py-3 font-mono text-red-300">{r.alerts_created}</td>
                  <td className="px-4 py-3 text-slate-400">{formatDateTime(r.started_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>

      <Modal open={showAddSource} onClose={() => setShowAddSource(false)} title="Add Authorised Monitoring Source">
        <form onSubmit={createSource} className="space-y-3.5">
          <div>
            <Label>Source Name *</Label>
            <Input value={srcName} onChange={(e) => setSrcName(e.target.value)} required placeholder="e.g., District Cyber Cell Feed" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label>Type</Label>
              <Select value={srcType} onChange={(e) => setSrcType(e.target.value)}>
                <option value="public_feed">Public Feed</option>
                <option value="phishing_watchlist">Phishing Watchlist</option>
                <option value="submitted_urls">Submitted URLs</option>
              </Select>
            </div>
            <div>
              <Label>Check Interval (minutes)</Label>
              <Input type="number" min="5" max="1440" value={srcInterval} onChange={(e) => setSrcInterval(e.target.value)} />
            </div>
          </div>
          <div>
            <Label>Source Reference URL (optional)</Label>
            <Input value={srcUrl} onChange={(e) => setSrcUrl(e.target.value)} placeholder="https://..." />
          </div>
          <div>
            <Label>Description</Label>
            <Textarea rows={2} value={srcDesc} onChange={(e) => setSrcDesc(e.target.value)} />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={() => setShowAddSource(false)}>Cancel</Button>
            <Button type="submit">Add Source</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
