import React, { useEffect, useState } from 'react'
import { Download, FileSpreadsheet, FileText, Plus, ShieldAlert } from 'lucide-react'
import { apiFetch, downloadProtectedFile } from '@/lib/api'
import type { Complaint, ReportItem } from '@/lib/types'
import { formatDateTime } from '@/lib/utils'
import {
  Badge,
  Button,
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  Label,
  Select,
  Textarea,
} from '@/components/ui'
import { RiskBadge } from '@/components/RiskBadge'
import { PageLoader } from '@/components/LoadingScreen'

export function ReportsPage() {
  const [reports, setReports] = useState<ReportItem[]>([])
  const [complaints, setComplaints] = useState<Complaint[]>([])
  const [loading, setLoading] = useState(true)
  const [complaintId, setComplaintId] = useState('')
  const [reportType, setReportType] = useState<'investigation' | 'legal_notice_draft'>('investigation')
  const [observations, setObservations] = useState('')
  const [generating, setGenerating] = useState(false)
  const [msg, setMsg] = useState<string | null>(null)

  const load = async () => {
    setLoading(true)
    const [reps, comps] = await Promise.all([
      apiFetch<ReportItem[]>('/api/reports'),
      apiFetch<Complaint[]>('/api/complaints'),
    ])
    setReports(reps)
    setComplaints(comps)
    if (!complaintId && comps.length > 0) setComplaintId(String(comps[0].id))
    setLoading(false)
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const generate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!complaintId) return
    setGenerating(true)
    setMsg(null)
    try {
      const rep = await apiFetch<ReportItem>('/api/reports/generate', {
        method: 'POST',
        body: JSON.stringify({
          complaint_id: Number(complaintId),
          report_type: reportType,
          analyst_observations: observations,
        }),
      })
      setMsg(`Generated ${rep.report_code} (${rep.report_type === 'legal_notice_draft' ? 'Draft Legal Notice' : 'Investigation Report'}) with PDF, CSV, and Excel exports.`)
      setObservations('')
      load()
    } catch (err: any) {
      setMsg(`Error: ${err.message}`)
    } finally {
      setGenerating(false)
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-2.5 px-3.5 py-2.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-200 text-xs">
        <ShieldAlert className="h-4 w-4 text-amber-400 shrink-0" />
        <span>
          Generated legal notices are strictly <strong>DRAFT TEMPLATES FOR AUTHORISED OFFICER REVIEW ONLY</strong>.
          Verify all indicators and obtain supervisory approval before issuing to intermediaries or financial institutions.
        </span>
      </div>

      {msg && (
        <div className="px-4 py-2.5 rounded-lg bg-emerald-500/15 border border-emerald-500/40 text-emerald-200 text-xs">{msg}</div>
      )}

      {/* Generator Form */}
      <Card className="border-cyber-blue/30">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Plus className="h-4 w-4 text-cyber-blue" />
            Generate Investigation Report / Draft Legal Notice
          </CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={generate} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <Label>Select Complaint *</Label>
                <Select value={complaintId} onChange={(e) => setComplaintId(e.target.value)} required>
                  {complaints.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.case_number} — {c.title} ({c.risk_level})
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <Label>Document Type</Label>
                <Select value={reportType} onChange={(e) => setReportType(e.target.value as any)}>
                  <option value="investigation">Comprehensive Investigation Report (PDF / CSV / XLSX)</option>
                  <option value="legal_notice_draft">Draft Legal Notice — Officer Review Only (PDF / CSV / XLSX)</option>
                </Select>
              </div>
            </div>
            <div>
              <Label>Analyst Observations / Supervisory Notes</Label>
              <Textarea
                rows={3}
                value={observations}
                onChange={(e) => setObservations(e.target.value)}
                placeholder="Add preliminary officer notes, modus operandi remarks, or preservation instructions..."
              />
            </div>
            <div className="flex justify-end">
              <Button type="submit" disabled={generating || !complaintId}>
                <FileText className="h-4 w-4" />
                {generating ? 'Generating PDF, CSV & Excel...' : 'Generate Report Package'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Reports Registry */}
      <Card>
        <CardHeader>
          <CardTitle>Generated Report Archive ({reports.length})</CardTitle>
        </CardHeader>
        <CardContent className="p-0 overflow-x-auto">
          {loading ? (
            <PageLoader label="Loading report archive..." />
          ) : (
            <table className="w-full text-left text-xs">
              <thead className="bg-navy-950/70 uppercase tracking-wider text-slate-400 border-b border-navy-700">
                <tr>
                  <th className="px-4 py-3">Report Code</th>
                  <th className="px-4 py-3">Title & Type</th>
                  <th className="px-4 py-3">Risk</th>
                  <th className="px-4 py-3">Contents</th>
                  <th className="px-4 py-3">Generated</th>
                  <th className="px-4 py-3 text-right">Downloads</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-700/60">
                {reports.map((r) => (
                  <tr key={r.id} className="hover:bg-navy-850/60">
                    <td className="px-4 py-3 font-mono text-cyber-blue whitespace-nowrap">
                      <div>{r.report_code}</div>
                      {r.is_simulated && <Badge variant="amber" className="text-[9px] mt-1">SIM</Badge>}
                    </td>
                    <td className="px-4 py-3 max-w-xs">
                      <div className="font-semibold text-white truncate">{r.title}</div>
                      <Badge variant={r.report_type === 'legal_notice_draft' ? 'amber' : 'blue'} className="mt-1 text-[9px]">
                        {r.report_type === 'legal_notice_draft' ? 'DRAFT LEGAL NOTICE' : 'INVESTIGATION REPORT'}
                      </Badge>
                    </td>
                    <td className="px-4 py-3"><RiskBadge level={r.risk_level} score={r.risk_score} /></td>
                    <td className="px-4 py-3 text-slate-400">
                      {r.payload_snapshot?.indicator_count ?? 0} ind · {r.payload_snapshot?.related_cases_count ?? 0} linked · {r.payload_snapshot?.evidence_count ?? 0} ev
                    </td>
                    <td className="px-4 py-3 text-slate-400 whitespace-nowrap">{formatDateTime(r.created_at)}</td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <div className="inline-flex gap-1.5">
                        {r.has_pdf && (
                          <Button size="sm" variant="primary" onClick={() => downloadProtectedFile(`/api/reports/${r.id}/download/pdf`, `${r.report_code}.pdf`)}>
                            <Download className="h-3 w-3" /> PDF
                          </Button>
                        )}
                        {r.has_csv && (
                          <Button size="sm" variant="outline" onClick={() => downloadProtectedFile(`/api/reports/${r.id}/download/csv`, `${r.report_code}.csv`)}>
                            <Download className="h-3 w-3" /> CSV
                          </Button>
                        )}
                        {r.has_xlsx && (
                          <Button size="sm" variant="secondary" onClick={() => downloadProtectedFile(`/api/reports/${r.id}/download/xlsx`, `${r.report_code}.xlsx`)}>
                            <FileSpreadsheet className="h-3 w-3" /> XLSX
                          </Button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
