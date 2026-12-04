"""Present-value engine coverage across nominal and continuous compounding."""
from datetime import date
from decimal import Decimal, localcontext
import pytest

from bondforge.domain.models import BondTerms, BusinessDayConvention, CouponFrequency, DayCountConvention
from bondforge.domain.pricing.compounding import CompoundingConvention as CC, discount_factor
from bondforge.domain.pricing.errors import NoFutureCashFlowsError
from bondforge.domain.pricing.present_value import calculate_present_values, present_value


def terms(**changes: object) -> BondTerms:
    values = dict(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31), maturity_date=date(2026, 1, 31),
        coupon_frequency=CouponFrequency.SEMI_ANNUAL, coupon_rate=Decimal("0.05"), face_value=Decimal("1000"),
        day_count=DayCountConvention.ACT_ACT_ICMA, business_day_convention=BusinessDayConvention.UNADJUSTED, end_of_month=True)
    values.update(changes)
    return BondTerms(**values)


def test_zero_yield_equals_sum_of_all_future_cash_flows() -> None:
    cashflows = calculate_present_values(terms(), Decimal(0), CC.SEMI_ANNUAL)
    assert sum((item.present_value for item in cashflows), Decimal(0)) == Decimal("1100.00")
    assert all(item.discount_factor == Decimal(1) for item in cashflows)


def test_coupon_rate_yield_and_semiannual_compounding_price_at_par() -> None:
    assert present_value(terms(), Decimal("0.05"), CC.SEMI_ANNUAL) == Decimal("1000.000000000000000000000000000000")


def test_settlement_excludes_cash_flows_paid_on_settlement() -> None:
    outstanding = calculate_present_values(terms(settlement_date=date(2024, 7, 31)), Decimal(0), CC.SEMI_ANNUAL)
    assert len(outstanding) == 3
    assert outstanding[0].payment_date == date(2025, 1, 31)


def test_settlement_after_all_remaining_payments_is_rejected() -> None:
    adjusted = terms(maturity_date=date(2025, 2, 1), settlement_date=date(2025, 1, 31),
        coupon_frequency=CouponFrequency.ANNUAL, business_day_convention=BusinessDayConvention.PRECEDING)
    with pytest.raises(NoFutureCashFlowsError):
        calculate_present_values(adjusted, Decimal("0.04"), CC.ANNUAL)


@pytest.mark.parametrize("convention, periods", [(CC.ANNUAL, 1), (CC.SEMI_ANNUAL, 2), (CC.QUARTERLY, 4), (CC.MONTHLY, 12)])
def test_periodic_discount_factors(convention: CC, periods: int) -> None:
    with localcontext() as context:
        context.prec = 34
        expected = Decimal(1) / (Decimal(1) + Decimal("0.12") / periods) ** periods
        assert discount_factor(Decimal("0.12"), Decimal(1), convention) == expected


def test_continuous_discounting_and_valid_negative_yield() -> None:
    with localcontext() as context:
        context.prec = 34
        assert discount_factor(Decimal(0), Decimal(2), CC.CONTINUOUS) == Decimal(1)
        assert discount_factor(Decimal("0.12"), Decimal(1), CC.CONTINUOUS) == (-Decimal("0.12")).exp()
    assert discount_factor(Decimal("-0.02"), Decimal(1), CC.SEMI_ANNUAL) > 1


def test_invalid_periodic_yield_is_rejected() -> None:
    with pytest.raises(ValueError, match="greater than"):
        discount_factor(Decimal("-2"), Decimal(1), CC.SEMI_ANNUAL)

@pytest.mark.parametrize("frequency, compounding", [
    (CouponFrequency.ANNUAL, CC.ANNUAL),
    (CouponFrequency.SEMI_ANNUAL, CC.SEMI_ANNUAL),
    (CouponFrequency.QUARTERLY, CC.QUARTERLY),
    (CouponFrequency.MONTHLY, CC.MONTHLY),
])
def test_coupon_frequency_supported_for_positive_value(frequency: CouponFrequency, compounding: CC) -> None:
    bond_terms = terms(issue_date=date(2024, 1, 1), settlement_date=date(2024, 1, 1),
        maturity_date=date(2025, 1, 1), coupon_frequency=frequency, end_of_month=False)
    result = calculate_present_values(bond_terms, Decimal("0.04"), compounding)
    assert len(result) == frequency.value
    assert all(item.present_value > 0 for item in result)


def test_invalid_compounding_type_and_underflow_are_errors() -> None:
    with pytest.raises(ValueError, match="CompoundingConvention"):
        discount_factor(Decimal("0.05"), Decimal(1), "semiannual")
    with pytest.raises(ValueError, match="underflowed"):
        discount_factor(Decimal("10"), Decimal("1000000"), CC.ANNUAL)




def test_time_factor_uses_bond_day_count_basis() -> None:
    fixed_365 = terms(maturity_date=date(2025, 1, 31), coupon_frequency=CouponFrequency.ANNUAL,
        day_count=DayCountConvention.ACT_365_FIXED, end_of_month=True)
    act_360 = terms(maturity_date=date(2025, 1, 31), coupon_frequency=CouponFrequency.ANNUAL,
        day_count=DayCountConvention.ACT_360, end_of_month=True)
    fixed_result = calculate_present_values(fixed_365, Decimal("0.05"), CC.ANNUAL)
    act_result = calculate_present_values(act_360, Decimal("0.05"), CC.ANNUAL)
    assert fixed_result[-1].time_years == Decimal("1.002739726027397260273972602739726")
    assert act_result[-1].time_years == Decimal("1.016666666666666666666666666666667")


