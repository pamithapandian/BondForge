"""Deterministic microbenchmarks for BondForge financial hot paths (no extra dependencies)."""
from __future__ import annotations

import argparse
from datetime import date
from decimal import Decimal
import json
import platform
from pathlib import Path
import statistics
import sys
from time import perf_counter_ns

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from bondforge.domain.analytics.risk_summary import calculate_risk_summary
from bondforge.domain.market_data.discount_factors import curve_discount_factor
from bondforge.domain.market_data.models import CurveNode, ZeroCurve
from bondforge.domain.models import BondTerms, BusinessDayConvention, CouponFrequency, DayCountConvention
from bondforge.domain.pricing.bond_pricing import price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention as CC
from bondforge.domain.pricing.yield_solver import solve_yield
from bondforge.domain.schedule import generate_coupon_schedule


def _fixtures():
    terms = BondTerms(date(2024, 1, 31), date(2024, 4, 15), date(2034, 1, 31),
        CouponFrequency.SEMI_ANNUAL, Decimal("0.0525"), Decimal("1000000"),
        DayCountConvention.ACT_ACT_ICMA, BusinessDayConvention.UNADJUSTED, end_of_month=True)
    curve = ZeroCurve("benchmark-usd", "USD", date(2024, 1, 31),
        tuple(CurveNode(day, rate) for day, rate in (
            (date(2024, 7, 31), Decimal("0.04")),
            (date(2025, 1, 31), Decimal("0.041")),
            (date(2026, 1, 31), Decimal("0.043")),
            (date(2029, 1, 31), Decimal("0.045")),
            (date(2034, 1, 31), Decimal("0.047")))),
        CC.CONTINUOUS, DayCountConvention.ACT_365_FIXED)
    price = price_bond(terms, Decimal("0.0525"), CC.SEMI_ANNUAL)
    return terms, curve, price.dirty_price


def run_benchmarks(*, batches: int = 5, warmups: int = 2, scale: int = 1) -> dict[str, object]:
    terms, curve, market_price = _fixtures()
    benchmarks = {
        "schedule_10y_semiannual": (lambda: generate_coupon_schedule(terms), 100 * scale),
        "price_10y_semiannual": (lambda: price_bond(terms, Decimal("0.0525"), CC.SEMI_ANNUAL), 50 * scale),
        "ytm_solve_10y_semiannual": (lambda: solve_yield(terms, market_price, CC.SEMI_ANNUAL,
            tolerance=Decimal("1e-10"), max_iterations=100), 10 * scale),
        "risk_summary_10y_semiannual": (lambda: calculate_risk_summary(terms, Decimal("0.0525"), CC.SEMI_ANNUAL), 5 * scale),
        "curve_discount_lookup_5_nodes": (lambda: curve_discount_factor(curve, date(2028, 6, 30)), 200 * scale),
    }
    results: dict[str, object] = {}
    for name, (operation, iterations) in benchmarks.items():
        for _ in range(warmups):
            operation()
        batch_ns: list[float] = []
        for _ in range(batches):
            started = perf_counter_ns()
            for _ in range(iterations):
                operation()
            batch_ns.append((perf_counter_ns() - started) / iterations)
        median_ns = statistics.median(batch_ns)
        results[name] = {
            "iterations_per_batch": iterations,
            "batches": batches,
            "median_microseconds_per_call": round(median_ns / 1000, 3),
            "median_calls_per_second": round(1_000_000_000 / median_ns, 2),
            "batch_microseconds_per_call": [round(value / 1000, 3) for value in batch_ns],
        }
    return {
        "metadata": {"python_version": platform.python_version(), "platform": platform.platform(),
            "batches": batches, "warmups": warmups, "scale": scale,
            "financial_fixture": "synthetic 10-year USD 5.25% semiannual bond; no market data"},
        "benchmarks": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "reports" / "benchmark.json")
    parser.add_argument("--batches", type=int, default=5)
    parser.add_argument("--warmups", type=int, default=2)
    parser.add_argument("--scale", type=int, default=1)
    parser.add_argument("--baseline", type=Path,
                        help="optional earlier benchmark JSON; emits per-case before/after percentages")
    args = parser.parse_args()
    if min(args.batches, args.warmups + 1, args.scale) <= 0:
        parser.error("batches and scale must be positive; warmups must be non-negative")
    report = run_benchmarks(batches=args.batches, warmups=args.warmups, scale=args.scale)
    if args.baseline is not None:
        baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
        report["comparison"] = {}
        for name, result in report["benchmarks"].items():
            before = baseline["benchmarks"][name]["median_microseconds_per_call"]
            after = result["median_microseconds_per_call"]
            result["baseline_microseconds_per_call"] = before
            result["change_percent"] = round((after - before) / before * 100, 2)
            result["speedup"] = round(before / after, 3)
            report["comparison"][name] = {"before_us": before, "after_us": after,
                "runtime_change_percent": result["change_percent"], "speedup": result["speedup"]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["benchmarks"], indent=2))
    print(f"Saved benchmark report: {args.output}")


if __name__ == "__main__":
    main()
