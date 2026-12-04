"""Reproducible JSON, CSV, and Markdown reports for independent reference cases."""
import argparse
import csv
from datetime import date, datetime, timezone
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import platform
from typing import Any
import xml.etree.ElementTree as ET

from bondforge.validation.comparison import ComparisonResult
from bondforge.validation.discrepancy_analysis import Discrepancy, DiscrepancyClass


def _version(package: str) -> str | None:
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return None


def _record_unavailable() -> ComparisonResult:
    return ComparisonResult("quantlib-suite", "QuantLib unavailable", {}, "", "", "", "", "", "",
                            "skipped", "Install the optional requirements-validation.txt to enable independent comparisons.")


def _markdown(data: dict[str, Any]) -> str:
    summary = data["summary"]
    lines = ["# BondForge Phase 6 Validation Summary", "",
        f"Validation date: {data['metadata']['validation_date']}",
        f"Python: {data['metadata']['python_version']}",
        f"BondForge requirements: {data['metadata']['requirements_file']}",
        f"QuantLib: {data['metadata']['quantlib_version'] or 'not installed'}", "",
        "## Pytest suite results (separate from reference comparisons)", ""]
    test_results = data["pytest_results"]
    if test_results["status"] == "available":
        lines.append(f"Test cases: {test_results['total']} | Passed: {test_results['passed']} | Failed: {test_results['failed']} | Skipped: {test_results['skipped']}")
    else:
        lines.append("No JUnit XML was supplied to the report generator; see the separately executed Pytest results.")
    lines.extend(["", "## Reference comparison results", "",
        f"Cases: {summary['total']} | Passed: {summary['passed']} | Failed: {summary['failed']} | Skipped: {summary['skipped']}", "",
        "Reference comparisons are separate from Pytest unit and invariant results. A skipped case is not a pass.", "",
        "## Comparisons", "",
        "| Case | Convention | BondForge | Reference | Absolute difference | Tolerance | Status |", "|---|---|---:|---:|---:|---:|---|"])
    for row in data["reference_comparisons"]:
        lines.append("| {case_id} | {convention} | {bondforge_result} | {reference_result} | {absolute_difference} | {absolute_tolerance} | {status} |".format(**row))
    lines.extend(["", "## Corrections and discrepancy review", "",
        "A calendar with all seven weekdays marked as weekends is rejected because no following or preceding business day can be found.", ""])
    if not data["discrepancies"]:
        lines.append("No failed reference comparisons were observed.")
    else:
        lines.extend(["| Case | Classification | Explanation |", "|---|---|---|"])
        for item in data["discrepancies"]:
            lines.append(f"| {item['case_id']} | {item['classification']} | {item['explanation']} |")
    lines.extend(["", "## Test commands", "",
        "- Unit: `$env:PYTHONPATH='src'; python -m pytest -m unit`",
        "- Property: `$env:PYTHONPATH='src'; python -m pytest -m property`",
        "- QuantLib reference: `$env:PYTHONPATH='src'; python -m pytest -m reference`",
        "- Edge: `$env:PYTHONPATH='src'; python -m pytest -m edge`",
        "- API integration: `$env:PYTHONPATH='src'; python -m pytest -m integration`", "",
        "Numerical comparisons use Decimal for BondForge results and convert QuantLib binary-float outputs through their decimal string representation. See JSON for inputs, relative differences, and explanations.", ""])
    return "\n".join(lines)


def _read_junit_results(path: Path | str | None) -> dict[str, Any]:
    if path is None:
        return {"status": "not_supplied", "source": None, "total": None, "passed": None, "failed": None, "skipped": None}
    root = ET.parse(path).getroot()
    cases = root.findall(".//testcase")
    skipped = sum(case.find("skipped") is not None for case in cases)
    failed = sum(case.find("failure") is not None or case.find("error") is not None for case in cases)
    return {"status": "available", "source": str(path), "total": len(cases),
            "passed": len(cases) - failed - skipped, "failed": failed, "skipped": skipped}


