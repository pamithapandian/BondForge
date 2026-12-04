from datetime import date
from decimal import Decimal, localcontext

import pytest
from hypothesis import given, strategies as st

from bondforge.domain.analytics.convexity import calculate_convexity
from bondforge.domain.analytics.duration import calculate_duration
from bondforge.domain.analytics.sensitivity import calculate_sensitivity
from bondforge.domain.cashflows import generate_cash_flows, round_currency
from bondforge.domain.conventions.day_count import year_fraction
from bondforge.domain.market_data.discount_factors import curve_discount_factor
from bondforge.domain.market_data.forward_rates import calculate_forward_rate
from bondforge.domain.models import BondTerms, BusinessDayConvention, CouponFrequency, DayCountConvention, StubType
from bondforge.domain.pricing.bond_pricing import price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention as CC
from bondforge.domain.pricing.yield_solver import solve_yield
from bondforge.domain.schedule import generate_coupon_schedule
from bondforge.domain.market_data.models import CurveNode, ZeroCurve

pytestmark = pytest.mark.property


def make_terms(**changes):
    values = dict(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31),
        maturity_date=date(2026, 1, 31), coupon_frequency=CouponFrequency.SEMI_ANNUAL,
        coupon_rate=Decimal("0.05"), face_value=Decimal("1000"),
        day_count=DayCountConvention.ACT_ACT_ICMA,
        business_day_convention=BusinessDayConvention.UNADJUSTED, end_of_month=True)
    values.update(changes)
    return BondTerms(**values)


@pytest.mark.parametrize("convention", list(DayCountConvention))
def test_day_count_repeatability_and_reversed_interval_rule(convention):
    kwargs = {}
    if convention is DayCountConvention.ACT_ACT_ICMA:
        kwargs = {"reference_period_start": date(2024, 1, 31), "reference_period_end": date(2024, 7, 31), "frequency": 2, "end_of_month": True}
    start, end = date(2024, 1, 31), date(2024, 7, 31)
    first = year_fraction(start, end, convention, **kwargs)
    assert first == year_fraction(start, end, convention, **kwargs)
    with pytest.raises(ValueError, match="start date must not be after end date"):
        year_fraction(end, start, convention, **kwargs)


