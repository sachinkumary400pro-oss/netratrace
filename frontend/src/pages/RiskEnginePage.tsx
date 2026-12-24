import React, { useEffect, useState } from 'react'
import { Calculator, Gauge, Save, ShieldAlert } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { useAuth } from '@/context/AuthContext'
import type { RiskReason } from '@/lib/types'
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
  Label,
  Textarea,
} from '@/components/ui'
import { RiskBadge, RiskMeter } from '@/components/RiskBadge'
import { PageLoader } from '@/components/LoadingScreen'

interface RiskConfig {
  weights: Record<string, number>
  thresholds: Record<string, number>
  disclaimer: string
}

interface RiskRow {
  id: number
  case_number: string
  title: string
  district: string
  category: string
  risk_score: number
  risk_level: string
  confidence: number
  risk_reasons: RiskReason[]
  loss_amount_inr: number
  is_simulated: boolean
}

export function RiskEnginePage() {
  const { isAdmin } = useAuth()
  const [config, setConfig] = useState<RiskConfig | null>(null)
  const [rows, setRows] = useState<RiskRow[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [msg, setMsg] = useState<string | null>(null)

  // Live evaluator state
  const [sampleDesc, setSampleDesc] = useState(
    'Urgent SMS claims SBI KYC blocked. Visit http://sbi-kyc-help.xyz/login or pay via scammer@ybl. Phone: +91 98401 22310.'
  )
  const [sampleLoss, setSampleLoss] = useState('55000')
  const [sampleShared, setSampleShared] = useState('1')
  const [evalRes, setEvalRes] = useState<any>(null)

  const load = async () => {
    setLoading(true)
    const [cfg, overview] = await Promise.all([
      apiFetch<RiskConfig>('/api/risk/config'),
      apiFetch<RiskRow[]>('/api/risk/overview'),
    ])
    setConfig(cfg)
    setRows(overview)
    setLoading(false)
  }

  useEffect(() => {
    load()
  }, [])

  const saveConfig = async () => {
    if (!config) return
    setSaving(true)
    setMsg(null)
    try {
      const res = await apiFetch<any>('/api/risk/config', {
        method: 'PUT',
        body: JSON.stringify({ weights: config.weights, thresholds: config.thresholds }),
      })
      setMsg(`Risk configuration saved and ${res.rescore_count} complaint(s) re-scored!`)
      await load()
    } catch (e: any) {
      setMsg(`Error: ${e.message}`)
    } finally {
      setSaving(false)
    }
  }

  const runEvaluator = async (e: React.FormEvent) => {
    e.preventDefault()
    const res = await apiFetch('/api/risk/evaluate', {
      method: 'POST',
      body: JSON.stringify({
        description: sampleDesc,
        loss_amount_inr: Number(sampleLoss) || 0,
        shared_indicator_count: Number(sampleShared) || 0,
      }),
    })
    setEvalRes(res)
  }

  if (loading || !config) return <PageLoader label="Loading explainable risk engine..." />

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-2.5 px-3.5 py-2.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-200 text-xs">
        <ShieldAlert className="h-4 w-4 text-amber-400 shrink-0" />
        <span>{config.disclaimer}</span>
      </div>

      {msg && (
        <div className="px-4 py-2.5 rounded-lg bg-emerald-500/15 border border-emerald-500/40 text-emerald-200 text-xs">{msg}</div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        {/* Live Explainable Evaluator */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Calculator className="h-4 w-4 text-cyber-blue" />
              Interactive Explainable Risk Evaluator
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={runEvaluator} className="space-y-3">
              <div>
                <Label>Test Complaint Narrative</Label>
                <Textarea rows={3} value={sampleDesc} onChange={(e) => setSampleDesc(e.target.value)} />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <Label>Reported Loss (INR)</Label>
                  <Input type="number" min="0" value={sampleLoss} onChange={(e) => setSampleLoss(e.target.value)} />
                </div>
                <div>
                  <Label>Shared Indicator Count</Label>
                  <Input type="number" min="0" value={sampleShared} onChange={(e) => setSampleShared(e.target.value)} />
                </div>
              </div>
              <Button type="submit" className="w-full">Compute Explainable Score</Button>
            </form>

            {evalRes && (
              <div className="p-4 rounded-xl bg-navy-950/80 border border-cyber-blue/25 space-y-3">
                <div className="flex items-center justify-between">
                  <RiskBadge level={evalRes.risk_level} score={evalRes.risk_score} />
                  <Badge variant="blue">Confidence: {Math.round(evalRes.confidence * 100)}%</Badge>
                </div>
                <RiskMeter score={evalRes.risk_score} level={evalRes.risk_level} />
                <div className="space-y-1.5">
                  {evalRes.risk_reasons.map((r: RiskReason, i: number) => (
                    <div key={i} className="flex items-center justify-between text-xs gap-2 py-1 border-b border-navy-800 last:border-0">
                      <div>
                        <span className="text-white font-medium">{r.rule}</span>
                        <span className="text-slate-400 ml-1.5">{r.detail}</span>
                      </div>
                      <Badge variant="amber">+{r.points}</Badge>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Configurable Weights */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Gauge className="h-4 w-4 text-cyan-400" />
              Rule Weights & Thresholds
            </CardTitle>
            {isAdmin ? (
              <Button size="sm" onClick={saveConfig} disabled={saving}>
                <Save className="h-3.5 w-3.5" /> {saving ? 'Saving...' : 'Save & Re-Score All'}
              </Button>
            ) : (
              <Badge variant="outline">Read-Only (Admin to Edit)</Badge>
            )}
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">Severity Thresholds</h4>
              <div className="grid grid-cols-4 gap-2">
                {(['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'] as const).map((k) => (
                  <div key={k}>
                    <Label>{k}</Label>
                    <Input
                      type="number"
                      disabled={!isAdmin}
                      value={config.thresholds[k] ?? 0}
                      onChange={(e) =>
                        setConfig({
                          ...config,
                          thresholds: { ...config.thresholds, [k]: Number(e.target.value) },
                        })
                      }
                      className="font-mono text-xs"
                    />
                  </div>
                ))}
              </div>
            </div>
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">Signal Weights</h4>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5 max-h-72 overflow-y-auto pr-1">
                {Object.entries(config.weights).map(([k, v]) => (
                  <div key={k}>
                    <Label className="text-[10px] font-mono truncate">{k}</Label>
                    <Input
                      type="number"
                      step="1"
                      disabled={!isAdmin}
                      value={v}
                      onChange={(e) =>
                        setConfig({
                          ...config,
                          weights: { ...config.weights, [k]: Number(e.target.value) },
                        })
                      }
                      className="font-mono text-xs"
                    />
                  </div>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Complaint Risk Registry */}
      <Card>
        <CardHeader>
          <CardTitle>Complaint Risk Ranking & Explanations ({rows.length})</CardTitle>
        </CardHeader>
        <CardContent className="p-0 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-navy-950/70 uppercase tracking-wider text-slate-400 border-b border-navy-700">
              <tr>
                <th className="px-4 py-3">Case #</th>
                <th className="px-4 py-3">Complaint</th>
                <th className="px-4 py-3">Score</th>
                <th className="px-4 py-3">Confidence</th>
                <th className="px-4 py-3">Primary Risk Drivers</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-700/60">
              {rows.map((r) => (
                <tr key={r.id} className="hover:bg-navy-850/60">
                  <td className="px-4 py-3 font-mono text-cyber-blue whitespace-nowrap">{r.case_number}</td>
                  <td className="px-4 py-3 text-slate-100 max-w-xs truncate">{r.title}</td>
                  <td className="px-4 py-3">
                    <RiskBadge level={r.risk_level} score={r.risk_score} />
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-300">{Math.round(r.confidence * 100)}%</td>
                  <td className="px-4 py-3 text-slate-400">
                    {r.risk_reasons.slice(0, 3).map((x) => `${x.rule} (+${x.points})`).join(' · ')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  )
}
