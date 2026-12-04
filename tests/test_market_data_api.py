from decimal import Decimal


CURVE = {
    "curve_id": "synthetic-usd-test", "currency": "USD", "valuation_date": "2025-01-01",
    "compounding": "continuous", "day_count": "ACT/365 Fixed", "interpolation": "linear_zero",
    "source_id": "synthetic_demo",
    "nodes": [
        {"maturity_date": "2026-01-01", "zero_rate": "0.03", "instrument_type": "zero_rate"},
        {"maturity_date": "2027-01-01", "zero_rate": "0.04", "instrument_type": "zero_rate"},
    ],
}


def test_curve_creation_query_forward_and_analytics_endpoints(client):
    created = client.post("/api/v1/market-data/curves", json=CURVE)
    query = client.post("/api/v1/market-data/curves/query", json={
        "curve": CURVE, "maturity_dates": ["2026-01-01", "2026-07-02"]})
    forward = client.post("/api/v1/market-data/forward-rates", json={
        "curve": CURVE, "start_date": "2026-01-01", "end_date": "2027-01-01"})
    analytics = client.post("/api/v1/market-data/curves/analytics", json={"curve": CURVE})
    assert created.status_code == query.status_code == forward.status_code == analytics.status_code == 200
    assert Decimal(query.json()["points"][0]["discount_factor"]) > 0
    assert Decimal(forward.json()["forward_rate"]) > 0
    assert analytics.json()["nodes"][1]["slope_from_previous"] is not None
    assert created.json()["synthetic"] is True


def test_curve_api_rejects_unsorted_nodes_and_out_of_range_query(client):
    unsorted = {**CURVE, "nodes": list(reversed(CURVE["nodes"]))}
    response = client.post("/api/v1/market-data/curves", json=unsorted)
    outside = client.post("/api/v1/market-data/curves/query", json={
        "curve": CURVE, "maturity_dates": ["2028-01-01"]})
    assert response.status_code == outside.status_code == 422


def test_curve_based_pricing_endpoint(client):
    request = {
        "bond": {
            "issue_date": "2025-01-01", "settlement_date": "2025-04-01", "maturity_date": "2027-01-01",
            "coupon_frequency": 2, "coupon_rate": "0.05", "face_value": "1000",
            "day_count": "ACT/365 Fixed", "business_day_convention": "unadjusted",
        },
        "currency": "USD", "curve": {
            **CURVE,
            "nodes": [
                {"maturity_date": "2025-04-01", "zero_rate": "0.029"},
                {"maturity_date": "2025-07-01", "zero_rate": "0.03"},
                {"maturity_date": "2026-01-01", "zero_rate": "0.032"},
                {"maturity_date": "2026-07-01", "zero_rate": "0.034"},
                {"maturity_date": "2027-01-01", "zero_rate": "0.036"},
            ],
        },
    }
    response = client.post("/api/v1/pricing/curve-based", json=request)
    assert response.status_code == 200
    data = response.json()
    assert data["dirty_price"] != data["clean_price"]
    assert len(data["present_value_breakdown"]) == 4

