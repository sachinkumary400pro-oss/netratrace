import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Bot,
  Eye,
  Plus,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
  Upload,
} from 'lucide-react'
import { apiFetch } from '@/lib/api'
import type { Complaint } from '@/lib/types'
import { formatDateTime, formatINR } from '@/lib/utils'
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
import { RiskBadge, RiskMeter } from '@/components/RiskBadge'
import { SimulationBanner } from '@/components/SimulationBanner'
import { PageLoader } from '@/components/LoadingScreen'

const DISTRICTS = [
  'Chennai', 'Coimbatore', 'Madurai', 'Trichy', 'Salem',
  'Tirunelveli', 'Vellore', 'Erode', 'Thanjavur', 'Thoothukudi',
]

export function ComplaintsPage() {
  const navigate = useNavigate()
  const [complaints, setComplaints] = useState<Complaint[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [riskFilter, setRiskFilter] = useState('ALL')
  const [districtFilter, setDistrictFilter] = useState('ALL')
  const [toast, setToast] = useState<{ type: 'ok' | 'err'; text: string } | null>(null)

  const [showCreate, setShowCreate] = useState(false)
  const [showUpload, setShowUpload] = useState(false)
  const [selected, setSelected] = useState<Complaint | null>(null)
  const [busyId, setBusyId] = useState<number | null>(null)

  // New complaint form
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [complainantName, setComplainantName] = useState('')
  const [district, setDistrict] = useState('Chennai')
  const [category, setCategory] = useState('Online Financial Fraud')
  const [lossAmount, setLossAmount] = useState('0')
  const [uploadFile, setUploadFile] = useState<File | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const showNotice = (type: 'ok' | 'err', text: string) => {
    setToast({ type, text })
    setTimeout(() => setToast(null), 5000)
  }

  const load = () => {
    setLoading(true)
    const params = new URLSearchParams()
    if (search.trim()) params.set('search', search.trim())
    if (riskFilter !== 'ALL') params.set('risk_level', riskFilter)
    if (districtFilter !== 'ALL') params.set('district', districtFilter)
    apiFetch<Complaint[]>(`/api/complaints?${params.toString()}`)
      .then(setComplaints)
      .catch((e) => showNotice('err', e.message))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    const t = setTimeout(load, 200)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [search, riskFilter, districtFilter])

  const openDetail = async (id: number) => {
    try {
      const detail = await apiFetch<Complaint>(`/api/complaints/${id}`)
      setSelected(detail)
    } catch (e: any) {
      showNotice('err', e.message)
    }
  }

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      const created = await apiFetch<Complaint>('/api/complaints', {
        method: 'POST',
        body: JSON.stringify({
          title,
          description,
          complainant_name: complainantName || 'Citizen Complainant',
          district,
          category,
          loss_amount_inr: parseFloat(lossAmount || '0') || 0,
          auto_analyze: true,
        }),
      })
      setShowCreate(false)
      setTitle('')
      setDescription('')
      setComplainantName('')
      setLossAmount('0')
      showNotice('ok', `Complaint ${created.case_number} ingested & analysed (${created.indicator_count} indicators extracted).`)
      load()
      setSelected(created)
    } catch (err: any) {
      showNotice('err', err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!uploadFile) return
    setSubmitting(true)
    try {
      const fd = new FormData()
      fd.append('file', uploadFile)
      const res = await apiFetch<{ uploaded_count: number; complaints: Complaint[] }>('/api/complaints/upload', {
        method: 'POST',
        body: fd,
      })
      setShowUpload(false)
      setUploadFile(null)
      showNotice('ok', `Parsed & vaulted ${res.uploaded_count} complaint(s) with automatic indicator extraction.`)
      load()
    } catch (err: any) {
      showNotice('err', err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const reAnalyze = async (id: number) => {
    setBusyId(id)
    try {
      const updated = await apiFetch<Complaint>(`/api/complaints/${id}/analyze`, { method: 'POST' })
      showNotice('ok', `Re-analysed ${updated.case_number}: ${updated.risk_level} (${updated.risk_score}/100).`)
      if (selected?.id === id) setSelected(updated)
      load()
    } catch (err: any) {
      showNotice('err', err.message)
    } finally {
      setBusyId(null)
    }
  }

  const launchInvestigation = async (id: number) => {
    setBusyId(id)
    try {
      await apiFetch('/api/investigations/run', {
        method: 'POST',
        body: JSON.stringify({ complaint_id: id, use_ollama: true }),
      })
      navigate('/investigations')
    } catch (err: any) {
      showNotice('err', err.message)
    } finally {
      setBusyId(null)
    }
  }

  const deleteComplaint = async (id: number, caseNo: string) => {
    if (!window.confirm(`Delete complaint ${caseNo}? This removes linked indicators and edges.`)) return
    try {
      await apiFetch(`/api/complaints/${id}`, { method: 'DELETE' })
      if (selected?.id === id) setSelected(null)
      showNotice('ok', `Deleted ${caseNo}.`)
      load()
    } catch (err: any) {
      showNotice('err', err.message)
    }
  }

  return (
    <div className="space-y-4">
      <SimulationBanner />

      {toast && (
        <div
          className={`px-4 py-2.5 rounded-lg text-xs border ${
            toast.type === 'ok'
              ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-200'
              : 'bg-red-500/15 border-red-500/40 text-red-200'
          }`}
        >
          {toast.text}
        </div>
      )}

      {/* Action & Filter Bar */}
      <Card>
        <CardContent className="p-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5 flex-1 min-w-[260px]">
            <div className="relative flex-1 min-w-[200px] max-w-sm">
              <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search case #, title, narrative..."
                className="pl-9"
              />
            </div>
            <Select value={riskFilter} onChange={(e) => setRiskFilter(e.target.value)} className="w-36">
              <option value="ALL">All Risks</option>
              <option value="CRITICAL">CRITICAL</option>
              <option value="HIGH">HIGH</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="LOW">LOW</option>
            </Select>
            <Select value={districtFilter} onChange={(e) => setDistrictFilter(e.target.value)} className="w-40">
              <option value="ALL">All Districts</option>
              {DISTRICTS.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </Select>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={load}>
              <RefreshCw className="h-3.5 w-3.5" /> Refresh
            </Button>
            <Button variant="secondary" size="sm" onClick={() => setShowUpload(true)}>
              <Upload className="h-3.5 w-3.5" /> Upload CSV / XLSX / PDF / TXT
            </Button>
            <Button size="sm" onClick={() => setShowCreate(true)}>
              <Plus className="h-3.5 w-3.5" /> New Complaint
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Complaints Table */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Complaint Registry & Automated NLP Extraction ({complaints.length})</CardTitle>
        </CardHeader>
        <CardContent className="p-0 overflow-x-auto">
          {loading ? (
            <PageLoader label="Querying complaint registry..." />
          ) : (
            <table className="w-full text-left text-sm">
              <thead className="bg-navy-950/70 text-[11px] uppercase tracking-wider text-slate-400 border-b border-navy-700">
                <tr>
                  <th className="px-4 py-3">Case #</th>
                  <th className="px-4 py-3">Title & Category</th>
                  <th className="px-4 py-3">District</th>
                  <th className="px-4 py-3">Loss</th>
                  <th className="px-4 py-3">Indicators</th>
                  <th className="px-4 py-3">Preliminary Risk</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-700/60">
                {complaints.map((c) => (
                  <tr key={c.id} className="hover:bg-navy-850/60 transition-colors">
                    <td className="px-4 py-3 font-mono text-xs text-cyber-blue whitespace-nowrap">
                      <div>{c.case_number}</div>
                      {c.is_simulated && (
                        <Badge variant="amber" className="text-[9px] mt-1">SIMULATED</Badge>
                      )}
                    </td>
                    <td className="px-4 py-3 max-w-md">
                      <div className="font-medium text-slate-100 truncate">{c.title}</div>
                      <div className="text-xs text-slate-400 mt-0.5 flex items-center gap-2">
                        <span>{c.category}</span>
                        <span>·</span>
                        <span className="uppercase text-[10px] text-slate-500">{c.source}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-300 whitespace-nowrap">{c.district}</td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-200 whitespace-nowrap">
                      {formatINR(c.loss_amount_inr)}
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant="blue">{c.indicator_count} found</Badge>
                    </td>
                    <td className="px-4 py-3">
                      <div className="space-y-1">
                        <RiskBadge level={c.risk_level} />
                        <RiskMeter score={c.risk_score} level={c.risk_level} />
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5">
                        <Button size="sm" variant="outline" onClick={() => openDetail(c.id)} title="Inspect indicators">
                          <Eye className="h-3.5 w-3.5" />
                        </Button>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => launchInvestigation(c.id)}
                          disabled={busyId === c.id}
                          title="Run 6-Agent AI Investigation"
                        >
                          <Bot className="h-3.5 w-3.5" />
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => deleteComplaint(c.id, c.case_number)}
                          title="Delete complaint"
                          className="text-slate-400 hover:text-red-400"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
                {complaints.length === 0 && (
                  <tr>
                    <td colSpan={7} className="px-4 py-12 text-center text-slate-400 text-sm">
                      No complaints match your filters.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>

      {/* Manual Entry Modal */}
      <Modal open={showCreate} onClose={() => setShowCreate(false)} title="Submit Cybercrime Complaint (Auto-NLP Extraction)">
        <form onSubmit={handleCreate} className="space-y-3.5">
          <div>
            <Label>Complaint Title *</Label>
            <Input value={title} onChange={(e) => setTitle(e.target.value)} required placeholder="e.g., Fake Electricity Bill Disconnection SMS" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label>District</Label>
              <Select value={district} onChange={(e) => setDistrict(e.target.value)}>
                {DISTRICTS.map((d) => <option key={d} value={d}>{d}</option>)}
              </Select>
            </div>
            <div>
              <Label>Reported Loss (INR)</Label>
              <Input type="number" min="0" value={lossAmount} onChange={(e) => setLossAmount(e.target.value)} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label>Complainant Name</Label>
              <Input value={complainantName} onChange={(e) => setComplainantName(e.target.value)} placeholder="Optional / Citizen" />
            </div>
            <div>
              <Label>Category (auto-refined by ML)</Label>
              <Select value={category} onChange={(e) => setCategory(e.target.value)}>
                <option>Online Financial Fraud</option>
                <option>Phishing / KYC Fraud</option>
                <option>Utility / Bill Scam</option>
                <option>Job & Task Scam</option>
                <option>Investment / Crypto Scam</option>
                <option>Digital Arrest / Impersonation</option>
                <option>UPI / QR Payment Fraud</option>
                <option>Malicious APK / Challan Scam</option>
              </Select>
            </div>
          </div>
          <div>
            <Label>Complaint Description * (Include URLs, phones, UPI IDs, emails, UTRs)</Label>
            <Textarea
              rows={5}
              required
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Paste the full complaint narrative. NETRATRACE automatically extracts phones, UPI IDs, URLs, domains, emails, handles, and transaction references."
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="ghost" onClick={() => setShowCreate(false)}>Cancel</Button>
            <Button type="submit" disabled={submitting}>
              {submitting ? 'Extracting...' : 'Submit & Extract Indicators'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* File Upload Modal */}
      <Modal open={showUpload} onClose={() => setShowUpload(false)} title="Bulk Upload Complaints (CSV, XLSX, PDF, TXT)">
        <form onSubmit={handleUpload} className="space-y-4">
          <div className="rounded-xl border border-dashed border-cyber-blue/40 bg-navy-950/70 p-6 text-center">
            <Upload className="h-8 w-8 text-cyber-blue mx-auto mb-2" />
            <p className="text-sm text-slate-200 font-medium">Select complaint file (.csv, .xlsx, .pdf, .txt)</p>
            <p className="text-xs text-slate-400 mt-1">
              CSV/Excel columns supported: title, description, complainant_name, district, category, loss_amount_inr
            </p>
            <input
              type="file"
              accept=".csv,.xlsx,.xlsm,.pdf,.txt,.log"
              onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
              className="mt-4 block w-full text-xs text-slate-300 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-cyber-accent file:text-white hover:file:bg-blue-500"
              required
            />
          </div>
          <p className="text-[11px] text-slate-400">
            The original file is automatically preserved in the SHA-256 Digital Evidence Vault with chain-of-custody logging.
          </p>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={() => setShowUpload(false)}>Cancel</Button>
            <Button type="submit" disabled={!uploadFile || submitting}>
              {submitting ? 'Processing File...' : 'Upload & Auto-Analyse'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Detail Modal */}
      <Modal
        open={!!selected}
        onClose={() => setSelected(null)}
        title={selected ? `${selected.case_number} — ${selected.title}` : ''}
        wide
      >
        {selected && (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-navy-700">
              <div className="flex flex-wrap items-center gap-2">
                <RiskBadge level={selected.risk_level} score={selected.risk_score} />
                <Badge variant="blue">{selected.category}</Badge>
                <Badge>{selected.district}</Badge>
                <Badge variant="violet">{formatINR(selected.loss_amount_inr)}</Badge>
                {selected.is_simulated && <Badge variant="amber">SIMULATED DEMO</Badge>}
              </div>
              <div className="flex gap-2">
                <Button size="sm" variant="outline" onClick={() => reAnalyze(selected.id)} disabled={busyId === selected.id}>
                  <Sparkles className="h-3.5 w-3.5" /> Re-Analyse
                </Button>
                <Button size="sm" onClick={() => launchInvestigation(selected.id)} disabled={busyId === selected.id}>
                  <Bot className="h-3.5 w-3.5" /> Run Multi-Agent AI
                </Button>
              </div>
            </div>

            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-1.5">Complaint Narrative</h4>
              <p className="text-sm text-slate-200 bg-navy-950/70 p-3.5 rounded-lg border border-navy-700/80 leading-relaxed">
                {selected.description}
              </p>
              <p className="text-[11px] text-slate-500 mt-1">
                Complainant: {selected.complainant_name} · Reported: {formatDateTime(selected.reported_at)}
              </p>
            </div>

            {selected.ai_summary && (
              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wider text-cyber-blue mb-1.5">AI Analysis Summary</h4>
                <pre className="text-xs text-slate-200 whitespace-pre-wrap font-sans bg-sky-500/5 border border-sky-500/25 p-3.5 rounded-lg leading-relaxed">
                  {selected.ai_summary}
                </pre>
              </div>
            )}

            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                Extracted Digital Indicators ({selected.indicators?.length || 0})
              </h4>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {(selected.indicators || []).map((ind) => (
                  <div
                    key={ind.id}
                    className={`p-2.5 rounded-lg border text-xs ${
                      ind.is_suspicious
                        ? 'bg-red-500/10 border-red-500/30'
                        : 'bg-navy-950/70 border-navy-700/80'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <Badge variant={ind.is_suspicious ? 'red' : 'blue'}>{ind.indicator_type.toUpperCase()}</Badge>
                      <span className="font-mono text-[10px] text-slate-400">{Math.round(ind.confidence * 100)}% conf</span>
                    </div>
                    <div className="font-mono text-slate-100 mt-1.5 break-all">{ind.value}</div>
                  </div>
                ))}
              </div>
            </div>

            {selected.risk_reasons && selected.risk_reasons.length > 0 && (
              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                  Explainable Risk Breakdown (Preliminary Assessment)
                </h4>
                <div className="space-y-1.5">
                  {selected.risk_reasons.map((r, i) => (
                    <div key={i} className="flex items-center justify-between gap-3 px-3 py-2 rounded-lg bg-navy-950/70 border border-navy-700/70 text-xs">
                      <div>
                        <span className="font-semibold text-slate-100">{r.rule}</span>
                        <span className="text-slate-400 ml-2">{r.detail}</span>
                      </div>
                      <Badge variant="amber">+{r.points} pts</Badge>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {selected.related_complaints && selected.related_complaints.length > 0 && (
              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wider text-amber-400 mb-2">
                  Related Complaints (Shared Indicator Correlations)
                </h4>
                <div className="space-y-2">
                  {selected.related_complaints.map((rel) => (
                    <div key={rel.complaint_id} className="p-3 rounded-lg bg-amber-500/5 border border-amber-500/25 flex flex-wrap items-center justify-between gap-2 text-xs">
                      <div>
                        <span className="font-mono font-semibold text-cyber-blue">{rel.case_number}</span>
                        <span className="text-slate-200 ml-2">{rel.title}</span>
                        <div className="text-[11px] text-slate-400 mt-1">
                          Shared: {rel.shared_indicators.map((s) => `${s.indicator_type}: ${s.value}`).join(' · ')}
                        </div>
                      </div>
                      <RiskBadge level={rel.risk_level} score={rel.risk_score} />
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}