def generate_validation_reports(output_dir: Path | str = "reports", *, validation_date: date | None = None,
                                pytest_junitxml: Path | str | None = None) -> dict[str, Any]:
    """Run reference comparisons and write JSON, CSV, and Markdown artifacts."""
    if importlib.util.find_spec("QuantLib") is None:
        comparisons = [_record_unavailable()]
        quantlib_version = None
    else:
        from bondforge.validation.reference_suite import run_reference_comparisons
        from bondforge.validation.quantlib_adapter import quantlib_version as get_ql_version
        comparisons = run_reference_comparisons()
        quantlib_version = get_ql_version()
    counts = {status: sum(item.status == status for item in comparisons) for status in ("pass", "fail", "skipped")}
    discrepancies = [Discrepancy(item.case_id, DiscrepancyClass.UNRESOLVED, False,
        item.convention, "Reference outputs differ beyond the declared tolerance; review schedule, settlement, basis, rounding, and numerical precision.")
        for item in comparisons if item.status == "fail"]
    data: dict[str, Any] = {
        "metadata": {
            "validation_date": (validation_date or datetime.now(timezone.utc).date()).isoformat(),
            "python_version": platform.python_version(),
            "bondforge_version": _version("bondforge"),
            "package_versions": {package: _version(package) for package in
                ("fastapi", "uvicorn", "pydantic", "pytest", "hypothesis", "QuantLib")},
            "quantlib_version": quantlib_version,
            "requirements_file": "requirements-validation.txt (optional reference dependency)",
        },
        "validation_configuration": {
            "rate_representation": "annual Decimal fraction; QuantLib reference inputs converted to binary float",
            "currency_rounding": "BondForge coupons/accrued interest use cent ROUND_HALF_UP; reference tolerances include cent-rounding bounds",
            "tolerance_policy": "Day-count and curve values use 1e-12 absolute tolerance; price tolerances use half-cent-per-cash-flow bounds; yield and risk tolerances translate that price bound through modified duration and time weights.",
            "day_count_mapping": "ACT/ACT ISDA, ACT/ACT ISMA with explicit coupon context, ACT/365 Fixed, ACT/360, 30/360 USA, European, and ISDA",
            "curve_interpolation_mapping": "QuantLib ZeroCurve Linear for linear_zero; DiscountCurve LogLinear for linear_log_discount_factor",
            "extrapolation": "unsupported outside BondForge node coverage; comparisons stay within nodes",
        },
        "test_groups": {"unit": "run separately with Pytest marker; result is not inferred by this report command",
            "property": "run separately with Pytest marker; result is not inferred by this report command",
            "reference": "QuantLib comparison cases in this report; Pytest result is separate",
            "edge": "run separately with Pytest marker; result is not inferred by this report command",
            "integration": "run separately with Pytest marker; result is not inferred by this report command"},
        "pytest_results": _read_junit_results(pytest_junitxml),
        "summary": {"total": len(comparisons), "passed": counts["pass"], "failed": counts["fail"],
                    "skipped": counts["skipped"]},
        "reference_comparisons": [item.to_dict() for item in comparisons],
        "discrepancies": [{**item.__dict__, "classification": item.classification.value} for item in discrepancies],
    }
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "validation_results.json").write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    if comparisons:
        with (directory / "quantlib_comparison.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(comparisons[0].to_dict().keys()))
            writer.writeheader()
            writer.writerows(item.to_dict() for item in comparisons)
    (directory / "validation_summary.md").write_text(_markdown(data), encoding="utf-8")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="reports")
    parser.add_argument("--validation-date", type=date.fromisoformat)
    parser.add_argument("--pytest-junitxml")
    args = parser.parse_args()
    data = generate_validation_reports(args.output_dir, validation_date=args.validation_date,
                                      pytest_junitxml=args.pytest_junitxml)
    print(json.dumps(data["summary"], indent=2))


if __name__ == "__main__":
    main()
