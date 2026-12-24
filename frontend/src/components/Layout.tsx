import React, { useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import {
  Activity,
  Bot,
  FileText,
  FolderLock,
  Gauge,
  Globe,
  LayoutDashboard,
  LogOut,
  Menu,
  Network,
  Radar,
  Settings,
  Shield,
  ShieldAlert,
  X,
} from 'lucide-react'
import { useAuth } from '@/context/AuthContext'
import { cn } from '@/lib/utils'
import { Badge } from '@/components/ui'

interface NavItem {
  to: string
  label: string
  icon: React.FC<{ className?: string }>
  adminOnly?: boolean
}

const NAV_ITEMS: NavItem[] = [
  { to: '/', label: 'Command Dashboard', icon: LayoutDashboard },
  { to: '/complaints', label: 'Complaint Intelligence', icon: FileText },
  { to: '/investigations', label: 'Agentic AI Lab', icon: Bot },
  { to: '/websites', label: 'Fraud Website Scanner', icon: Globe },
  { to: '/patrol', label: 'Cyber Patrolling', icon: Radar },
  { to: '/graph', label: 'Intelligence Graph', icon: Network },
  { to: '/risk', label: 'Risk Engine', icon: Gauge },
  { to: '/evidence', label: 'Evidence Vault', icon: FolderLock },
  { to: '/reports', label: 'Reports & Notices', icon: ShieldAlert },
  { to: '/admin', label: 'Administration', icon: Settings, adminOnly: true },
]

export function Layout() {
  const { user, logout, isAdmin } = useAuth()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const location = useLocation()

  const activeItem = NAV_ITEMS.find((n) =>
    n.to === '/' ? location.pathname === '/' : location.pathname.startsWith(n.to)
  )

  return (
    <div className="min-h-screen bg-navy-950 cyber-grid-bg text-slate-100 flex">
      {/* Mobile backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={cn(
          'fixed lg:sticky top-0 left-0 z-40 h-screen w-64 shrink-0 bg-navy-900/95 border-r border-navy-700/80 flex flex-col transition-transform duration-200',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
      >
        <div className="flex items-center justify-between px-4 h-16 border-b border-navy-700/80">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-cyber-accent to-cyan-500 flex items-center justify-center shadow-glow">
              <Shield className="h-5 w-5 text-white" />
            </div>
            <div>
              <div className="text-sm font-extrabold tracking-[0.16em] text-white leading-none">
                NETRATRACE
              </div>
              <div className="text-[9.5px] font-medium text-cyber-blue/90 tracking-widest mt-1">
                TN POLICE CYBER WING
              </div>
            </div>
          </div>
          <button
            className="lg:hidden text-slate-400 hover:text-white"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {NAV_ITEMS.filter((i) => !i.adminOnly || isAdmin).map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 px-3 py-2.5 rounded-lg text-[13px] font-medium transition-all duration-150 border',
                    isActive
                      ? 'bg-cyber-accent/20 text-white border-cyber-blue/40 shadow-glow'
                      : 'text-slate-400 hover:text-slate-100 hover:bg-navy-800/70 border-transparent'
                  )
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </NavLink>
            )
          })}
        </nav>

        {/* User panel */}
        <div className="p-3 border-t border-navy-700/80 bg-navy-950/60">
          <div className="flex items-center gap-2.5 px-2 py-2 rounded-lg bg-navy-850/90 border border-navy-700/60">
            <div className="h-8 w-8 rounded-full bg-cyber-accent/30 border border-cyber-blue/40 flex items-center justify-center text-xs font-bold text-cyber-blue shrink-0">
              {user?.full_name?.slice(0, 2).toUpperCase() || 'OP'}
            </div>
            <div className="min-w-0 flex-1">
              <div className="text-xs font-semibold text-white truncate">{user?.full_name}</div>
              <div className="flex items-center gap-1.5 mt-0.5">
                <Badge variant={user?.role === 'admin' ? 'red' : 'blue'} className="text-[9px] px-1.5 py-0">
                  {user?.role?.toUpperCase()}
                </Badge>
                {user?.badge_number && (
                  <span className="text-[10px] font-mono text-slate-400 truncate">
                    {user.badge_number}
                  </span>
                )}
              </div>
            </div>
          </div>
          <button
            onClick={logout}
            className="mt-2 w-full flex items-center justify-center gap-2 py-2 text-xs font-medium text-slate-400 hover:text-red-300 hover:bg-red-500/10 rounded-lg border border-transparent hover:border-red-500/30 transition-colors"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out Securely
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-20 h-16 bg-navy-900/85 backdrop-blur-md border-b border-navy-700/80 px-4 lg:px-6 flex items-center justify-between">
          <div className="flex items-center gap-3 min-w-0">
            <button
              className="lg:hidden p-2 rounded-lg text-slate-300 hover:bg-navy-800"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <h1 className="text-base font-bold text-white truncate">
                {activeItem?.label || 'NETRATRACE Command Centre'}
              </h1>
              <p className="text-[11px] text-slate-400 hidden sm:block">
                Agentic AI Cybercrime Intelligence · Fraud Detection · Local-First Analysis
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            <div className="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-[11px] text-emerald-300">
              <Activity className="h-3 w-3 animate-pulse" />
              <span>SYSTEM ACTIVE</span>
            </div>
            <Badge variant="violet" className="hidden sm:inline-flex">
              Hackathon 2026
            </Badge>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto space-y-5">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
