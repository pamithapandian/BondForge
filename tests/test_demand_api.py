"""API contract and validation tests for demand scenarios."""
from fastapi.testclient import TestClient

from bondforge.main import create_app

client = TestClient(create_app())


def test_scenario_api_labels_synthetic_assumptions() -> None:
    response = client.post("/api/v1/demand/scenarios", json={
        "base_price": "100", "base_quantity": "500", "elasticity": "-1.2",
        "scenario_prices": ["90", "100", "110"], "base_source": "observed",
        "elasticity_source": "synthetic",
    })
    assert response.status_code == 200
    body = response.json()
    assert body["model"] == "constant_elasticity"
    assert body["interpretation"] == "scenario projections are modeled, not observations at the scenario prices"
    assert all(row["base_source"] == "observed" and row["elasticity_source"] == "synthetic"
               for row in body["projections"])


def test_arc_elasticity_api_uses_midpoint_and_provenance() -> None:
    response = client.post("/api/v1/demand/arc-elasticity", json={
        "first_price": "100", "first_quantity": "1000",
        "second_price": "110", "second_quantity": "900", "source": "observed",
    })
    assert response.status_code == 200
    assert abs(float(response.json()["elasticity"]) - (-1.1052631578947368)) < 1e-15
    assert response.json()["source"] == "observed"
    assert response.json()["method"] == "midpoint_arc"


def test_invalid_and_equal_price_api_inputs_return_422() -> None:
    scenario = client.post("/api/v1/demand/scenarios", json={
        "base_price": "100", "base_quantity": "10", "elasticity": "-1",
        "scenario_prices": ["0"], "base_source": "synthetic", "elasticity_source": "synthetic",
    })
    arc = client.post("/api/v1/demand/arc-elasticity", json={
        "first_price": "100", "first_quantity": "10",
        "second_price": "100", "second_quantity": "9", "source": "observed",
    })
    assert scenario.status_code == 422
    assert arc.status_code == 422
