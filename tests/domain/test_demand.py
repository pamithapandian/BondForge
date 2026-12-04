"""Unit, edge, and property tests for demand response (not yield risk)."""
from decimal import Decimal

import pytest
from hypothesis import given, strategies as st

from bondforge.domain.demand.elasticity import (
    DemandObservation, DemandSource, arc_price_elasticity, project_demand,
)

D = Decimal


def test_constant_elasticity_base_point_and_price_scenarios() -> None:
    rows = project_demand(D("100"), D("1000"), D("-1.5"),
                          (D("100"), D("110"), D("90")), DemandSource.OBSERVED, DemandSource.SYNTHETIC)
    assert rows[0].quantity == D("1000")
    assert rows[1].quantity < rows[0].quantity < rows[2].quantity
    assert all(row.base_source is DemandSource.OBSERVED and row.elasticity_source is DemandSource.SYNTHETIC for row in rows)


def test_arc_elasticity_midpoint_formula_signed() -> None:
    value = arc_price_elasticity(DemandObservation(D("100"), D("1000")),
                                 DemandObservation(D("110"), D("900")))
    assert abs(value - D("-1.105263157894736842105263158")) < D("1e-27")


def test_zero_base_quantity_stays_zero() -> None:
    result = project_demand(D("10"), D("0"), D("-2"), (D("5"), D("10"), D("20")),
                            DemandSource.OBSERVED, DemandSource.OBSERVED)
    assert [row.quantity for row in result] == [D("0"), D("0"), D("0")]


def test_arc_rejects_equal_prices_and_both_zero_quantities() -> None:
    with pytest.raises(ValueError, match="prices are equal"):
        arc_price_elasticity(DemandObservation(D("10"), D("1")), DemandObservation(D("10"), D("2")))
    with pytest.raises(ValueError, match="both quantities are zero"):
        arc_price_elasticity(DemandObservation(D("10"), D("0")), DemandObservation(D("11"), D("0")))


@pytest.mark.parametrize("p,q,e,scenarios", [
    (D("0"), D("1"), D("-1"), (D("1"),)),
    (D("1"), D("-1"), D("-1"), (D("1"),)),
    (D("1"), D("1"), D("NaN"), (D("1"),)),
    (D("1"), D("1"), D("-21"), (D("1"),)),
    (D("1"), D("1"), D("-1"), (D("0"),)),
    (D("-1"), D("1"), D("-1"), (D("1"),)),
    (D("1E-19"), D("1"), D("-1"), (D("1"),)),
    (D("1"), D("1E+19"), D("-1"), (D("1"),)),
    (D("1"), D("1"), D("-1"), (D("-1"),)),
    (D("1"), D("1"), D("-1"), (D("1E+19"),)),
    (D("1"), D("1"), D("-1"), (D("1E+7"),)),
])
def test_invalid_projection_inputs(p: Decimal, q: Decimal, e: Decimal, scenarios: tuple[Decimal, ...]) -> None:
    with pytest.raises(ValueError):
        project_demand(p, q, e, scenarios, DemandSource.SYNTHETIC, DemandSource.SYNTHETIC)


@pytest.mark.parametrize("elasticity, relation", [
    (D("-2"), "inverse"), (D("0"), "constant"), (D("2"), "direct"),
])
def test_zero_negative_and_positive_elasticity_scenario_behavior(elasticity: Decimal, relation: str) -> None:
    rows = project_demand(D("100"), D("1000"), elasticity,
        (D("90"), D("100"), D("110")), DemandSource.OBSERVED, DemandSource.SYNTHETIC)
    low, base, high = (row.quantity for row in rows)
    if relation == "inverse":
        assert low > base > high
    elif relation == "direct":
        assert low < base < high
    else:
        assert low == base == high == D("1000")


def test_extreme_but_permitted_inputs_and_zero_elasticity_are_finite() -> None:
    rows = project_demand(D("1E+18"), D("1E+18"), D("0"), (D("1E+18"),),
        DemandSource.OBSERVED, DemandSource.OBSERVED)
    assert rows[0].quantity == D("1E+18")


def test_arc_elasticity_increase_decrease_and_zero_quantity_change() -> None:
    increasing_price = arc_price_elasticity(DemandObservation(D("100"), D("100")),
        DemandObservation(D("110"), D("120")))
    decreasing_price = arc_price_elasticity(DemandObservation(D("100"), D("100")),
        DemandObservation(D("90"), D("120")))
    unchanged_quantity = arc_price_elasticity(DemandObservation(D("100"), D("100")),
        DemandObservation(D("110"), D("100")))
    assert abs(increasing_price - D("1.909090909090909090909090909")) < D("1e-27")
    assert abs(decreasing_price - D("-1.727272727272727272727272727")) < D("1e-27")
    assert unchanged_quantity == 0


def test_projection_rejects_demand_overflow_from_extreme_elasticity() -> None:
    with pytest.raises(ValueError, match="demand quantity must not exceed"):
        project_demand(D("1"), D("1E+18"), D("-20"), (D("1E-6"),),
                       DemandSource.SYNTHETIC, DemandSource.SYNTHETIC)


@given(
    base=st.decimals(min_value="0.01", max_value="100000", places=2, allow_nan=False, allow_infinity=False),
    qty=st.decimals(min_value="0", max_value="1000000", places=2, allow_nan=False, allow_infinity=False),
    elasticity=st.decimals(min_value="-5", max_value="-0.01", places=2, allow_nan=False, allow_infinity=False),
    factor=st.decimals(min_value="1.01", max_value="4", places=2, allow_nan=False, allow_infinity=False),
)
def test_negative_elasticity_decreases_quantity_when_price_increases(
    base: Decimal, qty: Decimal, elasticity: Decimal, factor: Decimal
) -> None:
    result = project_demand(base, qty, elasticity, (base, base * factor), DemandSource.SYNTHETIC, DemandSource.SYNTHETIC)
    assert result[0].quantity == qty
    assert result[1].quantity <= qty


@given(
    p1=st.integers(min_value=1, max_value=10000),
    p2=st.integers(min_value=1, max_value=10000),
    q1=st.integers(min_value=0, max_value=100000),
    q2=st.integers(min_value=0, max_value=100000),
)
def test_arc_elasticity_is_symmetric_when_observation_order_is_reversed(p1: int, p2: int, q1: int, q2: int) -> None:
    if p1 == p2 or (q1 == 0 and q2 == 0):
        return
    a, b = DemandObservation(D(p1), D(q1)), DemandObservation(D(p2), D(q2))
    assert arc_price_elasticity(a, b) == arc_price_elasticity(b, a)
