"""Optional independent QuantLib comparison suite."""
import pytest

pytest.importorskip("QuantLib", reason="optional reference dependency not installed")
pytestmark = pytest.mark.reference

from bondforge.validation.reference_suite import run_reference_comparisons
from bondforge.validation.quantlib_adapter import quantlib_version


def test_quantlib_reference_cases_have_no_unresolved_numeric_failures():
    results = run_reference_comparisons()
    failures = [result for result in results if result.status == "fail"]
    assert results
    assert not failures, "\n".join(f"{item.case_id}: {item.absolute_difference} > {item.absolute_tolerance}" for item in failures)
    assert any(result.status == "skipped" for result in results), "unsupported continuous risk/yield comparisons must remain explicit skips"


def test_quantlib_package_version_is_recordable():
    assert quantlib_version().startswith("1.")
