"""Read-only access to the finite set of generated validation artifacts."""
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])
REPORT_DIR = Path(__file__).resolve().parents[4] / "reports"
STALE_AFTER_SECONDS = 7 * 24 * 60 * 60
REPORT_FILES = {
    "validation-results": ("validation_results.json", "application/json"),
    "quantlib-comparison": ("quantlib_comparison.csv", "text/csv"),
    "benchmark": ("benchmark_latest.json", "application/json"),
}


def _report_file(filename: str) -> Path:
    root = REPORT_DIR.resolve()
    path = (root / filename).resolve()
    if path.parent != root or path.name != filename:
        raise ValueError("Report path is outside the allowed report directory")
    return path


def _file_status(filename: str) -> dict[str, Any]:
    path = _report_file(filename)
    if not path.is_file():
        return {"status": "missing", "last_modified": None, "stale": False}
    modified = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
    age = max(0.0, (datetime.now(timezone.utc) - modified).total_seconds())
    return {"status": "available", "last_modified": modified.isoformat(),
            "stale": age > STALE_AFTER_SECONDS}


def _read_json(filename: str) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    status = _file_status(filename)
    if status["status"] == "missing":
        return None, status
    try:
        payload = json.loads(_report_file(filename).read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Expected a JSON object")
        if filename == "validation_results.json":
            if not isinstance(payload.get("summary"), dict):
                raise ValueError("Validation summary is missing")
            if not isinstance(payload.get("reference_comparisons"), list):
                raise ValueError("Reference comparison rows are missing")
            if not isinstance(payload.get("discrepancies"), list):
                raise ValueError("Discrepancy rows are missing")
        if filename == "benchmark_latest.json" and not isinstance(payload.get("benchmarks", {}), dict):
            raise ValueError("Benchmark metrics must be an object")
        return payload, status
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        return None, {**status, "status": "invalid"}


def _read_junit() -> tuple[dict[str, int] | None, dict[str, Any]]:
    status = _file_status("pytest_results.xml")
    if status["status"] == "missing":
        return None, status
    try:
        root = ET.parse(_report_file("pytest_results.xml")).getroot()
        cases = root.findall(".//testcase")
        skipped = sum(case.find("skipped") is not None for case in cases)
        failed = sum(case.find("failure") is not None or case.find("error") is not None for case in cases)
        return {"total": len(cases), "passed": len(cases) - failed - skipped,
                "failed": failed, "skipped": skipped}, status
    except (OSError, ET.ParseError, ValueError):
        return None, {**status, "status": "invalid"}


def _read_csv(filename: str) -> tuple[list[dict[str, str]] | None, dict[str, Any]]:
    status = _file_status(filename)
    if status["status"] == "missing":
        return None, status
    try:
        with _report_file(filename).open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle)), status
    except (OSError, UnicodeError, csv.Error):
        return None, {**status, "status": "invalid"}


def _overall_status(*statuses: dict[str, Any]) -> str:
    values = [item["status"] for item in statuses]
    if "invalid" in values:
        return "partial" if "available" in values else "invalid"
    if "available" in values:
        return "available" if all(value == "available" for value in values) else "partial"
    return "empty"


def _latest_timestamp(*statuses: dict[str, Any]) -> str | None:
    dates = [datetime.fromisoformat(item["last_modified"]) for item in statuses if item.get("last_modified")]
    return max(dates).isoformat() if dates else None


@router.get("", summary="Summarize generated report availability")
def report_index() -> dict[str, Any]:
    pytest, pytest_status = _read_junit()
    validation, validation_status = _read_json("validation_results.json")
    comparisons, comparison_status = _read_csv("quantlib_comparison.csv")
    benchmark, benchmark_status = _read_json("benchmark_latest.json")
    summary_status = _file_status("validation_summary.md")
    statuses = {
        "pytest_results.xml": pytest_status,
        "validation_results.json": validation_status,
        "quantlib_comparison.csv": comparison_status,
        "validation_summary.md": summary_status,
        "benchmark_latest.json": benchmark_status,
    }
    comparison_summary = (validation or {}).get("summary")
    if comparison_summary is None and comparisons is not None:
        comparison_summary = {
            "total": len(comparisons),
            "passed": sum(row.get("status") == "pass" for row in comparisons),
            "failed": sum(row.get("status") == "fail" for row in comparisons),
            "skipped": sum(row.get("status") == "skipped" for row in comparisons),
        }
    return {
        "status": _overall_status(*statuses.values()),
        "generated_at": _latest_timestamp(*statuses.values()),
        "reports": statuses,
        "pytest_results": pytest,
        "reference_comparisons": comparison_summary,
        "discrepancy_count": len((validation or {}).get("discrepancies", [])),
        "benchmark_count": len((benchmark or {}).get("benchmarks", {})),
        "stale_after_days": 7,
    }


