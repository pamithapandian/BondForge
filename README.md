# BondForge

BondForge is a modular fixed-rate bond pricing and analytics application with a Python 3.13/FastAPI financial engine and a desktop-first React/TypeScript website. Financial calculations remain in the backend and use Decimal arithmetic.

## Problem and architecture overview

The official Yubi assignment's Problem 1 asks for a deterministic, high-throughput bond pricing engine handling market data, term-sheet conventions, day-count fractions, cash-flow schedules, and price elasticity of demand. BondForge implements fixed-rate bond pricing, yields, risk measures, supplied zero-curve valuation, and a separate scenario-based demand-response API. Demand scenarios are not real-market predictions.

The FastAPI layer (`src/bondforge/api` and `src/bondforge/schemas`) validates requests and calls domain modules. The domain does not depend on HTTP. The React/TypeScript/Vite frontend calls the backend through the Vite proxy; it does not reimplement financial calculations.

## One-command evaluation (Windows PowerShell)

From `D:\Yubi`, run:

```powershell
.\scripts\evaluate.ps1
```

The evaluator checks Python 3.13, Node.js/npm and dependencies; creates a Python environment only when `.venv` is absent; runs `npm ci` from the committed lockfile only when `frontend/node_modules` is absent; starts a temporary backend; checks `/health`; exercises pricing and both demand APIs with numerical assertions; runs the full backend suite and QuantLib comparisons; generates validation and benchmark reports; verifies frontend dependencies; typechecks and builds the frontend; cleans up its backend process; and reports elapsed time and test/reference counts. It will not install packages into an existing `.venv`.

Measured on Windows 11, Python 3.13.12 and Node 26.14.0 in the provisioned environment: 60.202 seconds with pricing and both demand API assertions, 209 tests, references, benchmarks and frontend checks. The current measurement is recorded in `reports/evaluation_latest.json`. A fresh backend environment installed pinned `requirements-validation.txt`; all 209 tests passed and QuantLib reported 100 passed/0 failed/6 skipped. A fresh frontend copy completed `npm ci` (82 packages, zero reported vulnerabilities), typecheck and build. This clean install was verified separately; its duration was not recorded as evaluator runtime. If an existing `.venv` lacks QuantLib, evaluation stops without modifying it; install `requirements-validation.txt` explicitly or use a new environment.

## Demand response API

- `POST /api/v1/demand/scenarios`: applies `Q(P) = Q0 * (P/P0)^epsilon` across one or more prices. `base_source` and `elasticity_source` are separately labeled `observed` or `synthetic`. These caller-declared labels are not independently verified. Responses identify modeled output, not observed demand at scenario prices.
- `POST /api/v1/demand/arc-elasticity`: calculates signed midpoint arc elasticity from two supplied price/quantity observations. Equal prices and two zero quantities are undefined and rejected.

Demand quantities are Decimal outputs without quantity rounding; display rounding is left to the caller. Demand endpoints are separate from `/api/v1/analytics/sensitivity`, duration and DV01, which measure bond-price response to yield changes.

## Frontend

The desktop-first Vite, React and TypeScript website uses Tailwind CSS, Recharts and Lucide React. Pages are Dashboard, Bond Pricing, Yield Calculator, Risk Analytics, Yield Curve, Validation & Reports, and Settings. A typed Fetch API client follows Pydantic contracts. Dashboard history is tab-local and clears on reload. Curve nodes are user-supplied; synthetic data is labeled when the backend marks it synthetic. The Validation & Reports page reads local generated artifacts through read-only FastAPI routes under /api/v1/reports; it never runs validation on page load. JSON and CSV downloads are restricted to an explicit report allowlist.

Install Node.js with npm and reopen VS Code to refresh PATH. From `D:\Yubi\frontend`:

```powershell
Copy-Item .env.example .env.local
npm ci
npm run dev
```

Vite defaults to `http://127.0.0.1:5173`. Start the backend with `scripts/run_backend.ps1` in another terminal. Vite proxies `/api` and `/health` to `VITE_BACKEND_ORIGIN` (default `http://127.0.0.1:8000`). Set `VITE_API_BASE_URL` in `frontend/.env.local` to change the API prefix. Frontend variables are build-time configuration and must not contain secrets.

Check the frontend with `npm run typecheck` and `npm run build`.

## Installation and configuration

From `D:\Yubi`:

```powershell
.\scripts\setup.ps1
.\scripts\run_backend.ps1
```

