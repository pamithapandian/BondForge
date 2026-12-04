import type { BondTerms, BusinessDay, CouponFrequency, DayCount, StubType } from '../types/api'
import { CalendarDays, ChevronDown } from 'lucide-react'

export const defaultBond: BondTerms = {
  issue_date: '', settlement_date: '', maturity_date: '', coupon_frequency: 2,
  coupon_rate: '', face_value: '', day_count: 'ACT/ACT ICMA', business_day_convention: 'modified_following',
  stub_type: 'short_first', end_of_month: true,
}
const dayCounts: DayCount[] = ['ACT/ACT ISDA', 'ACT/ACT ICMA', 'ACT/365 Fixed', 'ACT/360', '30/360 US', '30E/360', '30E/360 ISDA']
const conventions: { value: BusinessDay; label: string }[] = [
  { value: 'following', label: 'Following' }, { value: 'modified_following', label: 'Modified following' },
  { value: 'preceding', label: 'Preceding' }, { value: 'modified_preceding', label: 'Modified preceding' }, { value: 'unadjusted', label: 'Unadjusted' },
]
export function BondForm({ value, onChange, currency, onCurrency, holidays, onHolidays, weekends, onWeekends }: { value: BondTerms; onChange: (value: BondTerms) => void; currency: string; onCurrency: (value: string) => void; holidays: string[]; onHolidays: (value: string[]) => void; weekends: number[]; onWeekends: (value: number[]) => void }) {
  const field = (key: keyof BondTerms, next: string | number | boolean | null) => onChange({ ...value, [key]: next })
  return <section className="card form-card"><div className="card-heading"><div><div className="eyebrow">BOND DEFINITION</div><h2>Instrument details</h2><p>Terms passed directly to the pricing and analytics API.</p></div><CalendarDays size={19} className="muted-icon" /></div>
    <div className="form-grid">
      <label className="field"><span>Face value <i title="Currency amount of principal used by the engine">?</i></span><div className="input-affix"><span className="affix">$</span><input type="number" min="0.01" step="any" value={value.face_value} onChange={e => field('face_value', e.target.value)} required /></div></label>
      <label className="field"><span>Annual coupon rate <i title="Decimal rate: enter 0.05 for 5%">?</i></span><div className="input-affix"><input type="number" min="0" step="any" value={value.coupon_rate} onChange={e => field('coupon_rate', e.target.value)} required /><span className="affix">DECIMAL</span></div></label>
      <label className="field"><span>Issue date</span><input type="date" value={value.issue_date} onChange={e => field('issue_date', e.target.value)} required /></label>
      <label className="field"><span>Settlement date</span><input type="date" value={value.settlement_date} onChange={e => field('settlement_date', e.target.value)} required /></label>
      <label className="field"><span>Maturity date</span><input type="date" value={value.maturity_date} onChange={e => field('maturity_date', e.target.value)} required /></label>
      <label className="field"><span>Coupon frequency</span><div className="select-wrap"><select value={value.coupon_frequency} onChange={e => field('coupon_frequency', Number(e.target.value) as CouponFrequency)}><option value={1}>Annual</option><option value={2}>Semiannual</option><option value={4}>Quarterly</option><option value={12}>Monthly</option></select><ChevronDown size={15} /></div></label>
      <label className="field"><span>Day-count convention</span><div className="select-wrap"><select value={value.day_count} onChange={e => field('day_count', e.target.value as DayCount)}>{dayCounts.map(item => <option key={item}>{item}</option>)}</select><ChevronDown size={15} /></div></label>
      <label className="field"><span>Business-day convention</span><div className="select-wrap"><select value={value.business_day_convention} onChange={e => field('business_day_convention', e.target.value as BusinessDay)}>{conventions.map(item => <option key={item.value} value={item.value}>{item.label}</option>)}</select><ChevronDown size={15} /></div></label>
      <label className="field"><span>First coupon date <em>Optional</em></span><input type="date" value={value.first_coupon_date ?? ''} onChange={e => field('first_coupon_date', e.target.value || null)} /></label>
      <label className="field"><span>Last coupon date <em>Optional</em></span><input type="date" value={value.last_coupon_date ?? ''} onChange={e => field('last_coupon_date', e.target.value || null)} /></label>
      <label className="field"><span>Stub type</span><div className="select-wrap"><select value={value.stub_type} onChange={e => field('stub_type', e.target.value as StubType)}><option value="short_first">Short first</option><option value="long_first">Long first</option><option value="short_last">Short last</option><option value="long_last">Long last</option></select><ChevronDown size={15} /></div></label>
      <label className="field"><span>Currency code <i title="Three uppercase letters, for example USD">?</i></span><input value={currency} maxLength={3} pattern="[A-Z]{3}" onChange={e => onCurrency(e.target.value.toUpperCase())} required /></label>
    </div>
    <details className="advanced-calendar"><summary>Calendar & schedule settings</summary><div className="advanced-fields"><label className="field"><span>Market holidays</span><input placeholder="YYYY-MM-DD, comma separated" value={holidays.join(', ')} onChange={e => onHolidays(e.target.value.split(',').map(day => day.trim()).filter(Boolean))} /><small>Explicit holiday dates used by the API.</small></label><div className="field"><span>Weekend weekdays</span><div className="weekday-list">{['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((day, index) => <label key={day}><input type="checkbox" checked={weekends.includes(index)} onChange={e => onWeekends(e.target.checked ? [...weekends, index].sort() : weekends.filter(item => item !== index))} />{day}</label>)}</div></div><label className="check-field"><input type="checkbox" checked={value.end_of_month ?? false} onChange={e => field('end_of_month', e.target.checked)} /> Preserve month-end dates</label></div></details>
  </section>
}
