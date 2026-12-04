import type { BondTerms, CurveResponse, PriceResponse, RiskSummary, YieldResponse } from '../types/api'
export interface BondPageProps {
  bond: BondTerms; setBond: (bond: BondTerms) => void; currency: string; setCurrency: (value: string) => void
  holidays: string[]; setHolidays: (value: string[]) => void; weekends: number[]; setWeekends: (value: number[]) => void
  onPrice: (value: PriceResponse) => void; onYield: (value: YieldResponse) => void; onRisk: (value: RiskSummary) => void
  onCurvePrice: (value: { currency: string; dirty_price: string }) => void
  curve: CurveResponse | null; setCurve: (value: CurveResponse) => void
}
export const frequencyLabel = (value: number) => ({ 1: 'Annual', 2: 'Semiannual', 4: 'Quarterly', 12: 'Monthly' }[value] ?? `${value}x per year`)
export const formatMoney = (value: string | number, currency: string) => `${currency} ${Number(value).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
export const formatPercent = (value: string | number, digits = 3) => `${(Number(value) * 100).toFixed(digits)}%`
