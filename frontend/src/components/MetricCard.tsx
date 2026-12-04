import type { LucideIcon } from 'lucide-react'
export function MetricCard({ label, value, note, icon: Icon, tone = 'blue' }: { label: string; value: string; note?: string; icon: LucideIcon; tone?: 'blue' | 'green' | 'violet' | 'amber' }) {
  return <div className="metric-card"><div className={`metric-icon ${tone}`}><Icon size={18} /></div><div className="metric-label">{label}</div><div className="metric-value">{value}</div>{note && <div className="metric-note">{note}</div>}</div>
}
