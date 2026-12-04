"""Reproducible workload matrix for BondForge; no optimization is performed here."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from math import ceil
from decimal import Decimal
import json
import platform
from pathlib import Path
import statistics
import sys
from time import perf_counter_ns
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient
from bondforge.domain.analytics.risk_summary import calculate_risk_summary
from bondforge.domain.market_data.discount_factors import curve_discount_factor
from bondforge.domain.market_data.models import CurveNode, ZeroCurve
from bondforge.domain.models import BondTerms, BusinessDayConvention, CouponFrequency, DayCountConvention
from bondforge.domain.pricing.bond_pricing import price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention as CC
from bondforge.domain.pricing.yield_solver import solve_yield
from bondforge.domain.schedule import generate_coupon_schedule
from bondforge.main import create_app


def _terms(years: int, frequency: CouponFrequency, day_count: DayCountConvention) -> BondTerms:
    return BondTerms(date(2024, 1, 31), date(2024, 1, 31), date(2024 + years, 1, 31),
        frequency, Decimal("0.0525"), Decimal("1000000"), day_count,
        BusinessDayConvention.UNADJUSTED, end_of_month=True)


def _fixtures() -> list[tuple[str, BondTerms, CC]]:
    cases = [
        (2, CouponFrequency.ANNUAL, DayCountConvention.ACT_ACT_ISDA),
        (5, CouponFrequency.SEMI_ANNUAL, DayCountConvention.ACT_ACT_ICMA),
        (10, CouponFrequency.QUARTERLY, DayCountConvention.ACT_365_FIXED),
        (30, CouponFrequency.MONTHLY, DayCountConvention.ACT_360),
        (2, CouponFrequency.SEMI_ANNUAL, DayCountConvention.THIRTY_360_US),
        (10, CouponFrequency.QUARTERLY, DayCountConvention.THIRTY_E_360),
        (30, CouponFrequency.SEMI_ANNUAL, DayCountConvention.THIRTY_E_360_ISDA),
    ]
    return [(f"{years}y_{frequency.name.lower()}_{dc.name.lower()}", _terms(years, frequency, dc),
             getattr(CC, frequency.name)) for years, frequency, dc in cases]


def _measure(operation, samples: int) -> dict[str, float | int]:
    operation()  # one deterministic warm-up
    elapsed_us = []
    outputs = []
    for _ in range(samples):
        started = perf_counter_ns()
        result = operation()
        elapsed_us.append((perf_counter_ns() - started) / 1000)
        outputs.append(str(result))
    total_s = sum(elapsed_us) / 1_000_000
    ordered = sorted(elapsed_us)
    percentile = lambda p: ordered[min(len(ordered) - 1, max(0, ceil(len(ordered) * p) - 1))]
    return {"samples": samples, "median_us": round(statistics.median(elapsed_us), 3),
        "p95_us": round(percentile(.95), 3), "p99_us": round(percentile(.99), 3),
        "throughput_calls_per_second": round(samples / total_s, 2) if total_s else 0.0,
        "first_result": outputs[0]}


def run_matrix(samples: int = 3, concurrent_requests: int = 16, workers: int = 4) -> dict[str, object]:
    if samples < 1 or concurrent_requests < 1 or workers < 1:
        raise ValueError("samples, concurrent_requests, and workers must be positive")
    fixtures = _fixtures()
    results: dict[str, object] = {}
    curves: dict[int, ZeroCurve] = {}
    for name, terms, compounding in fixtures:
        op_price = lambda t=terms, c=compounding: price_bond(t, Decimal("0.0525"), c).dirty_price
        price = op_price()
        results[name] = {
            "maturity_years": (terms.maturity_date.year - terms.issue_date.year),
            "coupon_frequency": terms.coupon_frequency.name,
            "day_count": terms.day_count.value,
            "schedule": _measure(lambda t=terms: len(generate_coupon_schedule(t)), samples),
            "price": _measure(op_price, samples),
            "yield_solver": _measure(lambda t=terms, c=compounding, p=price:
                solve_yield(t, p, c, tolerance=Decimal("1e-10"), max_iterations=100).yield_rate, samples),
            "risk_summary": _measure(lambda t=terms, c=compounding:
                calculate_risk_summary(t, Decimal("0.0525"), c).dv01.dv01, samples),
        }
        nodes = tuple(CurveNode(date(2024 + y, 1, 31), Decimal("0.04") + Decimal(y) / Decimal(10000))
                      for y in (1, 2, 5, 10, 20, 30))
        curves.setdefault(len(nodes), ZeroCurve("bench", "USD", date(2024, 1, 31), nodes,
            CC.CONTINUOUS, DayCountConvention.ACT_365_FIXED))

    repeated_terms = fixtures[2][1]
    distinct_bonds = [(item[1], item[2]) for item in fixtures]
    def portfolio(bonds):
        return sum((price_bond(t, Decimal("0.0525"), c).dirty_price for t, c in bonds), Decimal(0))
    repeated_fixture = next(item for item in fixtures if item[1] is repeated_terms)
    small = [(repeated_fixture[1], repeated_fixture[2])] * 10
    large = [fixtures[i % len(fixtures)][1:] for i in range(100)]
    results["portfolio_repeated_10"] = _measure(lambda: portfolio(small), samples)
    results["portfolio_distinct_7"] = _measure(lambda: portfolio(distinct_bonds), samples)
    results["portfolio_distinct_100"] = _measure(lambda: portfolio(large), samples)
    curve = next(iter(curves.values()))
    results["curve_lookup_6_nodes"] = _measure(lambda: curve_discount_factor(curve, date(2031, 6, 30)), samples * 10)

    tracemalloc.start()
    portfolio(large)
    _current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    results["memory_portfolio_100"] = {"peak_traced_bytes": peak_bytes,
        "measurement": "tracemalloc peak for one 100-bond distinct pricing pass; excludes interpreter baseline"}

    # In-process HTTP API concurrency; this measures application handling, not network/socket latency.
    client = TestClient(create_app())
    request = {"bond": {"issue_date": "2024-01-31", "settlement_date": "2024-01-31",
        "maturity_date": "2034-01-31", "coupon_frequency": 2, "coupon_rate": "0.0525",
        "face_value": "1000000", "day_count": "ACT/ACT ICMA", "business_day_convention": "unadjusted",
        "end_of_month": True}, "currency": "USD", "compounding": "semiannual", "yield_rate": "0.0525"}
    def api_call(_):
        response = client.post("/api/v1/pricing/price", json=request)
        if response.status_code != 200:
            raise RuntimeError(f"pricing API returned HTTP {response.status_code}: {response.text}")
        return response.json()["dirty_price"]
    started = perf_counter_ns()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        api_results = list(pool.map(api_call, range(concurrent_requests)))
    duration_s = (perf_counter_ns() - started) / 1_000_000_000
    latencies = []
    # Concurrent aggregate throughput is meaningful; individual latency samples are captured in a second run.
    def timed_api(_):
        start = perf_counter_ns(); api_call(0); return (perf_counter_ns() - start) / 1000
    with ThreadPoolExecutor(max_workers=workers) as pool:
        latencies = list(pool.map(timed_api, range(concurrent_requests)))
    ordered = sorted(latencies)
    results["concurrent_api_pricing"] = {"requests": concurrent_requests, "workers": workers,
        "aggregate_throughput_requests_per_second": round(concurrent_requests / duration_s, 2),
        "latency_p50_us": round(statistics.median(latencies), 3),
        "latency_p95_us": round(ordered[min(len(ordered)-1, ceil(len(ordered)*.95)-1)], 3),
        "latency_p99_us": round(ordered[min(len(ordered)-1, ceil(len(ordered)*.99)-1)], 3),
        "first_price": api_results[0], "method": "in-process FastAPI TestClient; excludes network/socket overhead"}

    historical = {}
    before_path, after_path = ROOT / "reports" / "benchmark_before.json", ROOT / "reports" / "benchmark_after.json"
    if before_path.exists() and after_path.exists():
        before = json.loads(before_path.read_text(encoding="utf-8"))["benchmarks"]
        after = json.loads(after_path.read_text(encoding="utf-8"))["benchmarks"]
        for key in before.keys() & after.keys():
            before_us = before[key]["median_microseconds_per_call"]
            after_us = after[key]["median_microseconds_per_call"]
            historical[key] = {"before_us": before_us, "after_us": after_us,
                "change_percent": round((after_us - before_us) / before_us * 100, 2)}
    return {"metadata": {"python_version": platform.python_version(), "platform": platform.platform(),
            "samples_per_operation": samples, "warmup_calls": 1, "fixture_count": len(fixtures),
            "input_description": "deterministic synthetic fixed-rate bonds; no market data",
            "optimization_performed": False,
            "historical_comparison_scope": "original single-fixture benchmark reports only; not a before/after comparison of the expanded matrix"},
        "benchmarks": results, "historical_original_fixture_comparison": historical}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "reports" / "benchmark_matrix_latest.json")
    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--concurrent-requests", type=int, default=16)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    report = run_matrix(args.samples, args.concurrent_requests, args.workers)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["benchmarks"], indent=2))
    print(f"Saved matrix benchmark: {args.output}")


if __name__ == "__main__":
    main()
