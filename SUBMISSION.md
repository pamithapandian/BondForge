# Problem 1 - High-Precision Bond Pricing Engine

Candidate Name: Pamitha P
Institution & Roll Identifier: College of Engineering Guindy,2023103711
GitHub Repository URL: https://github.com/pamithapandian/BondForge
Target Commit Hash: [not available - this workspace has no Git metadata]

## 1. Problem Definition

The assignment asks for a deterministic, high-throughput engine handling market data, term-sheet conventions, day counts, cash-flow schedules and price elasticity of demand. BondForge supports fixed-rate bonds and explicitly separates demand response from bond-yield sensitivity.

## 2. Solution Approach with Use Case

The engine forms coupon/redemption cash flows and discounts them: `P_dirty = sum(CF_i * DF_i)`; `P_clean = P_dirty - accrued_interest`. Periodic discounting uses `(1+y/m)^(-m*t)` and continuous discounting uses `exp(-y*t)`. A bracketed Brent-Dekker solver inverts price to yield without changing the existing price formulas. An analyst can price a bond and inspect its schedule, cash flows, yield and risk under supplied conventions and curves. Separately, `Q(P)=Q0*(P/P0)^epsilon` projects demand from labeled inputs; midpoint arc elasticity is `((Q2-Q1)/((Q1+Q2)/2))/((P2-P1)/((P1+P2)/2))`. Synthetic assumptions are not presented as market observations. Rates are annual decimal fractions; prices are currency amounts, not per-100 quotes. Zero curves are supplied inputs, not live market data.

## 3. User Interface Design

The actual desktop-first React/TypeScript website uses Vite, Tailwind, Recharts and Lucide. Dashboard, Bond Pricing, Yield Calculator, Risk Analytics, Yield Curve, Validation & Reports and Settings call FastAPI through a typed Fetch client and Vite proxy. Financial calculations remain in Python. Demand response is API-only and is not a frontend page.

## 4. System Architecture & Technical Approach

Python 3.13, FastAPI and Pydantic implement API/contracts; modular `src/bondforge/domain/` contains conventions, schedules, cash flows, pricing, risk and curves, while `domain/demand/` isolates demand. Supported day counts are Actual/Actual ISDA/ICMA, Actual/365 Fixed, Actual/360, 30/360 US, 30E/360 and 30E/360 ISDA. Schedules support annual, semiannual, quarterly and monthly coupons with stubs and custom dates. Decimal supports calculations; currency amounts round to cents using `ROUND_HALF_UP`. Request-local `PreparedBond` context avoids shared valuation caches. QuantLib 1.44 is an optional independent reference. Python requirements and the frontend lockfile pin dependencies. Holiday calendars are caller-configured; weekends default to Saturday/Sunday with no holidays. Business-day rules adjust payments, not accrual boundaries.

## 5. Invariants, Concurrency & Edge Conditions

Accrual dates remain unadjusted while payment dates follow the configured business-day rule. Tests enforce clean = dirty - accrued, price/yield round trips, positive supported discount factors and decreasing conventional-bond prices as yield rises. Coverage includes stubs, leap/month ends, negative yields, settlement boundaries, invalid/extreme inputs, curve bounds, duration/DV01/convexity relationships, and demand elasticity/provenance edges. The final suite reports 209 passed, 0 failed and 0 skipped; 6 QuantLib comparison cases are separately skipped, not passed. Caller-configured calendars avoid a hardcoded national holiday set.

## 6. Empirical Benchmarks & Performance Metrics

Windows 11, Python 3.13.12; deterministic synthetic bonds, one warmup and three timed samples. A 30-year semiannual 30E/360 ISDA risk summary measured 16,004.6 microseconds median; a 100-distinct-bond portfolio 1,004,456.3 microseconds (1.01 portfolios/s); six-node curve lookup 90.35 microseconds median. Sixteen in-process API requests with four workers measured 57.86 requests/s and 81,465.2 microseconds p95. Tracemalloc measured 492,988 peak bytes for a 100-bond pricing pass. TestClient excludes network overhead. Each benchmark report records platform, Python version, workload inputs and sample count. The historical original-fixture comparison was schedule -21.26%, price -19.86%, yield solve -52.25%, risk -55.06%, curve lookup +19.59%; the curve regression merits profiling, not speculative caching. It is not comparable to the expanded matrix. QuantLib reported 100 passed, 0 failed and 6 skipped. The evaluator took 60.202 seconds; a clean temporary install also passed backend tests and frontend npm ci/typecheck/build.

## 7. Trade-Off Analysis & Scalability Limits

Explicit Decimal conventions favor auditability over peak throughput. Serial pricing of 100 distinct bonds measured about 1.00 second; 1,000 comparable bonds would extrapolate to about 10 seconds, not a measured result. Per-bond pricing, yield iterations and repeated risk repricing dominate. At 10x, profile first, then consider bounded parallel batches of independent bonds with deterministic result ordering and Decimal outputs. Current concurrency is in-process and omits sockets/workers. No measurements use production hardware, network transport or multiple server processes. Curve bootstrapping, live data, extrapolation, ex-coupon periods and floaters are unsupported.

## 8. AI Assistance Audit Log

Codex assisted with implementation and tests. A verifiable AI-authored test expected arc elasticity -1 for price 100 to 110 and quantity 1000 to 900. The midpoint result is `(-100/950)/(10/105) = -1.105263...`; the expectation was corrected. An initial custom Pydantic validator also caused Decimal-containing error details to fail JSON serialization. API tests exposed it; field constraints and FastAPI `jsonable_encoder` corrected validation responses without changing their envelope.
