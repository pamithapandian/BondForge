"""Pricing API integration tests preserve the existing health route."""
from fastapi.testclient import TestClient
from decimal import Decimal

from bondforge.main import create_app


BOND = {
    "issue_date": "2024-01-31", "settlement_date": "2024-01-31", "maturity_date": "2026-01-31",
    "coupon_frequency": 2, "coupon_rate": "0.05", "face_value": "1000",
    "day_count": "ACT/ACT ICMA", "business_day_convention": "unadjusted", "end_of_month": True,
}


def test_price_endpoint_and_existing_health_route() -> None:
    client = TestClient(create_app())
    health = client.get("/health")
    assert health.status_code == 200
    response = client.post("/api/v1/pricing/price", json={
        "bond": BOND, "currency": "USD", "compounding": "semiannual", "yield_rate": "0.05",
    })
    assert response.status_code == 200
    result = response.json()
    assert result["dirty_price"] == "1000.000000000000000000000000000000"
    assert result["clean_price"] == result["dirty_price"]
    assert result["price_unit"] == "currency_amount"
    assert len(result["present_value_breakdown"]) == 4


def test_yield_endpoint_returns_repriced_dirty_price() -> None:
    client = TestClient(create_app())
    response = client.post("/api/v1/pricing/yield", json={
        "bond": BOND, "currency": "USD", "compounding": "semiannual", "market_dirty_price": "1000",
    })
    assert response.status_code == 200
    result = response.json()
    assert abs(Decimal(result["yield_rate"]) - Decimal("0.05")) < Decimal("1e-10")
    assert abs(Decimal(result["pricing_difference"])) < Decimal("1e-8")


def test_invalid_pricing_request_uses_existing_error_envelope() -> None:
    client = TestClient(create_app())
    response = client.post("/api/v1/pricing/price", json={
        "bond": {**BOND, "settlement_date": "2026-01-31"},
        "currency": "USD", "compounding": "semiannual", "yield_rate": "0.05",
    })
    assert response.status_code == 422
    assert response.json()["error"] == "http_error"
