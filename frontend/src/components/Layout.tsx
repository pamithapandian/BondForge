import { useEffect, useState } from 'react'
import { Activity, BarChart3, ChevronLeft, ChevronRight, CircleDollarSign, Database, Gauge, LayoutDashboard, Menu, Settings, ShieldCheck, Wifi, WifiOff, X } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'

export type PageKey = 'dashboard' | 'pricing' | 'yield' | 'risk' | 'curve' | 'validation' | 'settings'
const links: { id: PageKey; label: string; icon: LucideIcon }[] = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'pricing', label: 'Bond pricing', icon: CircleDollarSign },
  { id: 'yield', label: 'Yield calculator', icon: Gauge },
  { id: 'risk', label: 'Risk analytics', icon: BarChart3 },
  { id: 'curve', label: 'Yield curve', icon: Activity },
  { id: 'validation', label: 'Validation & reports', icon: ShieldCheck },
  { id: 'settings', label: 'Settings', icon: Settings },
]
const titles: Record<PageKey, string> = { dashboard: 'Dashboard', pricing: 'Bond pricing', yield: 'Yield calculator', risk: 'Risk analytics', curve: 'Yield curve', validation: 'Validation & reports', settings: 'Settings' }

export function Layout({ page, setPage, online, children }: { page: PageKey; setPage: (page: PageKey) => void; online: boolean | null; children: React.ReactNode }) {
  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  useEffect(() => setMobileOpen(false), [page])
  const nav = <>
    <div className="brand"><div className="brand-mark"><Activity size={21} strokeWidth={2.5} /></div>{(!collapsed || mobileOpen) && <div><strong>BondForge</strong><small>FIXED INCOME INTELLIGENCE</small></div>}</div>
    <div className="nav-caption">WORKSPACE</div>
    <nav className="nav-list" aria-label="Main navigation">
      {links.map(item => <button key={item.id} onClick={() => setPage(item.id)} className={`nav-item ${page === item.id ? 'active' : ''}`} title={collapsed ? item.label : undefined} aria-current={page === item.id ? 'page' : undefined}>
        <item.icon size={18} /><span>{item.label}</span>{page === item.id && <span className="nav-active-dot" />}
      </button>)}
    </nav>
    <div className="sidebar-bottom"><div className="workspace-card"><div className="workspace-icon"><Database size={15} /></div><div><strong>Local workspace</strong><small>No account connected</small></div></div><div className="profile-row"><div className="profile-avatar">BF</div><div className="profile-copy"><strong>Analyst workspace</strong><small>Local session</small></div><span className="status-dot" /></div></div>
  </>
  return <div className="app-shell">
    {mobileOpen && <button className="mobile-scrim" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
    <aside className={`sidebar ${collapsed ? 'collapsed' : ''} ${mobileOpen ? 'mobile-open' : ''}`}>
      {nav}<button className="collapse-toggle" onClick={() => setCollapsed(!collapsed)} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}>{collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}</button>
      <button className="mobile-close" onClick={() => setMobileOpen(false)} aria-label="Close menu"><X size={20} /></button>
    </aside>
    <main className="main-area">
      <header className="topbar"><button className="mobile-menu" onClick={() => setMobileOpen(true)} aria-label="Open navigation"><Menu size={21} /></button><div className="crumb"><span>Workspace</span><span className="crumb-separator">/</span><strong>{titles[page]}</strong></div><div className={`connection-pill ${online ? 'connected' : online === false ? 'disconnected' : ''}`}><span className="connection-icon">{online ? <Wifi size={14} /> : <WifiOff size={14} />}</span><span>{online ? 'API connected' : online === false ? 'API unavailable' : 'Checking API'}</span></div></header>
      <div className="page-container">{children}<footer className="app-footer"><span>BondForge Analytics</span><span>Fixed income calculations powered by your Python API</span></footer></div>
    </main>
  </div>
}
