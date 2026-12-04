import { useState, type FormEvent } from 'react'
import { Activity, ArrowRight, Plus, Trash2 } from 'lucide-react'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../api/client'
import { BondForm } from '../components/BondForm'
import { Empty, ErrorBox, Loading } from '../components/RequestState'
import { formatMoney } from './shared'
import type { BondPageProps } from './shared'
import type { Compounding, CurveNodeInput, CurveRequest, CurveResponse, DayCount, CurveQueryResponse, ForwardRateResponse, CurvePriceResponse } from '../types/api'

const today = () => new Date().toISOString().slice(0, 10)
export function CurvePage(props: BondPageProps) {
  const { bond, setBond, currency, setCurrency, holidays, setHolidays, weekends, setWeekends, curve, setCurve, onCurvePrice } = props
  const [curveId, setCurveId] = useState('user-curve')
  const [valuationDate, setValuationDate] = useState(today())
  const [dayCount, setDayCount] = useState<DayCount>('ACT/365 Fixed')
  const [compounding, setCompounding] = useState<Compounding>('continuous')
  const [interpolation, setInterpolation] = useState<'linear_zero' | 'linear_log_discount_factor'>('linear_zero')
  const [nodes, setNodes] = useState<CurveNodeInput[]>([])
  const [validated, setValidated] = useState<CurveResponse | null>(null)
  const [queryDate, setQueryDate] = useState('')
  const [query, setQuery] = useState<CurveQueryResponse | null>(null)
  const [forwardStart, setForwardStart] = useState('')
  const [forwardEnd, setForwardEnd] = useState('')
  const [forwardCompounding, setForwardCompounding] = useState<'continuous' | 'simple'>('continuous')
  const [forward, setForward] = useState<ForwardRateResponse | null>(null)
  const [curvePrice, setCurvePrice] = useState<CurvePriceResponse | null>(null)
  const [pending, setPending] = useState('')
  const [error, setError] = useState('')
  const curveRequest: CurveRequest = { curve_id: curveId, currency, valuation_date: valuationDate, nodes, compounding, day_count: dayCount, interpolation, source_id: 'user_supplied' }
  const validate = async (event: FormEvent) => {
    event.preventDefault(); setPending('curve'); setError(''); setValidated(null); setQuery(null); setForward(null); setCurvePrice(null)
    try { const response = await api.curve(curveRequest); setValidated(response); setCurve(response) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Curve request failed') } finally { setPending('') }
  }
  const queryRates = async (event: FormEvent) => {
    event.preventDefault(); if (!validated) return
    setPending('query'); setError(''); setQuery(null)
    try { setQuery(await api.queryCurve(curveRequest, [queryDate])) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Curve query failed') } finally { setPending('') }
  }
  const getForward = async (event: FormEvent) => {
    event.preventDefault(); if (!validated) return
    setPending('forward'); setError('')
    try { setForward(await api.forwardRate(curveRequest, forwardStart, forwardEnd, forwardCompounding)) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Forward-rate request failed') } finally { setPending('') }
  }
  const priceOnCurve = async (event: FormEvent) => {
    event.preventDefault(); if (!validated) return
    setPending('price'); setError(''); setCurvePrice(null)
    try { const response = await api.priceFromCurve({ bond, currency, curve: curveRequest, holiday_dates: holidays, weekend_days: weekends }); setCurvePrice(response); onCurvePrice(response) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Curve valuation failed') } finally { setPending('') }
  }
  const curveChart = (validated?.nodes ?? []).filter(node => node.zero_rate !== null).map(node => ({ date: node.maturity_date, rate: Number(node.zero_rate) * 100 }))
  return <><div className="page-title-row"><div><div className="eyebrow">MARKET DATA WORKBENCH</div><h1>Yield curve</h1><p>Submit zero-rate nodes, query discount factors, calculate forwards and value a bond.</p></div><div className="api-chip"><Activity size={16} /> Inline curve API</div></div>
    <div className="curve-layout"><div className="curve-main"><form onSubmit={validate} className="card form-card"><div className="card-heading"><div><div className="eyebrow">USER-SUPPLIED MARKET DATA</div><h2>Curve definition</h2><p>Rates are annual decimal fractions. This API does not persist curves.</p></div><Activity size={19} className="muted-icon" /></div><div className="form-grid curve-settings"><label className="field"><span>Curve ID</span><input value={curveId} onChange={e => setCurveId(e.target.value)} required minLength={1} /></label><label className="field"><span>Valuation date</span><input type="date" value={valuationDate} onChange={e => setValuationDate(e.target.value)} required /></label><label className="field"><span>Day-count</span><select value={dayCount} onChange={e => setDayCount(e.target.value as DayCount)}><option>ACT/365 Fixed</option><option>ACT/360</option><option>ACT/ACT ISDA</option><option>30E/360</option><option>30/360 US</option><option>30E/360 ISDA</option><option>ACT/ACT ICMA</option></select></label><label className="field"><span>Compounding</span><select value={compounding} onChange={e => setCompounding(e.target.value as Compounding)}><option value="continuous">Continuous</option><option value="annual">Annual</option><option value="semiannual">Semiannual</option><option value="quarterly">Quarterly</option><option value="monthly">Monthly</option></select></label><label className="field"><span>Interpolation</span><select value={interpolation} onChange={e => setInterpolation(e.target.value as typeof interpolation)}><option value="linear_zero">Linear zero</option><option value="linear_log_discount_factor">Linear log discount factor</option></select></label></div>
      <div className="node-editor-head"><div><strong>Zero-rate nodes</strong><small>Supply at least one node; maturity dates must increase.</small></div><button className="secondary-button compact" type="button" onClick={() => setNodes(current => [...current, { maturity_date: '', zero_rate: '' }])}><Plus size={15} /> Add node</button></div>
      {nodes.length ? <div className="node-list">{nodes.map((node, index) => <div className="node-row" key={index}><label className="field"><span>Maturity date</span><input type="date" value={node.maturity_date} onChange={e => setNodes(current => current.map((item, i) => i === index ? { ...item, maturity_date: e.target.value } : item))} required /></label><label className="field"><span>Zero rate <small>(decimal)</small></span><input type="number" step="any" value={node.zero_rate} placeholder="0.035" onChange={e => setNodes(current => current.map((item, i) => i === index ? { ...item, zero_rate: e.target.value } : item))} required /></label><button className="icon-button danger" type="button" onClick={() => setNodes(current => current.filter((_, i) => i !== index))} aria-label={`Remove node ${index + 1}`}><Trash2 size={16} /></button></div>)}</div> : <Empty title="No curve nodes entered" detail="Add user-supplied maturities and zero rates. Nothing synthetic is preloaded." />}
      <div className="form-actions"><button className="primary-button" type="submit" disabled={pending !== '' || nodes.length === 0}>{pending === 'curve' ? 'Validating…' : 'Validate curve'} <ArrowRight size={16} /></button>{pending === 'curve' && <Loading label="Validating curve nodes…" />}</div>
    </form>
    {error && <ErrorBox message={error} />}
    {validated && <section className="card chart-card"><div className="card-heading"><div><div className="eyebrow">VALIDATED CURVE</div><h2>{validated.curve_id}</h2><p>{validated.currency} · valuation {validated.valuation_date} · {validated.interpolation.replaceAll('_', ' ')}</p></div>{validated.synthetic && <span className="synthetic-badge">Synthetic data</span>}</div><div className="chart-shell large"><ResponsiveContainer width="100%" height="100%"><LineChart data={curveChart} margin={{ top: 15, right: 15, bottom: 5, left: 8 }}><CartesianGrid stroke="#e8edf4" strokeDasharray="3 3" vertical={false} /><XAxis dataKey="date" tickLine={false} axisLine={false} minTickGap={25} /><YAxis tickLine={false} axisLine={false} tickFormatter={v => `${v}%`} /><Tooltip formatter={value => [`${Number(value).toFixed(5)}%`, 'Zero rate']} /><Line dataKey="rate" type="monotone" stroke="#3268dc" strokeWidth={2.8} dot={{ r: 4, fill: '#3268dc' }} /></LineChart></ResponsiveContainer></div><div className="table-scroll"><table><thead><tr><th>Maturity</th><th>Time (years)</th><th>Zero rate</th><th>Discount factor</th></tr></thead><tbody>{validated.nodes.map(row => <tr key={row.maturity_date}><td>{row.maturity_date}</td><td>{Number(row.time_to_maturity).toFixed(6)}</td><td>{row.zero_rate === null ? '—' : `${(Number(row.zero_rate) * 100).toFixed(4)}%`}</td><td>{Number(row.discount_factor).toFixed(10)}</td></tr>)}</tbody></table></div></section>}
    </div><aside className="curve-side">
      <form className="card form-card" onSubmit={queryRates}><div className="eyebrow">CURVE QUERY</div><h2>Discount factors</h2><p>Query dates within the curve's supplied node range.</p><label className="field"><span>Maturity date</span><input type="date" value={queryDate} onChange={e => setQueryDate(e.target.value)} required /></label><button className="secondary-button full-button" disabled={!validated || pending !== ''}>Query curve</button>{pending === 'query' && <Loading label="Querying curve…" />}{query && <div className="mini-result"><strong>{query.points[0]?.zero_rate === null ? '—' : `${(Number(query.points[0]?.zero_rate) * 100).toFixed(5)}%`}</strong><span>Zero rate</span><strong>{Number(query.points[0]?.discount_factor).toFixed(10)}</strong><span>Discount factor</span></div>}</form>
      <form className="card form-card" onSubmit={getForward}><div className="eyebrow">FORWARD RATE</div><h2>Forward interval</h2><div className="two-fields"><label className="field"><span>Start date</span><input type="date" value={forwardStart} onChange={e => setForwardStart(e.target.value)} required /></label><label className="field"><span>End date</span><input type="date" value={forwardEnd} onChange={e => setForwardEnd(e.target.value)} required /></label></div><label className="field mt-16"><span>Rate convention</span><select value={forwardCompounding} onChange={e => setForwardCompounding(e.target.value as 'continuous' | 'simple')}><option value="continuous">Continuous</option><option value="simple">Simple</option></select></label><button className="secondary-button full-button" disabled={!validated || pending !== ''}>Calculate forward</button>{pending === 'forward' && <Loading label="Calculating forward rate…" />}{forward && <div className="mini-result"><strong>{(Number(forward.forward_rate) * 100).toFixed(6)}%</strong><span>Annual forward rate · {forward.rate_unit}</span><span>Accrual fraction: {Number(forward.accrual_fraction).toFixed(8)}</span></div>}</form>
      <form className="card form-card" onSubmit={priceOnCurve}><div className="eyebrow">CURVE VALUATION</div><h2>Bond on curve</h2><p>Uses the shared bond terms and configured holiday calendar.</p><details className="bond-terms-toggle"><summary>Review bond terms</summary><BondForm value={bond} onChange={setBond} currency={currency} onCurrency={setCurrency} holidays={holidays} onHolidays={setHolidays} weekends={weekends} onWeekends={setWeekends} /></details><button className="primary-button full-button" disabled={!validated || pending !== ''}>{pending === 'price' ? 'Valuing…' : 'Price from curve'} <ArrowRight size={16} /></button>{pending === 'price' && <Loading label="Valuing bond against curve…" />}{curvePrice && <div className="mini-result"><strong>{formatMoney(curvePrice.dirty_price, currency)}</strong><span>Dirty price</span><strong>{formatMoney(curvePrice.clean_price, currency)}</strong><span>Clean price</span></div>}</form>
      {curve && curve.curve_id !== validated?.curve_id && <div className="info-note">Dashboard currently shows the last validated curve.</div>}
    </aside></div></>
}
