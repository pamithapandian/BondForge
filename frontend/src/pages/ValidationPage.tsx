import { useEffect, useState } from 'react'
import { AlertTriangle, Download, ExternalLink, RefreshCw, ShieldCheck } from 'lucide-react'
import { api, apiOrigin } from '../api/client'
import { Empty } from '../components/RequestState'
import type { BenchmarkReport, MarkdownReport, ReportIndex, ValidationReport } from '../types/api'

function timestamp(value: string | null | undefined): string {
  if (!value) return 'Unavailable'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString()
}

function downloadUrl(report: string): string {
  return `${apiOrigin()}/reports/download/${report}`
}

export function ValidationPage() {
  const [index, setIndex] = useState<ReportIndex | null>(null)
  const [validation, setValidation] = useState<ValidationReport | null>(null)
  const [benchmark, setBenchmark] = useState<BenchmarkReport | null>(null)
  const [markdown, setMarkdown] = useState<MarkdownReport | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  async function loadReports() {
    setLoading(true)
    setError(null)
    try {
      const [summary, checks, metrics, markdownReport] = await Promise.all([
        api.reportIndex(), api.validationReport(), api.benchmarkReport(), api.markdownReport(),
      ])
      setIndex(summary)
      setValidation(checks)
      setBenchmark(metrics)
      setMarkdown(markdownReport)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not load validation reports.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void loadReports() }, [])

  const isEmpty = !loading && !error && index?.status === 'empty'
  const reportLinks = [
    { name: 'Validation JSON', id: 'validation-results', file: 'validation_results.json' },
    { name: 'QuantLib comparison CSV', id: 'quantlib-comparison', file: 'quantlib_comparison.csv' },
    { name: 'Benchmark JSON', id: 'benchmark', file: 'benchmark_latest.json' },
  ]

  return <>
    <div className="page-title-row">
      <div><div className="eyebrow">QUALITY & REFERENCE CHECKS</div><h1>Validation & reports</h1><p>Generated test, independent reference and benchmark artifacts.</p></div>
      <div className="validation-actions">
        <div className="api-chip muted-chip"><ShieldCheck size={16} />{loading ? 'Loading reports' : error ? 'API unavailable' : index?.status === 'empty' ? 'No reports generated' : 'Report API connected'}</div>
        <button className="secondary-button" onClick={() => void loadReports()} disabled={loading}><RefreshCw size={14} />Refresh</button>
      </div>
    </div>

    {loading && <section className="card report-state" role="status">Loading generated report data…</section>}
    {error && <section className="notice-card report-error" role="alert"><div className="notice-icon"><AlertTriangle size={20} /></div><div><strong>Could not load validation data</strong><p>{error}</p><button className="secondary-button" onClick={() => void loadReports()}>Try again</button></div></section>}
    {isEmpty && <section className="card report-state"><Empty title="No validation reports found" detail="Run .\scripts\validate.ps1 from D:\Yubi to generate local test, reference and benchmark reports. This page does not run validation automatically." /></section>}

    {!loading && !error && index && index.status !== 'empty' && <>
      <section className="card report-overview">
        <div className="card-heading"><div><div className="eyebrow">LOCAL REPORT STATUS</div><h2>Latest generated artifacts</h2><p>Report timestamp: {timestamp(index.generated_at)} · Files older than {index.stale_after_days} days are marked stale.</p></div>
          <div className="report-downloads">{reportLinks.map(report => index.reports[report.file]?.status === 'available' ? <a className="secondary-button" href={downloadUrl(report.id)} key={report.id}><Download size={14} />{report.name}</a> : <span className="secondary-button" aria-disabled="true" key={report.id}>{report.name} unavailable</span>)}</div>
        </div>
        {(index.status === 'partial' || index.status === 'invalid') && <p className="report-warning">Some report files are missing or invalid. Only available artifacts are shown.</p>}
        <div className="report-file-grid">{Object.entries(index.reports).map(([filename, file]) => <div className="report-file" key={filename}><strong>{filename}</strong><span className={file.status === 'available' ? 'file-available' : 'file-missing'}>{file.status}{file.stale ? ' · stale' : ''}</span><small>{timestamp(file.last_modified)}</small></div>)}</div>
      </section>

      <div className="validation-grid">
        <section className="card validation-card">
          <div className="card-heading"><div><div className="eyebrow">AUTOMATED TESTS</div><h2>Pytest results</h2><p>Counts are read from pytest_results.xml.</p></div><ShieldCheck size={18} className="muted-icon" /></div>
          {validation?.pytest_results ? <div className="report-counts">{Object.entries(validation.pytest_results).map(([label, value]) => <div className="report-count" key={label}><small>{label}</small><strong>{value}</strong></div>)}</div> : <Empty title="Pytest report unavailable" detail="The JUnit XML file is missing or invalid." />}
        </section>
        <section className="card validation-card">
          <div className="card-heading"><div><div className="eyebrow">INDEPENDENT REFERENCE</div><h2>QuantLib comparisons</h2><p>QuantLib is optional and remains outside core pricing.</p></div><ExternalLink size={18} className="muted-icon" /></div>
          {validation?.reference_summary ? <div className="report-counts">{Object.entries(validation.reference_summary).map(([label, value]) => <div className="report-count" key={label}><small>{label}</small><strong>{value}</strong></div>)}</div> : <Empty title="Reference report unavailable" detail="No comparison summary is present in the generated JSON report." />}
          {validation && validation.skipped_cases.length > 0 && <details className="report-detail"><summary>Skipped reference cases ({validation.skipped_cases.length})</summary><ul>{validation.skipped_cases.map(row => <li key={row.case_id}><strong>{row.case_id}</strong>{row.explanation && <span>{row.explanation}</span>}</li>)}</ul></details>}
          {validation && validation.discrepancies.length > 0 && <details className="report-detail" open><summary>Discrepancies ({validation.discrepancies.length})</summary><ul>{validation.discrepancies.map((row, i) => <li key={`${row.case_id}-${i}`}><strong>{row.case_id} · {row.classification}</strong><span>{row.explanation}</span></li>)}</ul></details>}
        </section>
      </div>

      {validation && validation.reference_comparisons.length > 0 && <section className="card report-table-card"><div className="card-heading"><div><div className="eyebrow">NUMERICAL VALIDATION</div><h2>Comparison results</h2><p>Differences and tolerances are taken directly from the generated artifacts.</p></div></div>
        <div className="table-scroll"><table className="report-table"><thead><tr><th>Case</th><th>Convention</th><th>BondForge</th><th>Reference</th><th>Absolute difference</th><th>Absolute tolerance</th><th>Status</th></tr></thead>
          <tbody>{validation.reference_comparisons.map((row, i) => <tr key={`${row.case_id}-${i}`}><td>{row.case_id}</td><td>{row.convention || '—'}</td><td>{row.bondforge_result || '—'}</td><td>{row.reference_result || '—'}</td><td>{row.absolute_difference || '—'}</td><td>{row.absolute_tolerance || '—'}</td><td><span className={`comparison-status ${row.status}`}>{row.status}</span></td></tr>)}</tbody>
        </table></div>
      </section>}

      {markdown?.status === 'available' && markdown.markdown && <section className="card report-table-card"><details className="report-detail"><summary>Generated validation summary · {timestamp(markdown.generated_at)}</summary><pre className="report-markdown">{markdown.markdown}</pre></details></section>}
      <section className="card report-table-card"><div className="card-heading"><div><div className="eyebrow">PERFORMANCE</div><h2>Latest benchmark metrics</h2><p>{timestamp(benchmark?.generated_at)} · Figures reflect the recorded local benchmark environment.</p></div></div>
        {benchmark?.status === 'available' && Object.keys(benchmark.benchmarks).length > 0 ? <div className="table-scroll"><table className="report-table"><thead><tr><th>Workload</th><th>Median μs / call</th><th>Calls / second</th><th>Iterations / batch</th></tr></thead><tbody>{Object.entries(benchmark.benchmarks).map(([name, values]) => <tr key={name}><td>{name}</td><td>{values.median_microseconds_per_call ?? '—'}</td><td>{values.median_calls_per_second ?? '—'}</td><td>{values.iterations_per_batch ?? '—'}</td></tr>)}</tbody></table></div> : <Empty title="No benchmark report available" detail="Run the validation command to generate benchmark_latest.json." />}
        {benchmark?.file.stale && <p className="report-warning">This benchmark report is older than seven days.</p>}
      </section>
    </>}
  </>
}


