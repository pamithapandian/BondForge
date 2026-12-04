from datetime import date
from decimal import Decimal, localcontext

import pytest
from hypothesis import given, strategies as st

from bondforge.domain.market_data.models import CurveNode, ZeroCurve
from bondforge.domain.market_data.discount_factors import curve_discount_factor
from bondforge.domain.models import BondTerms, BusinessDayConvention, CouponFrequency, DayCountConvention
from bondforge.domain.pricing.curve_pricing import price_bond_from_curve
from bondforge.domain.pricing.compounding import CompoundingConvention as CC


def make_terms(**changes):
    values = dict(issue_date=date(2024, 1, 1), settlement_date=date(2024, 1, 1),
                  maturity_date=date(2026, 1, 1), coupon_frequency=CouponFrequency.SEMI_ANNUAL,
                  coupon_rate=Decimal("0.05"), face_value=Decimal("1000"),
                  day_count=DayCountConvention.ACT_365_FIXED,
                  business_day_convention=BusinessDayConvention.UNADJUSTED)
    values.update(changes)
    return BondTerms(**values)


def make_curve(**changes):
    values = dict(curve_id="test", currency="USD", valuation_date=date(2024, 1, 1),
                  nodes=tuple(CurveNode(day, Decimal("0.04")) for day in
                              (date(2024, 7, 1), date(2025, 1, 1), date(2025, 7, 1), date(2026, 1, 1))),
                  compounding=CC.CONTINUOUS, day_count=DayCountConvention.ACT_365_FIXED)
    values.update(changes)
    return ZeroCurve(**values)


def test_curve_price_equals_sum_of_settlement_relative_discounted_cashflows():
    result = price_bond_from_curve(make_terms(), make_curve(), "USD")
    with localcontext() as context:
        context.prec = 34
        assert result.dirty_price == sum((item.present_value for item in result.cash_flow_present_values), Decimal(0))
        assert result.dirty_price == result.clean_price + result.accrued_interest
    assert len(result.cash_flow_present_values) == 4


def test_zero_coupon_curve_valuation_only_redeems_principal():
    result = price_bond_from_curve(make_terms(coupon_rate=Decimal(0)), make_curve(), "USD")
    assert all(item.cash_flow_amount == 0 for item in result.cash_flow_present_values[:-1])
    assert result.cash_flow_present_values[-1].cash_flow_amount == Decimal("1000.00")


def test_settlement_after_curve_valuation_uses_discount_factor_ratio_and_excludes_paid_flows():
    terms = make_terms(settlement_date=date(2024, 7, 1))
    result = price_bond_from_curve(terms, make_curve(), "USD")
    assert len(result.cash_flow_present_values) == 3
    assert all(item.payment_date > terms.settlement_date for item in result.cash_flow_present_values)
    first = result.cash_flow_present_values[0]
    curve = make_curve()
    with localcontext() as context:
        context.prec = 34
        assert first.settlement_relative_discount_factor == (
            curve_discount_factor(curve, first.payment_date) / curve_discount_factor(curve, terms.settlement_date))


def test_curve_valuation_date_after_settlement_is_rejected():
    curve = make_curve(valuation_date=date(2024, 2, 1), nodes=tuple(
        CurveNode(day, Decimal("0.04")) for day in (date(2024, 7, 1), date(2025, 1, 1),
            date(2025, 7, 1), date(2026, 1, 1))))
    with pytest.raises(ValueError, match="on or before"):
        price_bond_from_curve(make_terms(), curve, "USD")


def test_curve_currency_and_curve_coverage_are_enforced():
    with pytest.raises(ValueError, match="currency"):
        price_bond_from_curve(make_terms(), make_curve(), "EUR")
    short = make_curve(nodes=(CurveNode(date(2024, 7, 1), Decimal("0.04")),))
    with pytest.raises(ValueError, match="outside the supported"):
        price_bond_from_curve(make_terms(), short, "USD")


@given(st.decimals(min_value="-0.05", max_value="0.20", places=4,
                   allow_nan=False, allow_infinity=False))
def test_curve_price_is_deterministic_and_equals_discounted_future_cashflows(rate):
    curve = make_curve(nodes=tuple(CurveNode(day, rate) for day in
        (date(2024, 7, 1), date(2025, 1, 1), date(2025, 7, 1), date(2026, 1, 1))))
    first = price_bond_from_curve(make_terms(), curve, "USD")
    second = price_bond_from_curve(make_terms(), curve, "USD")
    with localcontext() as context:
        context.prec = 34
        total = sum((item.present_value for item in first.cash_flow_present_values), Decimal(0))
    assert first.dirty_price == total == second.dirty_price