Setup creates `.venv` if needed, installs pinned Python dependencies, and creates `.env` from `.env.example` only when `.env` does not exist. The API is at `http://127.0.0.1:8000`, Swagger UI at `/docs`, and health at `/health`. Runtime settings are `APP_NAME`, `APP_ENV`, and `LOG_LEVEL`.

## Testing and independent validation

Run the full backend tests and regenerate validation artifacts with:

```powershell
.\scripts\validate.ps1
```

Or run Pytest directly:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m pytest -q
```

Production pins are in `requirements.txt`; optional QuantLib 1.44 validation pins are in `requirements-validation.txt`. QuantLib is used only as an independent reference, not as the core implementation. Reports count skipped reference cases separately from passes. Test markers include `unit`, `property`, `reference`, `edge`, and `integration`.

## Benchmarks

Run the expanded deterministic benchmark matrix with:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe scripts/benchmark_matrix.py --output reports/benchmark_matrix_latest.json
```

The matrix covers 2-30 year maturities, annual through monthly coupons, all seven day-count conventions, pricing, yield solving, risk, repeated/distinct portfolios, curve lookup, memory tracing and concurrent in-process API requests. TestClient latency excludes network/socket overhead. Historical single-fixture results in `reports/benchmark_before.json` and `reports/benchmark_after.json` are not a before/after baseline for the expanded matrix. No improvement is claimed without comparable measurements.

`scripts/benchmark.py` retains the original hot-path benchmark; `scripts/evaluate.ps1` runs both harnesses.

## Container

With Docker Engine running:

```powershell
docker build -t bondforge .
docker run --rm -p 8000:8000 bondforge
```

The image installs pinned production requirements. `.dockerignore` excludes local environments, tests, reports and secrets.

## Project layout

```text
src/bondforge/       API, core configuration, domain and schemas
tests/               Unit, property, edge, reference and API tests
scripts/             Setup, launch, evaluation, validation and benchmark tools
reports/             Validation and benchmark artifacts
frontend/            Desktop-first React/TypeScript website
Dockerfile           Backend production image
SUBMISSION.md        Challenge report (under 800 words)
```

## Financial conventions and limitations

Supported day counts: Actual/Actual ISDA, Actual/Actual ICMA, Actual/365 Fixed, Actual/360, 30/360 US, 30E/360, and 30E/360 ISDA. Actual/Actual ICMA requires coupon schedule context. Accrual intervals include the start and exclude the end. 30E/360 ISDA applies its February month-end adjustment except at bond maturity; US 30/360 follows NASD-style February/day-31 handling.

Schedules support annual, semiannual, quarterly and monthly frequencies, regular periods, short/long first and final stubs, and custom first/last coupon dates. Accrual dates remain unadjusted; payment dates use the configured business-day rule and supplied holiday calendar. Default weekends are Saturday/Sunday and default holidays are empty. Coupon/principal currency amounts use Decimal arithmetic and cents rounding with `ROUND_HALF_UP`.

Pricing routes are `POST /api/v1/pricing/price` and `/yield`. Rates are decimal fractions, prices are currency amounts, periodic discounting is `(1 + y/m)^(-m*t)`, and continuous discounting is `exp(-y*t)`. Clean price equals dirty price less accrued interest. Yield solving uses bracketed Brent-Dekker with Decimal calculations. Risk routes under `/api/v1/analytics` provide duration, convexity, DV01, sensitivity and risk summary. Curve routes accept supplied zero-rate nodes and support `linear_zero` and `linear_log_discount_factor`; bootstrapping, live data, persistence and extrapolation are not provided. Fixed-rate instruments are supported; floating-rate/inflation-linked instruments and ex-coupon periods are not. Demand response is API-only, scenario-based and not market-demand prediction. Docker verification requires Docker Engine.

## Validation report API

The existing FastAPI application exposes read-only report routes. Run .\scripts\validate.ps1 to generate the artifacts; opening the UI never triggers validation.

- GET /api/v1/reports reports availability, modification timestamps, stale status, and summary counts.
- GET /api/v1/reports/validation returns Pytest XML counts, reference cases, skipped cases and discrepancies.
- GET /api/v1/reports/comparisons returns comparison values and tolerances.
- GET /api/v1/reports/benchmarks returns the latest benchmark JSON, when present.
- GET /api/v1/reports/summary returns the generated Markdown summary.
- GET /api/v1/reports/download/validation-results, /download/quantlib-comparison, and /download/benchmark download allowlisted JSON/CSV artifacts.

A report is marked stale when its file modification time is more than seven days old. Missing or invalid files are reported as unavailable; no result values are inferred or substituted. QuantLib remains an optional validation dependency.
