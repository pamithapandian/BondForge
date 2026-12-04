import { useState, type FormEvent } from 'react'
import { ArrowRight, CircleDollarSign, Info } from 'lucide-react'
import { api } from '../api/client'
import { BondForm } from '../components/BondForm'
import { ErrorBox, Loading } from '../components/RequestState'
import { PriceResult } from '../components/ResultCards'
import type { Compounding, PriceResponse } from '../types/api'
import type { BondPageProps } from './shared'

export function PricingPage({ bond, setBond, currency, setCurrency, holidays, setHolidays, weekends, setWeekends, onPrice }: BondPageProps) {
  const [yieldRate, setYieldRate] = useState('')
  const [compounding, setCompounding] = useState<Compounding>('semiannual')
  const [result, setResult] = useState<PriceResponse | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const submit = async (event: FormEvent) => {
    event.preventDefault(); setPending(true); setError(''); setResult(null)
    try { const response = await api.price({ bond, currency, holiday_dates: holidays, weekend_days: weekends, compounding, yield_rate: yieldRate }); setResult(response); onPrice(response) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Unexpected API error') } finally { setPending(false) }
  }
  return <><div className="page-title-row"><div><div className="eyebrow">VALUATION WORKBENCH</div><h1>Bond pricing</h1><p>Calculate a fixed-rate bond valuation from its yield and conventions.</p></div><div className="api-chip"><CircleDollarSign size={16} /> Python pricing engine</div></div>
    <form onSubmit={submit} className="workbench-grid"><div><BondForm value={bond} onChange={setBond} currency={currency} onCurrency={setCurrency} holidays={holidays} onHolidays={setHolidays} weekends={weekends} onWeekends={setWeekends} /></div><div className="right-column"><section className="card form-card"><div className="card-heading"><div><div className="eyebrow">VALUATION INPUT</div><h2>Yield assumptions</h2><p>Yield is a decimal annual rate.</p></div><Info size={19} className="muted-icon" /></div><label className="field"><span>Yield to maturity <i title="Decimal annual rate: 0.05 means 5%">?</i></span><div className="input-affix"><input type="number" step="any" value={yieldRate} onChange={e => setYieldRate(e.target.value)} required /><span className="affix">{(Number(yieldRate || 0) * 100).toFixed(2)}%</span></div><small>Enter 0.05 to represent a 5% yield.</small></label><label className="field mt-16"><span>Compounding method</span><select value={compounding} onChange={e => setCompounding(e.target.value as Compounding)}><option value="annual">Annual</option><option value="semiannual">Semiannual</option><option value="quarterly">Quarterly</option><option value="monthly">Monthly</option><option value="continuous">Continuous</option></select></label><div className="info-note"><Info size={16} /><span>Price output is a currency amount, not a per-100 quote. Accrual uses unadjusted dates; payment dates follow the selected calendar.</span></div><button className="primary-button full-button" type="submit" disabled={pending}>{pending ? 'Calculating…' : 'Calculate bond price'} {!pending && <ArrowRight size={17} />}</button>{pending && <Loading />}{error && <ErrorBox message={error} />}</section>
      {result && <section className="card result-card"><PriceResult result={result} /></section>}</div></form></>
}
