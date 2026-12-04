"""Analytics API endpoint integration coverage."""
from decimal import Decimal
from fastapi.testclient import TestClient
from bondforge.main import create_app

BOND = {
    "issue_date": "2024-01-31", "settlement_date": "2024-01-31", "maturity_date": "2026-01-31",
    "coupon_frequency": 2, "coupon_rate": "0.05", "face_value": "1000",
    "day_count": "ACT/ACT ICMA", "business_day_convention": "unadjusted", "end_of_month": True,
}


def _base() -> dict[str, object]:
    return {"bond": BOND, "currency": "USD", "compounding": "semiannual", "yield_rate": "0.05"}


def test_duration_convexity_and_dv01_endpoints() -> None:
    client = TestClient(create_app())
    duration = client.post("/api/v1/analytics/duration", json=_base())
    convexity = client.post("/api/v1/analytics/convexity", json=_base())
    dv01 = client.post("/api/v1/analytics/dv01", json=_base())
    assert duration.status_code == convexity.status_code == dv01.status_code == 200
    assert duration.json()["duration_unit"] == "years"
    assert Decimal(duration.json()["modified_duration"]) > 0
    assert Decimal(convexity.json()["convexity"]) > 0
    assert Decimal(dv01.json()["dv01"]) > 0
    assert Decimal(dv01.json()["signed_pv01"]) < 0


def test_sensitivity_and_risk_summary_endpoints() -> None:
    client = TestClient(create_app())
    body = {**_base(), "yield_shocks_bps": ["10", "0", "-10"]}
    sensitivity = client.post("/api/v1/analytics/sensitivity", json=body)
    summary = client.post("/api/v1/analytics/risk-summary", json=body)
    assert sensitivity.status_code == summary.status_code == 200
    assert [row["yield_shock_bps"] for row in sensitivity.json()["scenarios"]] == ["-10", "0", "10"]
    assert summary.json()["dirty_price"] == sensitivity.json()["base_dirty_price"]


def test_invalid_dv01_bump_uses_existing_error_envelope() -> None:
    client = TestClient(create_app())
    body = {**_base(), "yield_rate": "-0.99995", "compounding": "annual", "bump_size_bps": "1"}
    response = client.post("/api/v1/analytics/dv01", json=body)
    assert response.status_code == 422
    assert response.json()["error"] == "http_error"

