"""Yield-shock scenario tests and Hypothesis properties."""
from datetime import date
from decimal import Decimal
from hypothesis import given, strategies as st

from bondforge.domain.analytics.sensitivity import DEFAULT_SHOCKS_BPS, calculate_sensitivity
from bondforge.domain.models import BondTerms, BusinessDayConvention, CouponFrequency, DayCountConvention
from bondforge.domain.pricing.bond_pricing import price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention as CC


def terms(**updates: object) -> BondTerms:
    values = dict(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31), maturity_date=date(2026, 1, 31),
        coupon_frequency=CouponFrequency.SEMI_ANNUAL, coupon_rate=Decimal("0.05"), face_value=Decimal("1000"),
        day_count=DayCountConvention.ACT_ACT_ICMA, business_day_convention=BusinessDayConvention.UNADJUSTED, end_of_month=True)
    values.update(updates)
    return BondTerms(**values)


def test_default_scenarios_are_ordered_and_zero_shock_reproduces_base() -> None:
    bond, y = terms(), Decimal("0.05")
    result = calculate_sensitivity(bond, y, CC.SEMI_ANNUAL)
    assert tuple(row.yield_shock_bps for row in result.scenarios) == DEFAULT_SHOCKS_BPS
    zero = next(row for row in result.scenarios if row.yield_shock_bps == 0)
    assert zero.dirty_price == result.base_dirty_price
    assert zero.price_change == 0


def test_custom_shocks_are_sorted_and_match_phase3_price_engine() -> None:
    bond, y = terms(), Decimal("0.05")
    result = calculate_sensitivity(bond, y, CC.SEMI_ANNUAL, (Decimal("10"), Decimal("-10"), Decimal(0)))
    assert [row.yield_shock_bps for row in result.scenarios] == [Decimal("-10"), Decimal(0), Decimal("10")]
    for row in result.scenarios:
        expected = price_bond(bond, y + row.yield_shock_bps / Decimal(10000), CC.SEMI_ANNUAL)
        assert row.dirty_price == expected.dirty_price


def test_crossing_yield_floor_is_explicit_invalid_scenario_without_prices() -> None:
    result = calculate_sensitivity(terms(coupon_rate=Decimal(0)), Decimal("-0.9999"), CC.ANNUAL,
        (Decimal("-2"), Decimal(0), Decimal("1")))
    assert result.scenarios[0].status == "invalid_yield"
    assert result.scenarios[0].dirty_price is None
    assert result.scenarios[0].error
    assert result.scenarios[1].status == "valid"


def test_custom_shock_validation_rejects_duplicates_and_nonfinite() -> None:
    import pytest
    with pytest.raises(ValueError, match="duplicates"):
        calculate_sensitivity(terms(), Decimal("0.05"), CC.SEMI_ANNUAL, (Decimal(1), Decimal(1)))
    with pytest.raises(ValueError, match="finite Decimal"):
        calculate_sensitivity(terms(), Decimal("0.05"), CC.SEMI_ANNUAL, (Decimal("NaN"),))


@given(st.decimals(min_value="-0.10", max_value="0.15", places=4, allow_nan=False, allow_infinity=False))
def test_zero_shock_always_matches_phase3_dirty_price(yield_rate: Decimal) -> None:
    bond = terms()
    scenario = calculate_sensitivity(bond, yield_rate, CC.SEMI_ANNUAL, (Decimal(0),)).scenarios[0]
    assert scenario.dirty_price == price_bond(bond, yield_rate, CC.SEMI_ANNUAL).dirty_price
