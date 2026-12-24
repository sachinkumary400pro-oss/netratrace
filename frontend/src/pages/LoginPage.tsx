import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertCircle, Eye, EyeOff, Lock, Shield, UserCheck } from 'lucide-react'
import { useAuth } from '@/context/AuthContext'
import { Button, Input, Label } from '@/components/ui'

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('investigator')
  const [password, setPassword] = useState('NetraOfficer@2026')
  const [showPw, setShowPw] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      await login(username, password)
      navigate('/')
    } catch (err: any) {
      setError(err.message || 'Authentication failed')
    } finally {
      setLoading(false)
    }
  }

  const fillDemo = (role: 'admin' | 'investigator') => {
    if (role === 'admin') {
      setUsername('admin')
      setPassword('NetraAdmin@2026')
    } else {
      setUsername('investigator')
      setPassword('NetraOfficer@2026')
    }
    setError(null)
  }

  return (
    <div className="min-h-screen bg-navy-950 cyber-grid-bg flex items-center justify-center p-4 relative overflow-hidden">
      {/* Ambient glows */}
      <div className="pointer-events-none absolute -top-32 -left-32 h-96 w-96 rounded-full bg-cyber-accent/15 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-32 -right-32 h-96 w-96 rounded-full bg-cyan-500/10 blur-3xl" />

      <div className="relative z-10 w-full max-w-4xl grid md:grid-cols-5 glass-panel rounded-2xl overflow-hidden border border-cyber-blue/25">
        {/* Left branding column */}
        <div className="md:col-span-2 bg-gradient-to-br from-navy-850 via-navy-900 to-navy-950 p-8 flex flex-col justify-between border-b md:border-b-0 md:border-r border-navy-700/80">
          <div>
            <div className="flex items-center gap-3 mb-6">
              <div className="h-11 w-11 rounded-xl bg-gradient-to-br from-cyber-accent to-cyan-500 flex items-center justify-center shadow-glow">
                <Shield className="h-6 w-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-extrabold tracking-[0.18em] text-white">NETRATRACE</h1>
                <p className="text-[10px] text-cyber-blue tracking-widest uppercase">
                  Tamil Nadu Police Hackathon 2026
                </p>
              </div>
            </div>
            <h2 className="text-lg font-semibold text-white leading-snug">
              Agentic AI-Powered Cybercrime Intelligence Command Centre
            </h2>
            <p className="text-xs text-slate-400 mt-3 leading-relaxed">
              Authorised investigative platform for complaint intelligence, digital indicator
              extraction, SSRF-safe fraud website inspection, automated cyber patrolling,
              relationship graph intelligence, and SHA-256 verified digital evidence management.
            </p>
          </div>

          <div className="mt-8 space-y-2 text-[11px] text-slate-400">
            <div className="flex items-center gap-2">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
              Local-first AI processing (Ollama + fallback)
            </div>
            <div className="flex items-center gap-2">
              <span className="h-1.5 w-1.5 rounded-full bg-sky-400" />
              JWT Authentication & Role-Based Access Control
            </div>
            <div className="flex items-center gap-2">
              <span className="h-1.5 w-1.5 rounded-full bg-amber-400" />
              Preliminary scores — never automated guilt attribution
            </div>
          </div>
        </div>

        {/* Right login form */}
        <div className="md:col-span-3 p-8 bg-navy-900/60 flex flex-col justify-center">
          <div className="mb-6">
            <div className="flex items-center gap-2 text-cyber-blue text-xs font-semibold uppercase tracking-widest mb-1">
              <Lock className="h-3.5 w-3.5" />
              Restricted Authorised Access
            </div>
            <h3 className="text-xl font-bold text-white">Sign in to Command Centre</h3>
          </div>

          {error && (
            <div className="mb-4 flex items-center gap-2 rounded-lg bg-red-500/15 border border-red-500/40 px-3 py-2.5 text-xs text-red-300">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <Label htmlFor="username">Officer Username</Label>
              <Input
                id="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Enter username"
                autoComplete="username"
                required
              />
            </div>

            <div>
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <Input
                  id="password"
                  type={showPw ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter password"
                  autoComplete="current-password"
                  required
                  className="pr-10"
                />
                <button
                  type="button"
                  onClick={() => setShowPw((v) => !v)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
                  aria-label="Toggle password visibility"
                >
                  {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <Button type="submit" size="lg" className="w-full" disabled={loading}>
              {loading ? 'Authenticating...' : 'Access NETRATRACE'}
            </Button>
          </form>

          <div className="mt-6 pt-5 border-t border-navy-700/80">
            <div className="text-[11px] text-slate-400 mb-2.5 flex items-center gap-1.5">
              <UserCheck className="h-3.5 w-3.5 text-cyber-blue" />
              Hackathon Demo Credentials (click to autofill):
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <button
                type="button"
                onClick={() => fillDemo('investigator')}
                className="text-left p-2.5 rounded-lg bg-navy-950/70 hover:bg-navy-800 border border-navy-700 hover:border-cyber-blue/40 transition-colors"
              >
                <div className="text-xs font-semibold text-sky-300">Investigator Role</div>
                <div className="text-[10px] font-mono text-slate-400 mt-0.5">investigator</div>
              </button>
              <button
                type="button"
                onClick={() => fillDemo('admin')}
                className="text-left p-2.5 rounded-lg bg-navy-950/70 hover:bg-navy-800 border border-navy-700 hover:border-red-500/40 transition-colors"
              >
                <div className="text-xs font-semibold text-red-300">Administrator Role</div>
                <div className="text-[10px] font-mono text-slate-400 mt-0.5">admin</div>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
