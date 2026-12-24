import React, { useEffect, useState } from 'react'
import {
  CheckCircle2,
  Download,
  FolderLock,
  History,
  ShieldCheck,
  Upload,
  XCircle,
} from 'lucide-react'
import { apiFetch, downloadProtectedFile } from '@/lib/api'
import type { Complaint, EvidenceItem } from '@/lib/types'
import { formatBytes, formatDateTime } from '@/lib/utils'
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
import { PageLoader } from '@/components/LoadingScreen'

export function EvidencePage() {
  const [items, setItems] = useState<EvidenceItem[]>([])
  const [complaints, setComplaints] = useState<Complaint[]>([])
  const [loading, setLoading] = useState(true)
  const [showUpload, setShowUpload] = useState(false)
  const [custodyItem, setCustodyItem] = useState<EvidenceItem | null>(null)
  const [toast, setToast] = useState<{ type: 'ok' | 'err'; text: string } | null>(null)

  // Upload form
  const [title, setTitle] = useState('')
  const [evType, setEvType] = useState('document')
  const [complaintId, setComplaintId] = useState('')
  const [description, setDescription] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)

  const load = async () => {
    setLoading(true)
    const [ev, comps] = await Promise.all([
      apiFetch<EvidenceItem[]>('/api/evidence'),
      apiFetch<Complaint[]>('/api/complaints'),
    ])
    setItems(ev)
    setComplaints(comps)
    setLoading(false)
  }

  useEffect(() => {
    load()
  }, [])

  const notify = (type: 'ok' | 'err', text: string) => {
    setToast({ type, text })
    setTimeout(() => setToast(null), 5000)
  }

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file) return
    setUploading(true)
    try {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('title', title)
      fd.append('evidence_type', evType)
      fd.append('description', description)
      if (complaintId) fd.append('complaint_id', complaintId)
      const created = await apiFetch<EvidenceItem>('/api/evidence/upload', {
        method: 'POST',
        body: fd,
      })
      setShowUpload(false)
      setTitle('')
      setDescription('')
      setComplaintId('')
      setFile(null)
      notify('ok', `Evidence ${created.evidence_code} vaulted with SHA-256: ${created.sha256_hash.slice(0, 16)}...`)
      load()
    } catch (err: any) {
      notify('err', err.message)
    } finally {
      setUploading(false)
    }
  }

  const verifyHash = async (item: EvidenceItem) => {
    try {
      const res = await apiFetch<{ verified: boolean; status: string; actual_hash: string | null }>(
        `/api/evidence/${item.id}/verify`,
        { method: 'POST' }
      )
      if (res.verified) {
        notify('ok', `Integrity VERIFIED for ${item.evidence_code}: SHA-256 matches vault baseline.`)
      } else {
        notify('err', `ALERT: Integrity check FAILED (${res.status}) for ${item.evidence_code}!`)
      }
      load()
    } catch (err: any) {
      notify('err', err.message)
    }
  }

  const downloadFile = async (item: EvidenceItem) => {
    try {
      await downloadProtectedFile(`/api/evidence/${item.id}/download`, item.file_name)
      load()
    } catch (err: any) {
      notify('err', err.message)
    }
  }

  return (
    <div className="space-y-5">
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

      <Card className="border-cyber-blue/25">
        <CardContent className="p-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-emerald-500/15 border border-emerald-500/35 flex items-center justify-center">
              <FolderLock className="h-5 w-5 text-emerald-400" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-white">SHA-256 Digital Evidence Vault</h2>
              <p className="text-xs text-slate-400">
                Tamper-evident hashing, integrity re-verification, and immutable chain-of-custody logs.
              </p>
            </div>
          </div>
          <Button size="sm" onClick={() => setShowUpload(true)}>
            <Upload className="h-3.5 w-3.5" /> Vault New Evidence
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Vaulted Evidence Items ({items.length})</CardTitle>
        </CardHeader>
        <CardContent className="p-0 overflow-x-auto">
          {loading ? (
            <PageLoader label="Loading digital evidence vault..." />
          ) : (
            <table className="w-full text-left text-xs">
              <thead className="bg-navy-950/70 uppercase tracking-wider text-slate-400 border-b border-navy-700">
                <tr>
                  <th className="px-4 py-3">Evidence ID</th>
                  <th className="px-4 py-3">Title & File</th>
                  <th className="px-4 py-3">Size</th>
                  <th className="px-4 py-3">SHA-256 Digest</th>
                  <th className="px-4 py-3">Integrity</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-700/60">
                {items.map((item) => (
                  <tr key={item.id} className="hover:bg-navy-850/60">
                    <td className="px-4 py-3 font-mono text-cyber-blue whitespace-nowrap">
                      <div>{item.evidence_code}</div>
                      {item.is_simulated && <Badge variant="amber" className="text-[9px] mt-1">SIM</Badge>}
                    </td>
                    <td className="px-4 py-3 max-w-xs">
                      <div className="font-semibold text-white truncate">{item.title}</div>
                      <div className="text-slate-400 font-mono text-[10px] mt-0.5 truncate">
                        {item.file_name} · {item.evidence_type}
                      </div>
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-300 whitespace-nowrap">{formatBytes(item.file_size)}</td>
                    <td className="px-4 py-3 font-mono text-[10.5px] text-slate-300 max-w-[210px] truncate" title={item.sha256_hash}>
                      {item.sha256_hash}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      {item.integrity_status === 'verified' ? (
                        <Badge variant="emerald"><CheckCircle2 className="h-3 w-3" /> VERIFIED</Badge>
                      ) : (
                        <Badge variant="red"><XCircle className="h-3 w-3" /> {item.integrity_status.toUpperCase()}</Badge>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <div className="inline-flex items-center gap-1.5">
                        <Button size="sm" variant="outline" onClick={() => verifyHash(item)} title="Verify SHA-256">
                          <ShieldCheck className="h-3.5 w-3.5" /> Verify
                        </Button>
                        <Button size="sm" variant="secondary" onClick={() => setCustodyItem(item)} title="Chain of Custody">
                          <History className="h-3.5 w-3.5" />
                        </Button>
                        <Button size="sm" variant="ghost" onClick={() => downloadFile(item)} title="Secure Download">
                          <Download className="h-3.5 w-3.5" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>

      {/* Upload Modal */}
      <Modal open={showUpload} onClose={() => setShowUpload(false)} title="Upload Evidence to SHA-256 Vault">
        <form onSubmit={handleUpload} className="space-y-3.5">
          <div>
            <Label>Evidence Title *</Label>
            <Input value={title} onChange={(e) => setTitle(e.target.value)} required placeholder="e.g., WhatsApp Screenshot Capture" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label>Evidence Type</Label>
              <Select value={evType} onChange={(e) => setEvType(e.target.value)}>
                <option value="document">Document</option>
                <option value="screenshot">Screenshot</option>
                <option value="log">Transaction / Server Log</option>
                <option value="url_snapshot">URL Snapshot</option>
              </Select>
            </div>
            <div>
              <Label>Link to Complaint (optional)</Label>
              <Select value={complaintId} onChange={(e) => setComplaintId(e.target.value)}>
                <option value="">— Unlinked —</option>
                {complaints.map((c) => (
                  <option key={c.id} value={c.id}>{c.case_number}</option>
                ))}
              </Select>
            </div>
          </div>
          <div>
            <Label>Description / Acquisition Notes</Label>
            <Textarea rows={2} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <div>
            <Label>Evidence File * (Executables blocked for security)</Label>
            <input
              type="file"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              required
              className="block w-full text-xs text-slate-300 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-cyber-accent file:text-white"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="ghost" onClick={() => setShowUpload(false)}>Cancel</Button>
            <Button type="submit" disabled={uploading || !file}>
              {uploading ? 'Hashing & Vaulting...' : 'Vault Evidence'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Chain of Custody Modal */}
      <Modal
        open={!!custodyItem}
        onClose={() => setCustodyItem(null)}
        title={custodyItem ? `Chain of Custody — ${custodyItem.evidence_code}` : ''}
        wide
      >
        {custodyItem && (
          <div className="space-y-4 text-xs">
            <div className="p-3 rounded-lg bg-navy-950/80 border border-navy-700 font-mono break-all">
              <div className="text-[10px] text-slate-400 uppercase mb-1">Baseline SHA-256 Digest</div>
              <div className="text-emerald-300">{custodyItem.sha256_hash}</div>
            </div>
            <div className="space-y-2">
              {custodyItem.chain_of_custody.map((ev, i) => (
                <div key={i} className="p-3 rounded-lg bg-navy-950/70 border border-navy-700/80 flex flex-col gap-1">
                  <div className="flex items-center justify-between gap-2">
                    <Badge variant={ev.action.includes('FAILED') ? 'red' : 'emerald'}>{ev.action}</Badge>
                    <span className="text-slate-400">{formatDateTime(ev.timestamp)}</span>
                  </div>
                  <div className="text-slate-200">{ev.notes}</div>
                  <div className="text-[10px] text-slate-500 font-mono">Actor: {ev.actor} · Hash: {ev.sha256.slice(0, 32)}...</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}
