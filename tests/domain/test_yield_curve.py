from datetime import date
from decimal import Decimal, localcontext

import pytest
from hypothesis import given, strategies as st

from bondforge.domain.market_data.discount_factors import curve_discount_factor
from bondforge.domain.market_data.forward_rates import ForwardCompounding, calculate_forward_rate
from bondforge.domain.market_data.interpolation import interpolate_zero_rate
from bondforge.domain.market_data.models import CurveNode, InterpolationMethod, ZeroCurve
from bondforge.domain.market_data.yield_curve import curve_analytics, curve_point
from bondforge.domain.models import DayCountConvention
from bondforge.domain.pricing.compounding import CompoundingConvention as CC


VAL = date(2025, 1, 1)


def make_curve(rates=("0.02", "0.04"), method=InterpolationMethod.LINEAR_ZERO, compounding=CC.CONTINUOUS):
    return ZeroCurve("test", "USD", VAL,
        (CurveNode(date(2026, 1, 1), Decimal(rates[0])), CurveNode(date(2027, 1, 1), Decimal(rates[1]))),
        compounding, DayCountConvention.ACT_365_FIXED, method)


def test_exact_node_lookup_and_time_zero_discount_factor():
    curve = make_curve()
    assert interpolate_zero_rate(curve, date(2026, 1, 1)) == Decimal("0.02")
    assert curve_discount_factor(curve, VAL) == Decimal(1)
    assert curve_point(curve, VAL).zero_rate is None


def test_linear_zero_rate_interpolation():
    curve = make_curve()
    rate = interpolate_zero_rate(curve, date(2026, 7, 2))
    assert Decimal("0.029") < rate < Decimal("0.031")


def test_log_discount_factor_interpolation_is_linear_in_log_space():
    curve = make_curve(method=InterpolationMethod.LINEAR_LOG_DISCOUNT_FACTOR)
    query = date(2026, 7, 2)
    left, right = curve_discount_factor(curve, date(2026, 1, 1)), curve_discount_factor(curve, date(2027, 1, 1))
    middle = curve_discount_factor(curve, query)
    with localcontext() as context:
        context.prec = 34
        w = curve.time_to(query) - curve.time_to(date(2026, 1, 1))
        w /= curve.time_to(date(2027, 1, 1)) - curve.time_to(date(2026, 1, 1))
        assert abs(middle.ln() - (left.ln() + w * (right.ln() - left.ln()))) < Decimal("1e-32")


@pytest.mark.parametrize("query", [date(2025, 12, 31), date(2027, 1, 2)])
def test_curve_rejects_extrapolation(query):
    with pytest.raises(ValueError, match="outside the supported"):
        curve_discount_factor(make_curve(), query)


def test_negative_rates_still_produce_positive_discount_factors():
    curve = make_curve(("-0.01", "-0.005"))
    assert curve_discount_factor(curve, date(2026, 1, 1)) > 1


@pytest.mark.parametrize("rate, expected_relation", [("0.04", "less"), ("0", "equal"), ("-0.01", "greater")])
@pytest.mark.parametrize("compounding", [CC.CONTINUOUS, CC.SEMI_ANNUAL])
def test_discount_factors_for_positive_zero_and_negative_rates(rate, expected_relation, compounding):
    curve = make_curve((rate, rate), compounding=compounding)
    factor = curve_discount_factor(curve, date(2026, 1, 1))
    if expected_relation == "less":
        assert 0 < factor < 1
    elif expected_relation == "greater":
        assert factor > 1
    else:
        assert factor == 1


def test_continuous_forward_rate_reconstructs_discount_factor_ratio():
    curve = make_curve()
    result = calculate_forward_rate(curve, date(2026, 1, 1), date(2027, 1, 1))
    reconstructed = (-result.forward_rate * result.accrual_fraction).exp()
    assert abs(reconstructed - result.end_discount_factor / result.start_discount_factor) < Decimal("1e-32")


def test_simple_forward_rate_reconstructs_discount_factor_ratio():
    curve = make_curve(("0.02", "0.04"), compounding=CC.ANNUAL)
    result = calculate_forward_rate(curve, date(2026, 1, 1), date(2027, 1, 1), ForwardCompounding.SIMPLE)
    with localcontext() as context:
        context.prec = 34
        reconstructed = Decimal(1) / (Decimal(1) + result.forward_rate * result.accrual_fraction)
        assert abs(reconstructed - result.end_discount_factor / result.start_discount_factor) < Decimal("1e-32")


def test_forward_rejects_reversed_interval():
    with pytest.raises(ValueError, match="start_date < end_date"):
        calculate_forward_rate(make_curve(), date(2026, 2, 1), date(2026, 1, 1))


def test_flat_curve_has_zero_forward_and_inverted_curve_can_have_negative_forward():
    flat = make_curve(("0.03", "0.03"))
    forward = calculate_forward_rate(flat, date(2026, 1, 1), date(2027, 1, 1))
    assert abs(forward.forward_rate - Decimal("0.03")) < Decimal("1e-30")
    inverted = make_curve(("0.04", "0.01"))
    assert calculate_forward_rate(inverted, date(2026, 1, 1), date(2027, 1, 1)).forward_rate < 0


def test_curve_analytics_contains_node_slope_and_visualization_data():
    rows = curve_analytics(make_curve())
    assert rows[0].slope_from_previous is None
    assert rows[1].slope_from_previous > 0
    assert rows[1].continuous_forward_from_previous is not None
    assert rows[1].discount_factor > 0


@given(st.decimals(min_value="-0.5", max_value="1", places=5, allow_nan=False, allow_infinity=False))
def test_discount_factor_is_positive_for_supported_finite_continuous_rates(rate):
    curve = make_curve((str(rate), str(rate)))
    assert curve_discount_factor(curve, date(2026, 1, 1)) > 0


@given(st.decimals(min_value="-0.5", max_value="1", places=5, allow_nan=False, allow_infinity=False))
def test_identical_curve_inputs_are_deterministic(rate):
    first = make_curve((str(rate), str(rate)))
    second = make_curve((str(rate), str(rate)))
    assert curve_discount_factor(first, date(2026, 1, 1)) == curve_discount_factor(second, date(2026, 1, 1))
