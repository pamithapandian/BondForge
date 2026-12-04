import csv
import json
from datetime import datetime, timezone
from pathlib import Path
import os

import pytest

from bondforge.api.routes import reports


@pytest.fixture
def report_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(reports, "REPORT_DIR", tmp_path)
    return tmp_path


def write_reports(directory: Path):
    (directory / "pytest_results.xml").write_text(
        '<testsuite><testcase name="ok"/><testcase name="bad"><failure/></testcase>'
        '<testcase name="skip"><skipped/></testcase></testsuite>', encoding="utf-8")
    payload = {
        "summary": {"total": 2, "passed": 1, "failed": 0, "skipped": 1},
        "reference_comparisons": [
            {"case_id": "good", "status": "pass", "absolute_difference": "0", "absolute_tolerance": "1e-12"},
            {"case_id": "unsupported", "status": "skipped", "absolute_difference": "", "absolute_tolerance": ""},
        ],
        "discrepancies": [],
    }
    (directory / "validation_results.json").write_text(json.dumps(payload), encoding="utf-8")
    with (directory / "quantlib_comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["case_id", "status", "absolute_difference", "absolute_tolerance"])
        writer.writeheader()
        writer.writerows(payload["reference_comparisons"])
    (directory / "validation_summary.md").write_text("# Generated report", encoding="utf-8")
    (directory / "benchmark_latest.json").write_text(json.dumps({
        "metadata": {"platform": "test"},
        "benchmarks": {"price": {"median_microseconds_per_call": 12.5}},
    }), encoding="utf-8")


@pytest.mark.integration
def test_report_routes_expose_counts_comparisons_and_benchmarks(client, report_dir):
    write_reports(report_dir)
    validation = client.get("/api/v1/reports/validation").json()
    assert validation["pytest_results"] == {"total": 3, "passed": 1, "failed": 1, "skipped": 1}
    assert validation["skipped_cases"][0]["case_id"] == "unsupported"
    assert validation["generated_at"]
    comparisons = client.get("/api/v1/reports/comparisons").json()
    assert comparisons["summary"] == {"total": 2, "passed": 1, "failed": 0, "skipped": 1}
    assert client.get("/api/v1/reports/benchmarks").json()["benchmarks"]["price"]["median_microseconds_per_call"] == 12.5
    index = client.get("/api/v1/reports").json()
    assert index["status"] == "available"
    assert index["discrepancy_count"] == 0
    assert client.get("/api/v1/reports/summary").json()["markdown"] == "# Generated report"


@pytest.mark.integration
def test_report_routes_handle_missing_invalid_and_stale_files(client, report_dir):
    assert client.get("/api/v1/reports/validation").json()["status"] == "empty"
    (report_dir / "validation_results.json").write_text("{bad", encoding="utf-8")
    assert client.get("/api/v1/reports/validation").json()["status"] == "invalid"
    assert client.get("/api/v1/reports/download/validation-results").status_code == 404
    valid = report_dir / "validation_results.json"
    valid.write_text("{}", encoding="utf-8")
    old = datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp()
    os.utime(valid, (old, old))
    assert client.get("/api/v1/reports").json()["reports"]["validation_results.json"]["stale"] is True


@pytest.mark.integration
def test_downloads_only_allowlisted_reports(client, report_dir):
    write_reports(report_dir)
    response = client.get("/api/v1/reports/download/validation-results")
    assert response.status_code == 200
    assert "validation_results.json" in response.headers["content-disposition"]
    assert client.get("/api/v1/reports/download/unknown").status_code == 404
    (report_dir / "benchmark_latest.json").unlink()
    assert client.get("/api/v1/reports/download/benchmark").status_code == 404

