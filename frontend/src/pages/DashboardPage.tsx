import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  CheckCircle2,
  FileSearch,
  Globe,
  Link2,
  Phone,
  ShieldAlert,
  Smartphone,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { apiFetch } from '@/lib/api'
import type { AlertItem } from '@/lib/types'
import { formatDateTime, formatINR } from '@/lib/utils'
import { Badge, Button, Card, CardContent, CardHeader, CardTitle } from '@/components/ui'
import { RiskBadge } from '@/components/RiskBadge'
import { SimulationBanner } from '@/components/SimulationBanner'
import { PageLoader } from '@/components/LoadingScreen'

interface DashboardData {
  kpis: {
    total_complaints: number
    analyzed_complaints: number
    suspicious_websites: number
    high_risk_websites: number
    extracted_phones: number
    extracted_upis: number
    extracted_urls: number
    connected_indicators: number
    total_evidence: number
    total_reports: number
    unread_alerts: number
    total_loss_inr: number
  }
  risk_distribution: { name: string; value: number }[]
  indicator_distribution: { name: string; value: number }[]
  category_distribution: { name: string; value: number }[]
  district_distribution: { name: string; value: number }[]
  activity_trend: { date: string; complaints: number; high_risk: number; loss_k: number }[]
  recent_investigations: {
    id: number
    investigation_code: string
    complaint_id: number
    case_number: string
    title: string
    risk_level: string
    risk_score: number
    status: string
    llm_provider: string
    is_simulated: boolean
    started_at: string
  }[]
  critical_alerts: AlertItem[]
  has_simulated_data: boolean
}

const RISK_COLORS: Record<string, string> = {
  LOW: '#10B981',
  MEDIUM: '#38BDF8',
  HIGH: '#F59E0B',
  CRITICAL: '#EF4444',
}

