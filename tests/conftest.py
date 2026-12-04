import pytest
from fastapi.testclient import TestClient

from bondforge.main import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Assign stable run groups without editing every existing test module."""
    for item in items:
        if any(item.get_closest_marker(name) for name in ("unit", "property", "reference", "edge", "integration")):
            continue
        path = str(item.path).replace("\\", "/")
        if "/validation/test_quantlib" in path:
            item.add_marker(pytest.mark.reference)
        elif "/validation/test_financial_invariants" in path:
            item.add_marker(pytest.mark.property)
        elif "/validation/test_edge_cases" in path or "/validation/test_precision" in path:
            item.add_marker(pytest.mark.edge)
        elif path.endswith("_api.py") or path.endswith("test_health.py"):
            item.add_marker(pytest.mark.integration)
        elif getattr(item.function, "is_hypothesis_test", False):
            item.add_marker(pytest.mark.property)
        else:
            item.add_marker(pytest.mark.unit)
