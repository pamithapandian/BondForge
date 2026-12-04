import { lazy, Suspense, useEffect, useState } from 'react'
import { Activity, CalendarClock, CircleDollarSign, Gauge, TrendingUp, Wallet } from 'lucide-react'
import { api } from './api/client'
import { Layout, type PageKey } from './components/Layout'
import { defaultBond } from './components/BondForm'
import { MetricCard } from './components/MetricCard'
const Dashboard = lazy(() => import('./pages/Dashboard').then(module => ({ default: module.Dashboard })))
const PricingPage = lazy(() => import('./pages/PricingPage').then(module => ({ default: module.PricingPage })))
const YieldPage = lazy(() => import('./pages/YieldPage').then(module => ({ default: module.YieldPage })))
const RiskPage = lazy(() => import('./pages/RiskPage').then(module => ({ default: module.RiskPage })))
const CurvePage = lazy(() => import('./pages/CurvePage').then(module => ({ default: module.CurvePage })))
const ValidationPage = lazy(() => import('./pages/ValidationPage').then(module => ({ default: module.ValidationPage })))
const SettingsPage = lazy(() => import('./pages/SettingsPage').then(module => ({ default: module.SettingsPage })))
import type { BondTerms, CurveResponse, PriceResponse, RiskSummary, YieldResponse } from './types/api'

export interface ActivityItem { id: string; bondKey: string; type: string; createdAt: string; currency: string; dirty: string; yieldRate?: string; duration?: string; dv01?: string }
export default function App() {
  const [page, setPage] = useState<PageKey>('dashboard')
  const [bond, setBond] = useState<BondTerms>(defaultBond)
  const [currency, setCurrency] = useState('USD')
  const [holidays, setHolidays] = useState<string[]>([])
  const [weekends, setWeekends] = useState<number[]>([5, 6])
  const [online, setOnline] = useState<boolean | null>(null)
  const [activity, setActivity] = useState<ActivityItem[]>([])
  const [latestPrice, setLatestPrice] = useState<PriceResponse | null>(null)
  const [latestYield, setLatestYield] = useState<YieldResponse | null>(null)
  const [latestRisk, setLatestRisk] = useState<RiskSummary | null>(null)
  const [latestCurve, setLatestCurve] = useState<CurveResponse | null>(null)
  const apiBase = import.meta.env.VITE_API_BASE_URL || '/api/v1'
  useEffect(() => {
    let active = true
    const check = () => api.health().then(() => active && setOnline(true)).catch(() => active && setOnline(false))
    void check()
    const timer = window.setInterval(check, 30000)
    return () => { active = false; window.clearInterval(timer) }
  }, [])
  const record = (item: Omit<ActivityItem, 'id' | 'createdAt' | 'bondKey'>) => setActivity(current => [{ ...item, bondKey: `${currency}:${JSON.stringify(bond)}`, id: crypto.randomUUID(), createdAt: new Date().toISOString() }, ...current])
  const onPrice = (result: PriceResponse) => { setLatestPrice(result); record({ type: 'Bond price', currency: result.currency, dirty: result.dirty_price }) }
  const onYield = (result: YieldResponse) => { setLatestYield(result); record({ type: 'Yield solve', currency: result.currency, dirty: result.dirty_price, yieldRate: result.yield_rate }) }
  const onRisk = (result: RiskSummary) => { setLatestRisk(result); record({ type: 'Risk analysis', currency: result.currency, dirty: result.dirty_price, yieldRate: result.yield_rate, duration: result.modified_duration, dv01: result.dv01 }) }
  const onCurvePrice = (result: { currency: string; dirty_price: string }) => record({ type: 'Curve valuation', currency: result.currency, dirty: result.dirty_price })
  const onCurve = (result: CurveResponse) => setLatestCurve(result)
  const props = { bond, setBond, currency, setCurrency, holidays, setHolidays, weekends, setWeekends, onPrice, onYield, onRisk, onCurvePrice, curve: latestCurve, setCurve: onCurve }
  let content: React.ReactNode
  switch (page) {
    case 'dashboard': content = <Dashboard activity={activity} latestPrice={latestPrice} latestYield={latestYield} latestRisk={latestRisk} curve={latestCurve} navigate={setPage} />; break
    case 'pricing': content = <PricingPage {...props} />; break
    case 'yield': content = <YieldPage {...props} />; break
    case 'risk': content = <RiskPage {...props} />; break
    case 'curve': content = <CurvePage {...props} />; break
    case 'validation': content = <ValidationPage />; break
    case 'settings': content = <SettingsPage online={online} apiBase={apiBase} holidays={holidays} setHolidays={setHolidays} weekends={weekends} setWeekends={setWeekends} currency={currency} setCurrency={setCurrency} />; break
  }
  const money = (value?: string | null, unit = currency) => value ? `${unit} ${Number(value).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : '—'
  return <Layout page={page} setPage={setPage} online={online}>
    {page === 'dashboard' && <div className="dash-hero"><div><div className="eyebrow">FIXED INCOME WORKSPACE</div><h1>Good {new Date().getHours() < 12 ? 'morning' : new Date().getHours() < 18 ? 'afternoon' : 'evening'}.</h1><p>Analyze bond value, yield and risk with your connected pricing engine.</p></div><div className="hero-date"><CalendarClock size={16} />{new Date().toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' })}</div></div>}
    {page === 'dashboard' && <div className="metrics-grid"><MetricCard label="Bonds analyzed" value={String(new Set(activity.map(item => item.bondKey)).size)} note="Unique terms · this session" icon={Wallet} /><MetricCard label="Latest valuation" value={activity[0] ? money(activity[0].dirty, activity[0].currency) : '—'} note="Dirty price · latest result" icon={CircleDollarSign} tone="green" /><MetricCard label="Average yield" value={activity.some(item => item.yieldRate) ? `${(activity.filter(item => item.yieldRate).reduce((sum, item) => sum + Number(item.yieldRate), 0) / activity.filter(item => item.yieldRate).length * 100).toFixed(3)}%` : '—'} note="Session yield calculations" icon={TrendingUp} tone="violet" /><MetricCard label="Modified duration" value={latestRisk ? `${Number(latestRisk.modified_duration).toFixed(3)} yr` : '—'} note="Latest risk response" icon={Gauge} tone="amber" /><MetricCard label="DV01" value={latestRisk ? money(latestRisk.dv01, latestRisk.currency) : '—'} note="Per basis point" icon={Activity} tone="blue" /></div>}
    <Suspense fallback={<div className="request-state loading-state page-loading"><span className="spin">◌</span>Loading workspace…</div>}>{content}</Suspense>
  </Layout>
}
