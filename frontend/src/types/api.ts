export type CouponFrequency = 1 | 2 | 4 | 12
export type DayCount = 'ACT/ACT ISDA' | 'ACT/ACT ICMA' | 'ACT/365 Fixed' | 'ACT/360' | '30/360 US' | '30E/360' | '30E/360 ISDA'
export type BusinessDay = 'following' | 'modified_following' | 'preceding' | 'modified_preceding' | 'unadjusted'
export type Compounding = 'annual' | 'semiannual' | 'quarterly' | 'monthly' | 'continuous'
export type StubType = 'short_first' | 'long_first' | 'short_last' | 'long_last'

export interface BondTerms {
  issue_date: string; settlement_date: string; maturity_date: string; coupon_frequency: CouponFrequency
  coupon_rate: string; face_value: string; day_count: DayCount; business_day_convention: BusinessDay
  first_coupon_date?: string | null; last_coupon_date?: string | null; stub_type: StubType; end_of_month?: boolean | null
}
export interface PricingBase { bond: BondTerms; currency: string; holiday_dates: string[]; weekend_days: number[]; compounding: Compounding }
export interface PriceRequest extends PricingBase { yield_rate: string }
export interface YieldRequest extends PricingBase {
  market_dirty_price: string; solver_tolerance?: string; max_iterations?: number
  lower_yield_bound?: string | null; upper_yield_bound?: string
}
export interface AnalyticsRequest extends PricingBase { yield_rate: string; bump_size_bps?: string }
export interface SensitivityRequest extends AnalyticsRequest { yield_shocks_bps?: string[] | null }
export interface CashFlowPV { payment_date: string; cash_flow_amount: string; time_years: string; discount_factor: string; present_value: string }
export interface PriceResponse {
  currency: string; price_unit: 'currency_amount'; dirty_price: string; clean_price: string
  accrued_interest: string; present_value_breakdown: CashFlowPV[]
}
export interface YieldResponse extends PriceResponse {
  yield_rate: string; convergence_status: 'converged'; iteration_count: number
  repriced_dirty_price: string; pricing_difference: string
}
export interface Scenario {
  yield_shock_bps: string; new_yield: string; status: 'valid' | 'invalid_yield'; dirty_price: string | null
  clean_price: string | null; accrued_interest: string | null; price_change: string | null
  absolute_price_change: string | null; percentage_price_change: string | null; error?: string | null
}
export interface RiskSummary {
  currency: string; dirty_price: string; clean_price: string; accrued_interest: string; yield_rate: string
  compounding: Compounding; macaulay_duration: string; modified_duration: string; convexity: string
  dv01: string; signed_pv01: string; bump_size_bps: string; duration_approximation: string
  signed_duration_approximation: string; scenarios: Scenario[]
}
export interface CurveNodeInput { maturity_date: string; zero_rate: string }
export interface CurveRequest {
  curve_id: string; currency: string; valuation_date: string; nodes: CurveNodeInput[]; compounding: Compounding
  day_count: DayCount; interpolation: 'linear_zero' | 'linear_log_discount_factor'; source_id: string
}
export interface CurvePoint { maturity_date: string; time_to_maturity: string; zero_rate: string | null; discount_factor: string; slope_from_previous?: string | null; continuous_forward_from_previous?: string | null }
export interface CurveResponse {
  curve_id: string; currency: string; valuation_date: string; compounding: Compounding; day_count: DayCount
  interpolation: string; source_id: string; synthetic: boolean; nodes: CurvePoint[]
}
export interface CurveQueryResponse { curve_id: string; currency: string; points: CurvePoint[] }
export interface ForwardRateResponse {
  currency: string; start_date: string; end_date: string; accrual_fraction: string
  start_discount_factor: string; end_discount_factor: string; compounding: 'continuous' | 'simple'
  forward_rate: string; rate_unit: 'decimal_annual'
}
export interface CurvePriceResponse {
  currency: string; valuation_date: string; settlement_date: string; dirty_price: string; clean_price: string
  accrued_interest: string; present_value_breakdown: { payment_date: string; cash_flow_amount: string; curve_discount_factor: string; settlement_relative_discount_factor: string; present_value: string }[]
}
export interface ApiError { error: string; message: string; details?: { msg?: string; loc?: (string | number)[] }[] | null }
export interface ReportFileStatus {
  status: 'available' | 'missing' | 'invalid'
  last_modified: string | null
  stale: boolean
}
export interface ReportIndex {
  status: 'available' | 'partial' | 'empty' | 'invalid'
  generated_at: string | null
  reports: Record<string, ReportFileStatus>
  pytest_results: { total: number; passed: number; failed: number; skipped: number } | null
  reference_comparisons: { total: number; passed: number; failed: number; skipped: number } | null
  discrepancy_count: number
  benchmark_count: number
  stale_after_days: number
}
export interface ValidationReport {
  status: 'available' | 'partial' | 'empty' | 'invalid'
  generated_at: string | null
  pytest_results: ReportIndex['pytest_results']
  reference_summary: ReportIndex['reference_comparisons']
  reference_comparisons: ComparisonRow[]
  skipped_cases: ComparisonRow[]
  discrepancies: { case_id: string; classification: string; explanation: string }[]
  files: Record<string, ReportFileStatus>
}
export interface ComparisonRow {
  case_id: string
  convention?: string
  bondforge_result?: string
  reference_result?: string
  absolute_difference?: string
  absolute_tolerance?: string
  relative_difference?: string
  relative_tolerance?: string
  status: string
  explanation?: string
}
export interface BenchmarkReport {
  status: 'available' | 'missing' | 'invalid'
  generated_at: string | null
  metadata: Record<string, unknown>
  benchmarks: Record<string, Record<string, number | number[]>>
  file: ReportFileStatus
}

export interface MarkdownReport {
  status: 'available' | 'missing' | 'invalid'
  generated_at: string | null
  markdown: string | null
  file: ReportFileStatus
}