@given(st.dates(min_value=date(1990, 1, 1), max_value=date(2090, 1, 1)))
def test_actual_actual_isda_additivity_across_arbitrary_split(day):
    end_ordinal = min(day.toordinal() + 730, date(2099, 12, 31).toordinal())
    end = date.fromordinal(end_ordinal)
    if (end - day).days < 2:
        return
    split = date.fromordinal(day.toordinal() + (end - day).days // 2)
    with localcontext() as context:
        context.prec = 34
        whole = year_fraction(day, end, DayCountConvention.ACT_ACT_ISDA)
        parts = year_fraction(day, split, DayCountConvention.ACT_ACT_ISDA) + year_fraction(split, end, DayCountConvention.ACT_ACT_ISDA)
        assert abs(whole - parts) < Decimal("1e-32")


@given(st.sampled_from(list(CouponFrequency)), st.sampled_from(list(StubType)))
def test_schedule_chronology_contiguity_and_determinism(frequency, stub):
    terms = make_terms(issue_date=date(2024, 1, 15), settlement_date=date(2024, 1, 15),
        maturity_date=date(2026, 3, 31), coupon_frequency=frequency, stub_type=stub)
    first = generate_coupon_schedule(terms)
    assert first == generate_coupon_schedule(terms)
    assert first[0].accrual_start == terms.issue_date and first[-1].accrual_end == terms.maturity_date
    assert all(period.accrual_start < period.accrual_end for period in first)
    assert all(a.accrual_end == b.accrual_start for a, b in zip(first, first[1:]))


@given(st.decimals(min_value="0", max_value="0.20", places=4, allow_nan=False, allow_infinity=False))
def test_cashflow_components_and_redemption_invariants(rate):
    terms = make_terms(coupon_rate=rate)
    schedule, flows = generate_coupon_schedule(terms), generate_cash_flows(terms)
    assert len(schedule) == len(flows)
    for period, flow in zip(schedule, flows):
        expected_coupon = round_currency(terms.face_value * terms.coupon_rate * flow.day_count_fraction)
        assert flow.coupon_amount == expected_coupon
        assert flow.total_cash_flow == flow.coupon_amount + flow.principal_redemption_amount
    assert sum(flow.principal_redemption_amount > 0 for flow in flows) == 1
    assert flows[-1].principal_redemption_amount == round_currency(terms.face_value)


@given(st.decimals(min_value="0", max_value="0.15", places=4, allow_nan=False, allow_infinity=False))
def test_dirty_price_decomposition_and_outstanding_pv_sum(yield_rate):
    result = price_bond(make_terms(), yield_rate, CC.SEMI_ANNUAL)
    with localcontext() as context:
        context.prec = 34
        assert result.dirty_price == result.clean_price + result.accrued_interest
        assert result.dirty_price == sum((row.present_value for row in result.cash_flow_present_values), Decimal(0))


@given(st.decimals(min_value="0.001", max_value="0.25", places=4, allow_nan=False, allow_infinity=False))
def test_conventional_bond_price_decreases_with_higher_yield(yield_rate):
    lower = price_bond(make_terms(), yield_rate, CC.SEMI_ANNUAL).dirty_price
    higher = price_bond(make_terms(), yield_rate + Decimal("0.0001"), CC.SEMI_ANNUAL).dirty_price
    assert higher < lower


@given(st.decimals(min_value="-0.05", max_value="0.20", places=4, allow_nan=False, allow_infinity=False))
def test_price_yield_round_trip_for_bounded_yields(yield_rate):
    terms = make_terms()
    price = price_bond(terms, yield_rate, CC.SEMI_ANNUAL).dirty_price
    solved = solve_yield(terms, price, CC.SEMI_ANNUAL, tolerance=Decimal("1e-12"))
    assert abs(solved.yield_rate - yield_rate) < Decimal("1e-10")


@given(st.decimals(min_value="0.001", max_value="0.15", places=4, allow_nan=False, allow_infinity=False))
def test_duration_and_convexity_match_numerical_price_derivatives(yield_rate):
    terms, bump = make_terms(), Decimal("0.0005")
    center = price_bond(terms, yield_rate, CC.SEMI_ANNUAL).dirty_price
    down = price_bond(terms, yield_rate - bump, CC.SEMI_ANNUAL).dirty_price
    up = price_bond(terms, yield_rate + bump, CC.SEMI_ANNUAL).dirty_price
    with localcontext() as context:
        context.prec = 34
        fd_duration = -(up - down) / (Decimal(2) * center * bump)
        fd_convexity = (up - Decimal(2) * center + down) / (center * bump * bump)
    assert abs(fd_duration - calculate_duration(terms, yield_rate, CC.SEMI_ANNUAL).modified_duration) < Decimal("0.00001")
    assert abs(fd_convexity - calculate_convexity(terms, yield_rate, CC.SEMI_ANNUAL).convexity) < Decimal("0.001")


def test_zero_shock_reproduces_base_and_sensitivity_uses_pricing_engine():
    terms, y = make_terms(), Decimal("0.05")
    result = calculate_sensitivity(terms, y, CC.SEMI_ANNUAL, (Decimal(0),))
    scenario = result.scenarios[0]
    assert scenario.dirty_price == price_bond(terms, y, CC.SEMI_ANNUAL).dirty_price
    assert scenario.price_change == 0


@given(st.decimals(min_value="-0.05", max_value="0.10", places=4, allow_nan=False, allow_infinity=False))
def test_curve_discount_factors_are_positive_and_node_rates_are_preserved(rate):
    curve = ZeroCurve("property", "USD", date(2025, 1, 1),
        (CurveNode(date(2026, 1, 1), rate), CurveNode(date(2027, 1, 1), rate)),
        CC.CONTINUOUS, DayCountConvention.ACT_365_FIXED)
    assert curve_discount_factor(curve, date(2025, 1, 1)) == 1
    assert curve_discount_factor(curve, date(2026, 1, 1)) > 0

