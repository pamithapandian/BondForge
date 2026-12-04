from datetime import date
from decimal import Decimal
from hypothesis import given, strategies as st

from bondforge.domain.cashflows import generate_cash_flows, round_currency
from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.models import BondTerms, BusinessDayConvention as BDC, CouponFrequency, DayCountConvention as DC


def _terms(**updates: object) -> BondTerms:
    values = dict(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31), maturity_date=date(2025, 1, 31),
        coupon_frequency=CouponFrequency.SEMI_ANNUAL, coupon_rate=Decimal("0.05"), face_value=Decimal("1000"),
        day_count=DC.ACT_ACT_ICMA, business_day_convention=BDC.UNADJUSTED, end_of_month=True)
    values.update(updates)
    return BondTerms(**values)


def test_cash_flows_coupon_and_final_principal() -> None:
    flows = generate_cash_flows(_terms())
    assert [flow.coupon_amount for flow in flows] == [Decimal("25.00"), Decimal("25.00")]
    assert flows[-1].principal_redemption_amount == Decimal("1000.00")
    assert flows[-1].total_cash_flow == Decimal("1025.00")


def test_coupon_payment_date_adjusted_but_accrual_dates_not_adjusted() -> None:
    terms = _terms(maturity_date=date(2025, 2, 1), business_day_convention=BDC.FOLLOWING)
    flows = generate_cash_flows(terms, HolidayCalendar())
    assert flows[-1].accrual_end_date == date(2025, 2, 1)
    assert flows[-1].payment_date == date(2025, 2, 3)


def test_currency_rounding_is_half_up() -> None:
    assert round_currency(Decimal("1.005")) == Decimal("1.01")
    assert round_currency(Decimal("1.004")) == Decimal("1.00")


@given(st.decimals(min_value="0", max_value="1000000", allow_nan=False, allow_infinity=False, places=3))
def test_cash_amounts_are_cent_rounded(face: Decimal) -> None:
    if face == 0:
        return
    terms = _terms(face_value=face)
    for flow in generate_cash_flows(terms):
        assert flow.coupon_amount == flow.coupon_amount.quantize(Decimal("0.01"))


def test_cash_flow_payment_dates_remain_chronological_after_adjustment() -> None:
    terms = _terms(issue_date=date(2024, 1, 1), maturity_date=date(2025, 1, 1),
        coupon_frequency=CouponFrequency.QUARTERLY, business_day_convention=BDC.MODIFIED_FOLLOWING)
    flows = generate_cash_flows(terms, HolidayCalendar(holidays=frozenset({date(2024, 4, 1), date(2024, 7, 1)})))
    assert all(flows[i].payment_date < flows[i + 1].payment_date for i in range(len(flows) - 1))
