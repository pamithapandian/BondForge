import type { BenchmarkReport, MarkdownReport, ReportIndex, ValidationReport, ApiError, AnalyticsRequest, CurvePriceResponse, CurveQueryResponse, CurveRequest, CurveResponse, ForwardRateResponse, PriceRequest, PriceResponse, RiskSummary, SensitivityRequest, YieldRequest, YieldResponse } from '../types/api'

const baseUrl = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/$/, '')

async function request<T>(path: string, body?: unknown): Promise<T> {
  let response: Response
  try {
    const target = path === '/health'
      ? baseUrl.startsWith('/') ? `${window.location.origin}/health` : `${baseUrl.replace(/\/api\/v1\/?$/, '')}/health`
      : `${baseUrl}${path}`
    response = await fetch(target, {
      method: body === undefined ? 'GET' : 'POST',
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new Error('Cannot reach BondForge API. Check that the backend is running and the API URL is correct.')
  }
  if (!response.ok) {
    const error = await response.json().catch(() => null) as ApiError | null
    const fields = error?.details?.map(item => `${item.loc?.slice(1).join('.') || 'Request'}: ${item.msg}`).join('; ')
    throw new Error([error?.message || `Request failed (${response.status})`, fields].filter(Boolean).join(' â€” '))
  }
  return response.json() as Promise<T>
}

export const api = {
  health: () => request<{ status: string; app_name: string }>('/health'),
  price: (body: PriceRequest) => request<PriceResponse>('/pricing/price', body),
  solveYield: (body: YieldRequest) => request<YieldResponse>('/pricing/yield', body),
  risk: (body: SensitivityRequest) => request<RiskSummary>('/analytics/risk-summary', body),
  curve: (body: CurveRequest) => request<CurveResponse>('/market-data/curves', body),
  queryCurve: (curve: CurveRequest, maturity_dates: string[]) => request<CurveQueryResponse>('/market-data/curves/query', { curve, maturity_dates }),
  forwardRate: (curve: CurveRequest, start_date: string, end_date: string, compounding: 'continuous' | 'simple') => request<ForwardRateResponse>('/market-data/forward-rates', { curve, start_date, end_date, compounding }),
  reportIndex: () => request<ReportIndex>("/reports"),
  validationReport: () => request<ValidationReport>("/reports/validation"),
  benchmarkReport: () => request<BenchmarkReport>("/reports/benchmarks"),
  markdownReport: () => request<MarkdownReport>("/reports/summary"),
  priceFromCurve: (body: { bond: AnalyticsRequest['bond']; currency: string; curve: CurveRequest; holiday_dates: string[]; weekend_days: number[] }) => request<CurvePriceResponse>('/pricing/curve-based', body),
}

export function apiOrigin(): string {
  if (baseUrl.startsWith('/')) return `${window.location.origin}${baseUrl}`
  return baseUrl
}