export function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = () => {
    setLoading(true)
    apiFetch<DashboardData>('/api/dashboard/stats')
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    load()
  }, [])

  const markRead = async (id: number) => {
    await apiFetch(`/api/dashboard/alerts/${id}/read`, { method: 'PATCH' })
    load()
  }

  if (loading && !data) return <PageLoader label="Loading command dashboard metrics..." />
  if (error || !data) {
    return (
      <Card className="p-6 text-red-300 border-red-500/40">
        Failed to load dashboard: {error || 'Unknown error'}
      </Card>
    )
  }

  const k = data.kpis
  const statCards = [
    { label: 'Total Complaints', value: k.total_complaints, sub: `${k.analyzed_complaints} analysed`, icon: FileSearch, color: 'text-sky-400', border: 'border-sky-500/25' },
    { label: 'Suspicious Websites', value: k.suspicious_websites, sub: `${k.high_risk_websites} high/critical`, icon: Globe, color: 'text-violet-400', border: 'border-violet-500/25' },
    { label: 'Extracted Phone Numbers', value: k.extracted_phones, sub: 'Unique normalized', icon: Phone, color: 'text-amber-400', border: 'border-amber-500/25' },
    { label: 'Extracted UPI IDs', value: k.extracted_upis, sub: 'Payment handles', icon: Smartphone, color: 'text-cyan-400', border: 'border-cyan-500/25' },
    { label: 'Connected Indicators', value: k.connected_indicators, sub: 'Cross-case overlaps', icon: Link2, color: 'text-red-400', border: 'border-red-500/30' },
    { label: 'High-Risk Websites', value: k.high_risk_websites, sub: 'Priority triage', icon: ShieldAlert, color: 'text-red-400', border: 'border-red-500/30' },
  ]

  return (
    <div className="space-y-5">
      {data.has_simulated_data && <SimulationBanner />}

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
        {statCards.map((s) => {
          const Icon = s.icon
          return (
            <Card key={s.label} className={`glass-panel-hover p-5 border ${s.border}`}>
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs font-medium text-slate-400 uppercase tracking-wider">{s.label}</p>
                  <p className="text-3xl font-extrabold text-white mt-2 font-mono">{s.value}</p>
                  <p className="text-xs text-slate-400 mt-1">{s.sub}</p>
                </div>
                <div className="h-11 w-11 rounded-xl bg-navy-800 border border-navy-600 flex items-center justify-center">
                  <Icon className={`h-5 w-5 ${s.color}`} />
                </div>
              </div>
            </Card>
          )
        })}
      </div>

      {/* Highlight loss strip */}
      <Card className="p-4 flex flex-wrap items-center justify-between gap-4 border-cyber-blue/20">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-lg bg-red-500/15 border border-red-500/35 flex items-center justify-center">
            <AlertTriangle className="h-5 w-5 text-red-400" />
          </div>
          <div>
            <div className="text-xs text-slate-400">Cumulative Reported Loss (DB Aggregate)</div>
            <div className="text-xl font-bold text-white font-mono">{formatINR(k.total_loss_inr)}</div>
          </div>
        </div>
        <div className="flex flex-wrap gap-3 text-xs">
          <Badge variant="blue">{k.total_evidence} Vaulted Evidence Items</Badge>
          <Badge variant="emerald">{k.total_reports} Generated Reports</Badge>
          <Badge variant={k.unread_alerts > 0 ? 'red' : 'default'}>{k.unread_alerts} Unread Alerts</Badge>
        </div>
        <div className="flex gap-2">
          <Link to="/complaints"><Button size="sm" variant="secondary">Upload Complaints</Button></Link>
          <Link to="/investigations"><Button size="sm">Launch AI Agent Lab</Button></Link>
        </div>
      </Card>

      {/* Charts row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card className="lg:col-span-2">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>14-Day Fraud Complaint & High-Risk Activity Trend</CardTitle>
            <Badge variant="blue">Live DB</Badge>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.activity_trend}>
                <defs>
                  <linearGradient id="compGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#38BDF8" stopOpacity={0.45} />
                    <stop offset="95%" stopColor="#38BDF8" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="highGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#EF4444" stopOpacity={0.45} />
                    <stop offset="95%" stopColor="#EF4444" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="date" stroke="#64748B" fontSize={11} />
                <YAxis stroke="#64748B" fontSize={11} allowDecimals={false} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0B152B', borderColor: '#21396B', borderRadius: 8, fontSize: 12 }}
                />
                <Area type="monotone" dataKey="complaints" name="Total Complaints" stroke="#38BDF8" fill="url(#compGrad)" strokeWidth={2} />
                <Area type="monotone" dataKey="high_risk" name="High/Critical Risk" stroke="#EF4444" fill="url(#highGrad)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Risk Severity Distribution</CardTitle>
          </CardHeader>
          <CardContent className="h-72 flex flex-col">
            <div className="flex-1 min-h-0">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={data.risk_distribution}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={52}
                    outerRadius={82}
                    paddingAngle={3}
                  >
                    {data.risk_distribution.map((entry) => (
                      <Cell key={entry.name} fill={RISK_COLORS[entry.name] || '#38BDF8'} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ backgroundColor: '#0B152B', borderColor: '#21396B', borderRadius: 8, fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="grid grid-cols-2 gap-2 mt-2">
              {data.risk_distribution.map((r) => (
                <div key={r.name} className="flex items-center justify-between text-xs px-2 py-1 rounded bg-navy-950/70">
                  <span className="flex items-center gap-1.5 text-slate-300">
                    <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: RISK_COLORS[r.name] }} />
                    {r.name}
                  </span>
                  <span className="font-mono font-semibold text-white">{r.value}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card>
          <CardHeader>
            <CardTitle>Extracted Digital Indicators Breakdown</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.indicator_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="name" stroke="#64748B" fontSize={11} />
                <YAxis stroke="#64748B" fontSize={11} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: '#0B152B', borderColor: '#21396B', borderRadius: 8, fontSize: 12 }} />
                <Bar dataKey="value" name="Unique Count" fill="#2563EB" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Top Fraud Categories</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.category_distribution} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis type="number" stroke="#64748B" fontSize={11} allowDecimals={false} />
                <YAxis type="category" dataKey="name" stroke="#94A3B8" fontSize={10.5} width={145} />
                <Tooltip contentStyle={{ backgroundColor: '#0B152B', borderColor: '#21396B', borderRadius: 8, fontSize: 12 }} />
                <Bar dataKey="value" name="Complaints" fill="#22D3EE" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Recent Investigations & Critical Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Bot className="h-4 w-4 text-cyber-blue" />
              Recent Multi-Agent Investigations
            </CardTitle>
            <Link to="/investigations" className="text-xs text-cyber-blue hover:underline flex items-center gap-1">
              View All <ArrowRight className="h-3 w-3" />
            </Link>
          </CardHeader>
          <CardContent className="p-0">
            <div className="divide-y divide-navy-700/60">
              {data.recent_investigations.map((inv) => (
                <div key={inv.id} className="p-4 flex items-start justify-between gap-3 hover:bg-navy-850/60 transition-colors">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-mono text-xs text-cyber-blue font-semibold">{inv.investigation_code}</span>
                      <span className="text-xs text-slate-400">({inv.case_number})</span>
                      {inv.is_simulated && <Badge variant="amber" className="text-[9px]">SIMULATED</Badge>}
                    </div>
                    <p className="text-sm text-slate-200 truncate mt-1">{inv.title}</p>
                    <p className="text-[11px] text-slate-500 mt-0.5">
                      Provider: {inv.llm_provider} · {formatDateTime(inv.started_at)}
                    </p>
                  </div>
                  <RiskBadge level={inv.risk_level} score={inv.risk_score} />
                </div>
              ))}
              {data.recent_investigations.length === 0 && (
                <p className="p-6 text-sm text-slate-400 text-center">No investigations executed yet.</p>
              )}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-red-400" />
              Critical Alerts Feed
            </CardTitle>
            <Link to="/patrol" className="text-xs text-cyber-blue hover:underline flex items-center gap-1">
              Patrol Centre <ArrowRight className="h-3 w-3" />
            </Link>
          </CardHeader>
          <CardContent className="p-0 max-h-[380px] overflow-y-auto">
            <div className="divide-y divide-navy-700/60">
              {data.critical_alerts.map((a) => (
                <div key={a.id} className={`p-4 flex items-start justify-between gap-3 ${a.is_read ? 'opacity-65' : 'bg-red-500/[0.03]'}`}>
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <RiskBadge level={a.severity} />
                      <span className="text-xs font-mono text-slate-400">{a.source_type.toUpperCase()}</span>
                      {a.is_simulated && <Badge variant="amber" className="text-[9px]">SIMULATED</Badge>}
                    </div>
                    <p className="text-sm font-medium text-white mt-1.5">{a.title}</p>
                    <p className="text-xs text-slate-400 mt-0.5 leading-relaxed">{a.message}</p>
                    <p className="text-[10px] text-slate-500 mt-1">{formatDateTime(a.created_at)}</p>
                  </div>
                  {!a.is_read && (
                    <button
                      onClick={() => markRead(a.id)}
                      className="shrink-0 p-1.5 rounded-lg text-slate-400 hover:text-emerald-400 hover:bg-emerald-500/10"
                      title="Mark alert read"
                    >
                      <CheckCircle2 className="h-4 w-4" />
                    </button>
                  )}
                </div>
              ))}
              {data.critical_alerts.length === 0 && (
                <p className="p-6 text-sm text-slate-400 text-center">No active alerts.</p>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
