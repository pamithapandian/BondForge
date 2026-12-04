import { useState, type FormEvent } from 'react'
import { ArrowRight, Gauge, Info } from 'lucide-react'
import { api } from '../api/client'
import { BondForm } from '../components/BondForm'
import { ErrorBox, Loading } from '../components/RequestState'
import { PriceResult } from '../components/ResultCards'
import type { Compounding, YieldResponse } from '../types/api'
import type { BondPageProps } from './shared'

export function YieldPage({ bond, setBond, currency, setCurrency, holidays, setHolidays, weekends, setWeekends, onYield }: BondPageProps) {
  const [marketPrice, setMarketPrice] = useState('')
  const [compounding, setCompounding] = useState<Compounding>('semiannual')
  const [result, setResult] = useState<YieldResponse | null>(null)
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const submit = async (event: FormEvent) => {
    event.preventDefault(); setPending(true); setError(''); setResult(null)
    try { const response = await api.solveYield({ bond, currency, holiday_dates: holidays, weekend_days: weekends, compounding, market_dirty_price: marketPrice }); setResult(response); onYield(response) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Unexpected API error') } finally { setPending(false) }
  }
  return <><div className="page-title-row"><div><div className="eyebrow">SOLVER WORKBENCH</div><h1>Yield calculator</h1><p>Solve yield to maturity from an observed dirty price.</p></div><div className="api-chip"><Gauge size={16} /> Brent-Dekker solver</div></div>
    <form onSubmit={submit} className="workbench-grid"><div><BondForm value={bond} onChange={setBond} currency={currency} onCurrency={setCurrency} holidays={holidays} onHolidays={setHolidays} weekends={weekends} onWeekends={setWeekends} /></div><div className="right-column"><section className="card form-card"><div className="card-heading"><div><div className="eyebrow">MARKET INPUT</div><h2>Observed price</h2><p>Supply the market dirty price in currency units.</p></div><Info size={19} className="muted-icon" /></div><label className="field"><span>Market dirty price</span><div className="input-affix"><span className="affix">{currency}</span><input type="number" min="0.01" step="any" value={marketPrice} onChange={e => setMarketPrice(e.target.value)} required /></div></label><label className="field mt-16"><span>Compounding method</span><select value={compounding} onChange={e => setCompounding(e.target.value as Compounding)}><option value="annual">Annual</option><option value="semiannual">Semiannual</option><option value="quarterly">Quarterly</option><option value="monthly">Monthly</option><option value="continuous">Continuous</option></select></label><div className="info-note"><Info size={16} /><span>Yield response is returned as a decimal fraction (for example, 0.05 represents 5%). Convergence details and repricing difference come from the API.</span></div><button className="primary-button full-button" type="submit" disabled={pending}>{pending ? 'Solving…' : 'Solve yield to maturity'} {!pending && <ArrowRight size={17} />}</button>{pending && <Loading label="Solving yield with BondForge…" />}{error && <ErrorBox message={error} />}</section>
      {result && <section className="card result-card"><PriceResult result={result} /></section>}</div></form></>
}
