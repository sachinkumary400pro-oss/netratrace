import React, { useEffect, useState } from 'react'
import {
  CheckCircle2,
  Globe,
  Lock,
  LockOpen,
  Search,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from 'lucide-react'
import { apiFetch } from '@/lib/api'
import type { Website } from '@/lib/types'
import { formatDateTime } from '@/lib/utils'
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Input,
} from '@/components/ui'
import { RiskBadge, RiskMeter } from '@/components/RiskBadge'
import { SimulationBanner } from '@/components/SimulationBanner'
import { PageLoader } from '@/components/LoadingScreen'

const SAMPLE_URLS = [
  'http://tangedco-eb-pay-urgent.xyz/bill-update',
  'https://sbi-kyc-verify-portal.top/login',
  'http://127.0.0.1:8000/test-ssrf-block',
]

export function WebsitesPage() {
  const [websites, setWebsites] = useState<Website[]>([])
  const [selected, setSelected] = useState<Website | null>(null)
  const [urlInput, setUrlInput] = useState('')
  const [forceLive, setForceLive] = useState(true)
  const [scanning, setScanning] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = () => {
    setLoading(true)
    apiFetch<Website[]>('/api/websites')
      .then((list) => {
        setWebsites(list)
        if (!selected && list.length > 0) setSelected(list[0])
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handleScan = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!urlInput.trim()) return
    setScanning(true)
    setError(null)
    try {
      const site = await apiFetch<Website>('/api/websites/analyze', {
        method: 'POST',
        body: JSON.stringify({ url: urlInput.trim(), force_live: forceLive }),
      })
      setSelected(site)
      setUrlInput('')
      const list = await apiFetch<Website[]>('/api/websites')
      setWebsites(list)
    } catch (err: any) {
      setError(err.message)
    } finally {
      setScanning(false)
    }
  }

  return (
    <div className="space-y-5">
      <SimulationBanner text="Isolated Website Inspector: SSRF guardrails block localhost, private IPs, metadata hosts, and unsafe redirects. Never submits credentials, downloads files, or executes payment forms." />

      {error && (
        <div className="px-4 py-2.5 rounded-lg bg-red-500/15 border border-red-500/40 text-red-200 text-xs">{error}</div>
      )}

      {/* URL Scanner Input */}
      <Card className="border-cyber-blue/30">
        <CardContent className="p-5 space-y-3">
          <form onSubmit={handleScan} className="flex flex-wrap gap-3">
            <div className="relative flex-1 min-w-[260px]">
              <Globe className="h-4 w-4 text-cyber-blue absolute left-3 top-1/2 -translate-y-1/2" />
              <Input
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                placeholder="Enter suspicious URL to inspect safely (e.g., http://example-kyc-update.xyz/login)"
                className="pl-9 font-mono text-xs"
                required
              />
            </div>
            <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer px-2">
              <input
                type="checkbox"
                checked={forceLive}
                onChange={(e) => setForceLive(e.target.checked)}
                className="rounded border-navy-600 bg-navy-950"
              />
              Safe Live Check
            </label>
            <Button type="submit" disabled={scanning}>
              <Search className="h-4 w-4" />
              {scanning ? 'Inspecting...' : 'Inspect URL'}
            </Button>
          </form>
          <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-400">
            <span>Quick demo targets:</span>
            {SAMPLE_URLS.map((u) => (
              <button
                key={u}
                type="button"
                onClick={() => setUrlInput(u)}
                className="font-mono px-2 py-0.5 rounded bg-navy-950 hover:bg-navy-800 border border-navy-700 text-sky-300"
              >
                {u}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {loading && websites.length === 0 ? (
        <PageLoader label="Loading scanned websites..." />
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
          {/* History List */}
          <Card className="xl:col-span-1">
            <CardHeader>
              <CardTitle>Inspected URL History ({websites.length})</CardTitle>
            </CardHeader>
            <CardContent className="p-0 max-h-[680px] overflow-y-auto divide-y divide-navy-700/60">
              {websites.map((w) => (
                <button
                  key={w.id}
                  onClick={() => setSelected(w)}
                  className={`w-full text-left p-4 transition-colors ${
                    selected?.id === w.id
                      ? 'bg-cyber-accent/15 border-l-2 border-cyber-blue'
                      : 'hover:bg-navy-850/60'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-semibold text-white truncate">{w.domain}</span>
                    <RiskBadge level={w.risk_level} score={w.risk_score} />
                  </div>
                  <p className="text-[11px] font-mono text-slate-400 truncate mt-1">{w.normalized_url}</p>
                  <div className="flex items-center gap-2 mt-2">
                    <Badge variant={w.analysis_mode === 'blocked_ssrf' ? 'emerald' : w.analysis_mode === 'live_safe' ? 'blue' : 'amber'} className="text-[9px]">
                      {w.analysis_mode}
                    </Badge>
                    {w.is_simulated && <Badge variant="amber" className="text-[9px]">SIMULATED</Badge>}
                  </div>
                </button>
              ))}
            </CardContent>
          </Card>

          {/* Inspection Detail */}
          <div className="xl:col-span-2 space-y-4">
            {selected ? (
              <>
                <Card>
                  <CardHeader className="flex flex-wrap items-center justify-between gap-3">
                    <div className="min-w-0">
                      <CardTitle className="font-mono text-base truncate">{selected.domain}</CardTitle>
                      <p className="text-xs font-mono text-slate-400 truncate mt-0.5">{selected.normalized_url}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      {selected.analysis_mode === 'blocked_ssrf' && (
                        <Badge variant="emerald"><ShieldCheck className="h-3 w-3" /> SSRF BLOCKED</Badge>
                      )}
                      {selected.is_simulated && <Badge variant="amber">SIMULATED</Badge>}
                      <RiskBadge level={selected.risk_level} score={selected.risk_score} />
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <RiskMeter score={selected.risk_score} level={selected.risk_level} />
                    <p className="text-xs text-slate-200 leading-relaxed bg-navy-950/70 p-3 rounded-lg border border-navy-700/70">
                      {selected.summary}
                    </p>

                    {/* Technical checks grid */}
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                      <div className="p-3 rounded-lg bg-navy-950/70 border border-navy-700/80">
                        <div className="text-slate-400 text-[10px] uppercase">HTTPS</div>
                        <div className="flex items-center gap-1.5 mt-1 font-semibold">
                          {selected.is_https ? (
                            <><Lock className="h-3.5 w-3.5 text-emerald-400" /><span className="text-emerald-300">Enabled</span></>
                          ) : (
                            <><LockOpen className="h-3.5 w-3.5 text-red-400" /><span className="text-red-300">HTTP Only</span></>
                          )}
                        </div>
                      </div>
                      <div className="p-3 rounded-lg bg-navy-950/70 border border-navy-700/80">
                        <div className="text-slate-400 text-[10px] uppercase">SSL/TLS</div>
                        <div className="flex items-center gap-1.5 mt-1 font-semibold">
                          {selected.ssl_valid ? (
                            <><CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" /><span className="text-emerald-300">Valid</span></>
                          ) : (
                            <><XCircle className="h-3.5 w-3.5 text-red-400" /><span className="text-red-300">Invalid/Missing</span></>
                          )}
                        </div>
                      </div>
                      <div className="p-3 rounded-lg bg-navy-950/70 border border-navy-700/80">
                        <div className="text-slate-400 text-[10px] uppercase">Login Form</div>
                        <div className={`mt-1 font-semibold ${selected.has_login_form ? 'text-red-300' : 'text-emerald-300'}`}>
                          {selected.has_login_form ? 'Detected' : 'Not Detected'}
                        </div>
                      </div>
                      <div className="p-3 rounded-lg bg-navy-950/70 border border-navy-700/80">
                        <div className="text-slate-400 text-[10px] uppercase">Payment Cues</div>
                        <div className={`mt-1 font-semibold ${selected.has_payment_form ? 'text-amber-300' : 'text-emerald-300'}`}>
                          {selected.has_payment_form ? 'Detected' : 'Not Detected'}
                        </div>
                      </div>
                    </div>

                    {/* Visual Capture Preview */}
                    <div>
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                        Forensic Inspection Visual Card
                      </h4>
                      <div className="rounded-xl overflow-hidden border border-navy-700 bg-navy-950">
                        <img
                          src={`/api/websites/${selected.id}/screenshot`}
                          alt={`Preview for ${selected.domain}`}
                          className="w-full h-auto block"
                        />
                      </div>
                    </div>

                    {/* Suspicious Patterns & Reasons */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                          Suspicious URL Patterns ({selected.suspicious_patterns.length})
                        </h4>
                        <div className="space-y-1.5">
                          {selected.suspicious_patterns.map((p, i) => (
                            <div key={i} className="flex items-center gap-2 text-xs text-red-200 bg-red-500/10 border border-red-500/25 px-2.5 py-1.5 rounded-lg">
                              <ShieldAlert className="h-3.5 w-3.5 text-red-400 shrink-0" />
                              <span>{p}</span>
                            </div>
                          ))}
                          {selected.suspicious_patterns.length === 0 && (
                            <p className="text-xs text-slate-500">No suspicious URL keyword patterns matched.</p>
                          )}
                        </div>
                      </div>

                      <div>
                        <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                          Redirect Chain & SSL Metadata
                        </h4>
                        <div className="space-y-1.5 text-xs">
                          <div className="p-2 rounded bg-navy-950/70 border border-navy-700/70">
                            <span className="text-slate-400">SSL Issuer:</span>{' '}
                            <span className="text-slate-200">{selected.ssl_issuer || '—'}</span>
                          </div>
                          <div className="p-2 rounded bg-navy-950/70 border border-navy-700/70">
                            <span className="text-slate-400">Checked At:</span>{' '}
                            <span className="text-slate-200">{formatDateTime(selected.last_checked_at)}</span>
                          </div>
                          {selected.redirect_chain.map((r, i) => (
                            <div key={i} className="p-2 rounded bg-navy-950/70 border border-navy-700/70 font-mono text-[11px] break-all">
                              <Badge variant="outline" className="mr-2">{r.status}</Badge>
                              {r.url}
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>

                    {selected.content_flags.length > 0 && (
                      <div>
                        <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">Content & Security Flags</h4>
                        <ul className="space-y-1 text-xs text-slate-300 list-disc pl-5">
                          {selected.content_flags.map((f, i) => <li key={i}>{f}</li>)}
                        </ul>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </>
            ) : (
              <Card className="p-10 text-center text-slate-400 text-sm">
                Submit a URL above to inspect it in an SSRF-protected sandbox.
              </Card>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
