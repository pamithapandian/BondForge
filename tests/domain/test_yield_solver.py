"""Yield solver regression and property tests."""
from datetime import date
from decimal import Decimal
import pytest
from hypothesis import given, settings, strategies as st

from bondforge.domain.models import BondTerms, BusinessDayConvention, CouponFrequency, DayCountConvention
from bondforge.domain.pricing.bond_pricing import price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention as CC
from bondforge.domain.pricing.errors import YieldBracketError, YieldConvergenceError
from bondforge.domain.pricing.yield_solver import solve_yield


def make_terms(**changes: object) -> BondTerms:
    values = dict(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31), maturity_date=date(2027, 1, 31),
        coupon_frequency=CouponFrequency.SEMI_ANNUAL, coupon_rate=Decimal("0.05"), face_value=Decimal("1000"),
        day_count=DayCountConvention.ACT_ACT_ICMA, business_day_convention=BusinessDayConvention.UNADJUSTED, end_of_month=True)
    values.update(changes)
    return BondTerms(**values)


@pytest.mark.parametrize("yield_rate", [Decimal(0), Decimal("0.05"), Decimal("-0.02")])
def test_yield_round_trip_known_price(yield_rate: Decimal) -> None:
    terms = make_terms()
    dirty = price_bond(terms, yield_rate, CC.SEMI_ANNUAL).dirty_price
    solved = solve_yield(terms, dirty, CC.SEMI_ANNUAL)
    assert abs(solved.yield_rate - yield_rate) < Decimal("1e-10")
    assert abs(solved.pricing_difference) < Decimal("1e-8")


def test_yield_solver_handles_zero_coupon() -> None:
    terms = make_terms(coupon_rate=Decimal(0))
    dirty = price_bond(terms, Decimal("0.04"), CC.ANNUAL).dirty_price
    solved = solve_yield(terms, dirty, CC.ANNUAL)
    assert abs(solved.yield_rate - Decimal("0.04")) < Decimal("1e-10")


def test_yield_solver_reports_invalid_price_and_unbracketed_price() -> None:
    terms = make_terms()
    with pytest.raises(ValueError, match="positive Decimal"):
        solve_yield(terms, Decimal(0), CC.SEMI_ANNUAL)
    with pytest.raises(YieldBracketError, match="not bracketed"):
        solve_yield(terms, Decimal("1000"), CC.SEMI_ANNUAL,
            lower_bound=Decimal("0.10"), upper_bound=Decimal("0.20"))


def test_yield_solver_reports_iteration_exhaustion() -> None:
    terms = make_terms()
    price = price_bond(terms, Decimal("0.05789"), CC.SEMI_ANNUAL).dirty_price
    with pytest.raises(YieldConvergenceError, match="did not converge"):
        solve_yield(terms, price, CC.SEMI_ANNUAL, tolerance=Decimal("1e-30"), max_iterations=1)


def test_identical_inputs_are_deterministic() -> None:
    terms = make_terms()
    assert price_bond(terms, Decimal("0.05"), CC.SEMI_ANNUAL) == price_bond(terms, Decimal("0.05"), CC.SEMI_ANNUAL)


@settings(max_examples=30)
@given(st.decimals(min_value="-0.10", max_value="0.15", places=4, allow_nan=False, allow_infinity=False))
def test_price_yield_round_trip_property(yield_rate: Decimal) -> None:
    terms = make_terms()
    dirty = price_bond(terms, yield_rate, CC.SEMI_ANNUAL).dirty_price
    solved = solve_yield(terms, dirty, CC.SEMI_ANNUAL)
    assert abs(solved.yield_rate - yield_rate) < Decimal("1e-9")
    assert abs(solved.pricing_difference) < Decimal("1e-7")


@given(
    st.decimals(min_value="-0.10", max_value="0.15", places=4, allow_nan=False, allow_infinity=False),
    st.decimals(min_value="0.0001", max_value="0.02", places=4, allow_nan=False, allow_infinity=False),
)
def test_higher_yield_reduces_price_for_positive_cash_flows(yield_rate: Decimal, increment: Decimal) -> None:
    terms = make_terms()
    lower = price_bond(terms, yield_rate, CC.SEMI_ANNUAL).dirty_price
    higher = price_bond(terms, yield_rate + increment, CC.SEMI_ANNUAL).dirty_price
    assert higher < lower

@pytest.mark.parametrize("frequency, compounding", [
    (CouponFrequency.ANNUAL, CC.ANNUAL),
    (CouponFrequency.SEMI_ANNUAL, CC.SEMI_ANNUAL),
    (CouponFrequency.QUARTERLY, CC.QUARTERLY),
    (CouponFrequency.MONTHLY, CC.MONTHLY),
])
def test_pricing_and_yield_support_each_coupon_frequency(frequency: CouponFrequency, compounding: CC) -> None:
    terms = make_terms(issue_date=date(2024, 1, 1), settlement_date=date(2024, 1, 1),
        maturity_date=date(2025, 1, 1), coupon_frequency=frequency)
    known_yield = Decimal("0.0475")
    dirty = price_bond(terms, known_yield, compounding).dirty_price
    solved = solve_yield(terms, dirty, compounding)
    assert abs(solved.yield_rate - known_yield) < Decimal("1e-9")


def test_continuous_compounding_yield_round_trip() -> None:
    terms = make_terms()
    known_yield = Decimal("0.04321")
    dirty = price_bond(terms, known_yield, CC.CONTINUOUS).dirty_price
    solved = solve_yield(terms, dirty, CC.CONTINUOUS)
    assert abs(solved.yield_rate - known_yield) < Decimal("1e-9")


def test_solver_rejects_nonfinite_or_inverted_yield_bounds() -> None:
    terms = make_terms()
    with pytest.raises(ValueError, match="finite Decimal"):
        solve_yield(terms, Decimal("1000"), CC.SEMI_ANNUAL, lower_bound=Decimal("NaN"))
    with pytest.raises(ValueError, match="below upper"):
        solve_yield(terms, Decimal("1000"), CC.SEMI_ANNUAL,
            lower_bound=Decimal("0.1"), upper_bound=Decimal("0.1"))
