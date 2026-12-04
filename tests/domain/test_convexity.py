"""Convexity tests include analytical-versus-finite-difference checks."""
from datetime import date
from decimal import Decimal, localcontext

from bondforge.domain.analytics.convexity import calculate_convexity
from bondforge.domain.models import BondTerms, BusinessDayConvention, CouponFrequency, DayCountConvention
from bondforge.domain.pricing.bond_pricing import price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention as CC


def terms(**updates: object) -> BondTerms:
    values = dict(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31), maturity_date=date(2026, 1, 31),
        coupon_frequency=CouponFrequency.SEMI_ANNUAL, coupon_rate=Decimal("0.05"), face_value=Decimal("1000"),
        day_count=DayCountConvention.ACT_ACT_ICMA, business_day_convention=BusinessDayConvention.UNADJUSTED, end_of_month=True)
    values.update(updates)
    return BondTerms(**values)


def test_zero_coupon_convexity_matches_discount_factor_derivative() -> None:
    t = Decimal("2")
    yield_rate = Decimal("0.04")
    periodic = calculate_convexity(terms(coupon_rate=Decimal(0)), yield_rate, CC.SEMI_ANNUAL)
    with localcontext() as context:
        context.prec = 34
        expected_periodic = (t * t + t / Decimal(2)) / (Decimal("1.02") ** 2)
        assert periodic.convexity == expected_periodic
    continuous = calculate_convexity(terms(coupon_rate=Decimal(0)), yield_rate, CC.CONTINUOUS)
    assert abs(continuous.convexity - t * t) < Decimal("1e-32")


def test_convexity_at_zero_and_negative_yields() -> None:
    assert calculate_convexity(terms(), Decimal(0), CC.ANNUAL).convexity > 0
    assert calculate_convexity(terms(), Decimal("-0.02"), CC.SEMI_ANNUAL).convexity > 0
    assert calculate_convexity(terms(), Decimal("0.05"), CC.CONTINUOUS).convexity > 0


def test_analytical_convexity_matches_finite_difference() -> None:
    bond = terms()
    y, bump = Decimal("0.05"), Decimal("0.001")
    center = price_bond(bond, y, CC.SEMI_ANNUAL).dirty_price
    up = price_bond(bond, y + bump, CC.SEMI_ANNUAL).dirty_price
    down = price_bond(bond, y - bump, CC.SEMI_ANNUAL).dirty_price
    with localcontext() as context:
        context.prec = 34
        finite_difference = (up - Decimal(2) * center + down) / (center * bump * bump)
    analytical = calculate_convexity(bond, y, CC.SEMI_ANNUAL).convexity
    assert abs(finite_difference - analytical) < Decimal("0.00001")





def test_convexity_supports_irregular_stub_timing() -> None:
    stub = terms(issue_date=date(2024, 1, 15), settlement_date=date(2024, 1, 15),
        maturity_date=date(2026, 1, 31), stub_type=__import__("bondforge.domain.models", fromlist=["StubType"]).StubType.LONG_FIRST)
    result = calculate_convexity(stub, Decimal("0.04"), CC.SEMI_ANNUAL)
    assert result.convexity > 0
