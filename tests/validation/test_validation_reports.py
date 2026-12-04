import csv
import json
from datetime import date

import pytest

from bondforge.validation.report_generator import generate_validation_reports


@pytest.mark.edge
def test_validation_reports_are_machine_readable_and_separate_reference_results(tmp_path):
    data = generate_validation_reports(tmp_path, validation_date=date(2026, 12, 4))
    assert data["summary"]["total"] == data["summary"]["passed"] + data["summary"]["failed"] + data["summary"]["skipped"]
    assert data["test_groups"]["unit"]
    assert json.loads((tmp_path / "validation_results.json").read_text(encoding="utf-8"))["summary"] == data["summary"]
    assert (tmp_path / "validation_summary.md").exists()
    with (tmp_path / "quantlib_comparison.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == data["summary"]["total"]


@pytest.mark.edge
def test_validation_report_marks_missing_quantlib_as_skipped(tmp_path, monkeypatch):
    monkeypatch.setattr("bondforge.validation.report_generator.importlib.util.find_spec", lambda name: None)
    data = generate_validation_reports(tmp_path, validation_date=date(2026, 12, 4))
    assert data["summary"] == {"total": 1, "passed": 0, "failed": 0, "skipped": 1}
    assert data["reference_comparisons"][0]["status"] == "skipped"


@pytest.mark.edge
def test_junit_results_are_reported_separately_from_reference_cases(tmp_path):
    junit = tmp_path / "pytest.xml"
    junit.write_text('''<testsuite tests="3" failures="1" errors="0" skipped="1">
      <testcase name="passed"/><testcase name="failed"><failure/></testcase>
      <testcase name="skipped"><skipped/></testcase></testsuite>''', encoding="utf-8")
    data = generate_validation_reports(tmp_path / "reports", validation_date=date(2026, 12, 4), pytest_junitxml=junit)
    assert data["pytest_results"] == {"status": "available", "source": str(junit),
        "total": 3, "passed": 1, "failed": 1, "skipped": 1}
