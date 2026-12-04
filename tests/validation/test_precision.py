from decimal import Decimal, localcontext

import pytest

from bondforge.domain.cashflows import round_currency
from bondforge.domain.pricing.compounding import CompoundingConvention as CC, discount_factor

pytestmark = pytest.mark.edge


def test_currency_rounding_is_separate_half_up_from_calculation_precision():
    assert round_currency(Decimal("1.005")) == Decimal("1.01")
    assert round_currency(Decimal("1.004")) == Decimal("1.00")
    with localcontext() as context:
        context.prec = 34
        unrounded = Decimal("1.005") * Decimal("1")
        assert unrounded != round_currency(unrounded)


@pytest.mark.parametrize("convention,rate,expected", [
    (CC.ANNUAL, Decimal("0.05"), "periodic"),
    (CC.CONTINUOUS, Decimal("0.05"), "continuous"),
])
def test_fractional_time_discount_factor_uses_decimal_math(convention, rate, expected):
    with localcontext() as context:
        context.prec = 34
        actual = discount_factor(rate, Decimal("0.75"), convention)
        reference = (Decimal(1) + rate) ** Decimal("-0.75") if expected == "periodic" else (-rate * Decimal("0.75")).exp()
        assert abs(actual - reference) < Decimal("1e-32")


def test_large_and_underflowing_discount_factors_fail_explicitly():
    with pytest.raises(ValueError, match="invalid discount factor"):
        discount_factor(Decimal("-0.999999"), Decimal("1000000"), CC.ANNUAL)
    with pytest.raises(ValueError, match="underflowed"):
        discount_factor(Decimal("3000000"), Decimal(1), CC.CONTINUOUS)
