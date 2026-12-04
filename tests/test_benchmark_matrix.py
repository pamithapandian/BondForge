"""Smoke checks for the expanded reproducible benchmark dimensions."""
from scripts.benchmark_matrix import run_matrix


def test_matrix_has_required_dimensions_and_reproducible_metadata() -> None:
    report = run_matrix(samples=1, concurrent_requests=4, workers=2)
    benchmarks = report["benchmarks"]
    assert len([key for key in benchmarks if key.startswith(("2y_", "5y_", "10y_", "30y_"))]) == 7
    assert "yield_solver" in benchmarks["5y_semi_annual_act_act_icma"]
    assert "portfolio_repeated_10" in benchmarks
    assert "portfolio_distinct_100" in benchmarks
    assert "concurrent_api_pricing" in benchmarks
    assert report["metadata"]["optimization_performed"] is False
