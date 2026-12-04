"""Duration tests for zero-coupon, coupon, and negative-yield bonds."""
from datetime import date
from decimal import Decimal, localcontext
import pytest
from hypothesis import given, strategies as st

from bondforge.domain.analytics.duration import calculate_duration
from bondforge.domain.models import BondTerms, BusinessDayConvention, CouponFrequency, DayCountConvention, StubType
from bondforge.domain.pricing.compounding import CompoundingConvention as CC


def terms(**updates: object) -> BondTerms:
    values = dict(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31), maturity_date=date(2026, 1, 31),
        coupon_frequency=CouponFrequency.SEMI_ANNUAL, coupon_rate=Decimal("0.05"), face_value=Decimal("1000"),
        day_count=DayCountConvention.ACT_ACT_ICMA, business_day_convention=BusinessDayConvention.UNADJUSTED, end_of_month=True)
    values.update(updates)
    return BondTerms(**values)


def test_zero_coupon_macaulay_duration_equals_redemption_time() -> None:
    result = calculate_duration(terms(coupon_rate=Decimal(0)), Decimal("0.04"), CC.SEMI_ANNUAL)
    assert result.macaulay_duration == Decimal("2.0")
    with localcontext() as context:
        context.prec = 34
        assert result.modified_duration == result.macaulay_duration / Decimal("1.02")


def test_duration_annual_quarterly_and_monthly_bonds() -> None:
    for frequency in (CouponFrequency.ANNUAL, CouponFrequency.QUARTERLY, CouponFrequency.MONTHLY):
        result = calculate_duration(terms(coupon_frequency=frequency), Decimal("0.04"), CC.SEMI_ANNUAL)
        assert result.macaulay_duration > 0
        assert result.modified_duration > 0


def test_continuous_modified_duration_equals_macaulay() -> None:
    result = calculate_duration(terms(), Decimal("0.03"), CC.CONTINUOUS)
    assert result.modified_duration == result.macaulay_duration


def test_duration_supports_irregular_long_stub_and_negative_yield() -> None:
    stub = terms(issue_date=date(2024, 1, 15), settlement_date=date(2024, 1, 15),
        stub_type=StubType.LONG_FIRST, maturity_date=date(2026, 1, 31))
    result = calculate_duration(stub, Decimal("-0.02"), CC.SEMI_ANNUAL)
    assert result.macaulay_duration > 0


@given(st.decimals(min_value="-0.10", max_value="0.15", places=4, allow_nan=False, allow_infinity=False))
def test_modified_duration_is_nonnegative_for_positive_cash_flows(yield_rate: Decimal) -> None:
    assert calculate_duration(terms(), yield_rate, CC.SEMI_ANNUAL).modified_duration >= 0


@pytest.mark.parametrize("day_count", [DayCountConvention.ACT_ACT_ISDA, DayCountConvention.ACT_365_FIXED,
    DayCountConvention.ACT_360, DayCountConvention.THIRTY_360_US])
def test_duration_uses_selected_day_count_convention(day_count: DayCountConvention) -> None:
    result = calculate_duration(terms(day_count=day_count), Decimal("0.04"), CC.SEMI_ANNUAL)
    assert result.macaulay_duration > 0
    assert result.modified_duration > 0


def test_duration_supports_short_final_stub() -> None:
    short_stub = terms(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31),
        maturity_date=date(2025, 4, 15), stub_type=StubType.SHORT_LAST)
    assert calculate_duration(short_stub, Decimal("0.04"), CC.SEMI_ANNUAL).macaulay_duration > 0

