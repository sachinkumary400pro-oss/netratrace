import React, { useEffect, useState } from 'react'
import {
  Activity,
  Cpu,
  Database,
  Plus,
  ScrollText,
  Settings,
  ShieldCheck,
  Users,
} from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { useAuth } from '@/context/AuthContext'
import type { User } from '@/lib/types'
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
} from '@/components/ui'
import { PageLoader } from '@/components/LoadingScreen'

interface AuditEntry {
  id: number
  username: string
  role: string
  action: string
  resource_type: string
  resource_id?: string | null
  status: string
  ip_address?: string | null
  created_at: string
}

export function AdminPage() {
  const { isAdmin } = useAuth()
  const [users, setUsers] = useState<User[]>([])
  const [logs, setLogs] = useState<AuditEntry[]>([])
  const [health, setHealth] = useState<any>(null)
  const [settings, setSettings] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [showAddUser, setShowAddUser] = useState(false)
  const [toast, setToast] = useState<string | null>(null)

  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [fullName, setFullName] = useState('')
  const [badgeNo, setBadgeNo] = useState('')
  const [role, setRole] = useState<'admin' | 'investigator'>('investigator')
  const [password, setPassword] = useState('')

  const load = async () => {
    setLoading(true)
    try {
      const [h, u, l, s] = await Promise.all([
        apiFetch('/api/admin/health-monitor'),
        isAdmin ? apiFetch<User[]>('/api/admin/users') : Promise.resolve([]),
        isAdmin ? apiFetch<AuditEntry[]>('/api/admin/audit-logs') : Promise.resolve([]),
        isAdmin ? apiFetch<any[]>('/api/admin/settings') : Promise.resolve([]),
      ])
      setHealth(h)
      setUsers(u)
      setLogs(l)
      setSettings(s)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAdmin])

  const createUser = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await apiFetch('/api/admin/users', {
        method: 'POST',
        body: JSON.stringify({ username, email, full_name: fullName, badge_number: badgeNo || null, role, password }),
      })
      setShowAddUser(false)
      setUsername('')
      setEmail('')
      setFullName('')
      setBadgeNo('')
      setPassword('')
      setToast('New authorised user created.')
      load()
    } catch (err: any) {
      setToast(`Error: ${err.message}`)
    }
  }

  const toggleUserActive = async (u: User) => {
    try {
      await apiFetch(`/api/admin/users/${u.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ is_active: !u.is_active }),
      })
      load()
    } catch (err: any) {
      setToast(`Error: ${err.message}`)
    }
  }

  if (loading) return <PageLoader label="Loading administration telemetry..." />

  return (
    <div className="space-y-5">
      {!isAdmin && (
        <Card className="p-6 border-red-500/40 text-red-200 text-sm">
          Administrator role required to manage users, roles, audit logs, and system settings.
        </Card>
      )}

      {toast && (
        <div className="px-4 py-2.5 rounded-lg bg-sky-500/15 border border-sky-500/40 text-sky-200 text-xs">{toast}</div>
      )}

      {/* System Health Grid */}
      {health && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Card className="p-4">
            <div className="flex items-center gap-2 text-emerald-400 text-xs font-semibold uppercase tracking-wider mb-2">
              <Database className="h-4 w-4" /> Database Monitor
            </div>
            <div className="text-lg font-bold text-white uppercase">{health.database.dialect} · {health.database.status}</div>
            <div className="text-xs text-slate-400 mt-1 font-mono">Size: {health.database.size_kb} KB</div>
            <div className="grid grid-cols-2 gap-1.5 mt-3 text-[11px] font-mono">
              {Object.entries(health.database.tables).map(([k, v]: any) => (
                <div key={k} className="flex justify-between px-2 py-1 rounded bg-navy-950/70">
                  <span className="text-slate-400">{k}</span>
                  <span className="text-white">{v}</span>
                </div>
              ))}
            </div>
          </Card>

          <Card className="p-4">
            <div className="flex items-center gap-2 text-cyber-blue text-xs font-semibold uppercase tracking-wider mb-2">
              <Cpu className="h-4 w-4" /> AI & NLP Engine
            </div>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between">
                <span className="text-slate-400">Ollama Local LLM</span>
                <Badge variant={health.ai_engine.ollama.available ? 'emerald' : 'amber'}>
                  {health.ai_engine.ollama.available ? 'ONLINE' : 'FALLBACK'}
                </Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">NLP Pipeline</span>
                <span className="font-mono text-slate-200">{health.ai_engine.nlp.mode}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Local-Only Processing</span>
                <Badge variant="emerald">ENFORCED</Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Python Runtime</span>
                <span className="font-mono text-slate-200">{health.python_version}</span>
              </div>
            </div>
          </Card>

          <Card className="p-4">
            <div className="flex items-center gap-2 text-cyan-400 text-xs font-semibold uppercase tracking-wider mb-2">
              <ShieldCheck className="h-4 w-4" /> Security Guardrails
            </div>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between"><span className="text-slate-400">JWT Auth</span><Badge variant="emerald">ACTIVE</Badge></div>
              <div className="flex justify-between"><span className="text-slate-400">RBAC</span><Badge variant="emerald">ACTIVE</Badge></div>
              <div className="flex justify-between"><span className="text-slate-400">SSRF Protection</span><Badge variant={health.security.ssrf_protection ? 'emerald' : 'red'}>{health.security.ssrf_protection ? 'STRICT' : 'OFF'}</Badge></div>
              <div className="flex justify-between"><span className="text-slate-400">Rate Limit</span><span className="font-mono text-white">{health.security.rate_limit_rpm} req/min</span></div>
              <div className="flex justify-between"><span className="text-slate-400">Max Upload</span><span className="font-mono text-white">{health.security.max_upload_mb} MB</span></div>
            </div>
          </Card>
        </div>
      )}

      {isAdmin && (
        <>
          {/* User Management */}
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="flex items-center gap-2">
                <Users className="h-4 w-4 text-cyber-blue" />
                User & Role Management ({users.length})
              </CardTitle>
              <Button size="sm" onClick={() => setShowAddUser(true)}>
                <Plus className="h-3.5 w-3.5" /> Add Officer
              </Button>
            </CardHeader>
            <CardContent className="p-0 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-navy-950/70 uppercase tracking-wider text-slate-400 border-b border-navy-700">
                  <tr>
                    <th className="px-4 py-3">Officer</th>
                    <th className="px-4 py-3">Username</th>
                    <th className="px-4 py-3">Role</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Last Login</th>
                    <th className="px-4 py-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-navy-700/60">
                  {users.map((u) => (
                    <tr key={u.id} className="hover:bg-navy-850/60">
                      <td className="px-4 py-3">
                        <div className="font-semibold text-white">{u.full_name}</div>
                        <div className="text-[10px] text-slate-400">{u.email} · {u.badge_number || '—'}</div>
                      </td>
                      <td className="px-4 py-3 font-mono text-cyber-blue">{u.username}</td>
                      <td className="px-4 py-3"><Badge variant={u.role === 'admin' ? 'red' : 'blue'}>{u.role.toUpperCase()}</Badge></td>
                      <td className="px-4 py-3"><Badge variant={u.is_active ? 'emerald' : 'default'}>{u.is_active ? 'ACTIVE' : 'DISABLED'}</Badge></td>
                      <td className="px-4 py-3 text-slate-400">{formatDateTime(u.last_login_at)}</td>
                      <td className="px-4 py-3 text-right">
                        <Button size="sm" variant="outline" onClick={() => toggleUserActive(u)}>
                          {u.is_active ? 'Disable' : 'Enable'}
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>

          {/* Settings Snapshot & Audit Logs */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <Card className="lg:col-span-1">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Settings className="h-4 w-4 text-cyan-400" />
                  System Settings
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-xs">
                {settings.map((s) => (
                  <div key={s.key} className="p-3 rounded-lg bg-navy-950/75 border border-navy-700">
                    <div className="font-mono font-semibold text-cyber-blue">{s.key}</div>
                    <p className="text-[11px] text-slate-400 mt-0.5">{s.description}</p>
                    <pre className="mt-2 text-[10px] text-slate-300 overflow-x-auto">{JSON.stringify(s.value, null, 2)}</pre>
                  </div>
                ))}
              </CardContent>
            </Card>

            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <ScrollText className="h-4 w-4 text-amber-400" />
                  Security Audit Logs ({logs.length})
                </CardTitle>
              </CardHeader>
              <CardContent className="p-0 max-h-[460px] overflow-y-auto overflow-x-auto">
                <table className="w-full text-left text-[11px]">
                  <thead className="bg-navy-950/70 uppercase text-slate-400 border-b border-navy-700 sticky top-0">
                    <tr>
                      <th className="px-3 py-2">Time</th>
                      <th className="px-3 py-2">User</th>
                      <th className="px-3 py-2">Action</th>
                      <th className="px-3 py-2">Resource</th>
                      <th className="px-3 py-2">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-navy-700/50 font-mono">
                    {logs.map((l) => (
                      <tr key={l.id} className="hover:bg-navy-850/60">
                        <td className="px-3 py-2 text-slate-400 whitespace-nowrap">{formatDateTime(l.created_at)}</td>
                        <td className="px-3 py-2 text-cyber-blue">{l.username}</td>
                        <td className="px-3 py-2 text-slate-100">{l.action}</td>
                        <td className="px-3 py-2 text-slate-400">{l.resource_type}:{l.resource_id || '—'}</td>
                        <td className="px-3 py-2">
                          <Badge variant={l.status === 'success' ? 'emerald' : 'red'} className="text-[9px]">{l.status}</Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </CardContent>
            </Card>
          </div>

          <Modal open={showAddUser} onClose={() => setShowAddUser(false)} title="Create Authorised Officer Account">
            <form onSubmit={createUser} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div><Label>Username *</Label><Input value={username} onChange={(e) => setUsername(e.target.value)} required /></div>
                <div><Label>Badge Number</Label><Input value={badgeNo} onChange={(e) => setBadgeNo(e.target.value)} placeholder="TNP-CC-..." /></div>
              </div>
              <div><Label>Full Name *</Label><Input value={fullName} onChange={(e) => setFullName(e.target.value)} required /></div>
              <div><Label>Email *</Label><Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <Label>Role</Label>
                  <Select value={role} onChange={(e) => setRole(e.target.value as any)}>
                    <option value="investigator">Investigator</option>
                    <option value="admin">Administrator</option>
                  </Select>
                </div>
                <div><Label>Password *</Label><Input type="password" minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} required /></div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <Button type="button" variant="ghost" onClick={() => setShowAddUser(false)}>Cancel</Button>
                <Button type="submit">Create Officer</Button>
              </div>
            </form>
          </Modal>
        </>
      )}
    </div>
  )
}