@router.get("/validation", summary="Get Pytest counts, reference comparisons, and discrepancies")
def validation_report() -> dict[str, Any]:
    tests, junit_status = _read_junit()
    data, json_status = _read_json("validation_results.json")
    comparisons = (data or {}).get("reference_comparisons", [])
    if not isinstance(comparisons, list):
        comparisons = []
    discrepancies = (data or {}).get("discrepancies", [])
    if not isinstance(discrepancies, list):
        discrepancies = []
    return {
        "status": _overall_status(junit_status, json_status),
        "generated_at": _latest_timestamp(junit_status, json_status),
        "pytest_results": tests,
        "reference_summary": (data or {}).get("summary"),
        "reference_comparisons": comparisons,
        "skipped_cases": [row for row in comparisons if isinstance(row, dict) and row.get("status") == "skipped"],
        "discrepancies": discrepancies,
        "files": {"pytest_results.xml": junit_status, "validation_results.json": json_status},
    }


@router.get("/comparisons", summary="Get comparison rows and discrepancy details")
def comparison_report() -> dict[str, Any]:
    rows, csv_status = _read_csv("quantlib_comparison.csv")
    data, json_status = _read_json("validation_results.json")
    if rows is None and isinstance((data or {}).get("reference_comparisons"), list):
        rows = (data or {})["reference_comparisons"]
    comparisons = rows or []
    summary = {
        "total": len(comparisons),
        "passed": sum(row.get("status") == "pass" for row in comparisons),
        "failed": sum(row.get("status") == "fail" for row in comparisons),
        "skipped": sum(row.get("status") == "skipped" for row in comparisons),
    }
    return {
        "status": _overall_status(csv_status, json_status),
        "generated_at": _latest_timestamp(csv_status, json_status),
        "summary": summary,
        "comparisons": comparisons,
        "skipped_cases": [row for row in comparisons if row.get("status") == "skipped"],
        "discrepancies": (data or {}).get("discrepancies", []),
        "files": {"quantlib_comparison.csv": csv_status, "validation_results.json": json_status},
    }


@router.get("/benchmarks", summary="Get latest generated benchmark results")
def benchmark_report() -> dict[str, Any]:
    data, status = _read_json("benchmark_latest.json")
    data = data or {}
    benchmarks = data.get("benchmarks", {})
    if not isinstance(benchmarks, dict):
        status, benchmarks = {**status, "status": "invalid"}, {}
    return {"status": status["status"], "generated_at": status.get("last_modified"),
            "metadata": data.get("metadata", {}), "benchmarks": benchmarks, "file": status}


@router.get("/summary", summary="Get generated Markdown validation summary")
def markdown_summary() -> dict[str, Any]:
    status = _file_status("validation_summary.md")
    content = None
    if status["status"] == "available":
        try:
            content = _report_file("validation_summary.md").read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            status = {**status, "status": "invalid"}
    return {"status": status["status"], "generated_at": status.get("last_modified"),
            "markdown": content, "file": status}


@router.get("/download/{report_name}", summary="Download an allowlisted generated JSON or CSV report")
def download_report(report_name: str) -> FileResponse:
    if report_name not in REPORT_FILES:
        raise HTTPException(status_code=404, detail="Report is not available for download")
    filename, media_type = REPORT_FILES[report_name]
    path = _report_file(filename)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Report file has not been generated")
    if filename.endswith(".json"):
        _, status = _read_json(filename)
        if status["status"] != "available":
            raise HTTPException(status_code=404, detail="A valid report file has not been generated")
    elif filename.endswith(".csv"):
        rows, status = _read_csv(filename)
        if rows is None or status["status"] != "available":
            raise HTTPException(status_code=404, detail="A valid report file has not been generated")
    return FileResponse(path, media_type=media_type, filename=filename)

