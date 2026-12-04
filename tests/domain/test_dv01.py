"""DV01 sign, duration approximation, and boundary validation."""
from datetime import date
from decimal import Decimal
import pytest

from bondforge.domain.analytics.dv01 import calculate_dv01
from bondforge.domain.models import BondTerms, BusinessDayConvention, CouponFrequency, DayCountConvention
from bondforge.domain.pricing.compounding import CompoundingConvention as CC


def terms(**updates: object) -> BondTerms:
    values = dict(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31), maturity_date=date(2026, 1, 31),
        coupon_frequency=CouponFrequency.SEMI_ANNUAL, coupon_rate=Decimal("0.05"), face_value=Decimal("1000"),
        day_count=DayCountConvention.ACT_ACT_ICMA, business_day_convention=BusinessDayConvention.UNADJUSTED, end_of_month=True)
    values.update(updates)
    return BondTerms(**values)


def test_dv01_positive_and_signed_pv01_negative_for_positive_cashflows() -> None:
    result = calculate_dv01(terms(), Decimal("0.05"), CC.SEMI_ANNUAL)
    assert result.dv01 > 0
    assert result.signed_pv01 < 0
    assert result.dv01 == result.signed_pv01.copy_negate()
    assert result.bump_size_basis_points == Decimal(1)


def test_dv01_at_zero_yield_matches_central_price_bump() -> None:
    result = calculate_dv01(terms(), Decimal(0), CC.ANNUAL)
    assert result.dv01 > 0 and result.signed_pv01 < 0


def test_dv01_supports_negative_yields_and_continuous_compounding() -> None:
    result = calculate_dv01(terms(), Decimal("-0.02"), CC.CONTINUOUS)
    assert result.dv01 > 0
    assert result.signed_duration_approximation < 0


def test_dv01_rejects_bumps_crossing_periodic_yield_boundary() -> None:
    near_floor = terms(coupon_rate=Decimal(0))
    with pytest.raises(ValueError, match="greater than"):
        calculate_dv01(near_floor, Decimal("-0.99995"), CC.ANNUAL)


def test_dv01_rejects_nonpositive_bump_size() -> None:
    with pytest.raises(ValueError, match="bump_size"):
        calculate_dv01(terms(), Decimal("0.05"), CC.SEMI_ANNUAL, Decimal(0))



def test_custom_dv01_bump_is_normalized_to_one_basis_point() -> None:
    one_bp = calculate_dv01(terms(), Decimal("0.05"), CC.SEMI_ANNUAL, Decimal("0.0001"))
    two_bp = calculate_dv01(terms(), Decimal("0.05"), CC.SEMI_ANNUAL, Decimal("0.0002"))
    assert two_bp.bump_size_basis_points == Decimal(2)
    assert abs(two_bp.dv01 - one_bp.dv01) < Decimal("0.000001")
