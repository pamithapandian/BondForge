from datetime import date
from decimal import Decimal
import pytest
from hypothesis import given, strategies as st

from bondforge.domain.models import BondTerms, BusinessDayConvention as BDC, CouponFrequency, DayCountConvention as DC, StubType
from bondforge.domain.schedule import generate_coupon_schedule


def terms(**overrides: object) -> BondTerms:
    values = dict(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31), maturity_date=date(2025, 1, 31),
        coupon_frequency=CouponFrequency.SEMI_ANNUAL, coupon_rate=Decimal("0.05"), face_value=Decimal("1000"),
        day_count=DC.ACT_ACT_ICMA, business_day_convention=BDC.UNADJUSTED, end_of_month=True)
    values.update(overrides)
    return BondTerms(**values)


def test_regular_semiannual_eom_schedule() -> None:
    schedule = generate_coupon_schedule(terms())
    assert [(p.accrual_start, p.accrual_end) for p in schedule] == [
        (date(2024, 1, 31), date(2024, 7, 31)), (date(2024, 7, 31), date(2025, 1, 31))]


def test_short_first_stub_and_custom_first_coupon_date() -> None:
    schedule = generate_coupon_schedule(terms(issue_date=date(2024, 1, 15), first_coupon_date=date(2024, 4, 30), end_of_month=False))
    assert schedule[0].accrual_start == date(2024, 1, 15)
    assert schedule[0].accrual_end == date(2024, 4, 30)
    assert schedule[0].reference_period_start == date(2023, 10, 30)


def test_long_first_stub_merges_initial_short_period() -> None:
    schedule = generate_coupon_schedule(terms(issue_date=date(2024, 1, 15), stub_type=StubType.LONG_FIRST))
    assert schedule[0].accrual_start == date(2024, 1, 15)
    assert schedule[0].accrual_end == date(2024, 7, 31)
    assert len(schedule) == 2


def test_short_and_long_final_stubs_and_custom_last_coupon_date() -> None:
    short = generate_coupon_schedule(terms(maturity_date=date(2025, 3, 15), last_coupon_date=date(2024, 7, 31)))
    long = generate_coupon_schedule(terms(maturity_date=date(2025, 3, 15), last_coupon_date=date(2024, 7, 31), stub_type=StubType.LONG_LAST))
    assert short[-1].accrual_start == date(2024, 7, 31)
    assert short[-1].accrual_end == date(2025, 3, 15)
    assert len(long) <= len(short)


def test_first_and_last_custom_coupon_dates_are_explicit_boundaries() -> None:
    schedule = generate_coupon_schedule(terms(first_coupon_date=date(2024, 4, 30), last_coupon_date=date(2024, 10, 31)))
    boundaries = {p.accrual_end for p in schedule}
    assert date(2024, 4, 30) in boundaries and date(2024, 10, 31) in boundaries


def test_invalid_dates_rejected() -> None:
    with pytest.raises(ValueError, match="issue_date"):
        terms(issue_date=date(2025, 2, 1))
    with pytest.raises(ValueError, match="coupon_rate"):
        terms(coupon_rate=Decimal("-0.01"))
    with pytest.raises(ValueError, match="face_value"):
        terms(face_value=Decimal("0"))
    with pytest.raises(ValueError, match="first_coupon_date"):
        terms(first_coupon_date=date(2025, 1, 31))

@pytest.mark.parametrize("frequency, expected_periods", [
    (CouponFrequency.ANNUAL, 1),
    (CouponFrequency.SEMI_ANNUAL, 2),
    (CouponFrequency.QUARTERLY, 4),
    (CouponFrequency.MONTHLY, 12),
])
def test_supported_regular_coupon_frequencies(frequency: CouponFrequency, expected_periods: int) -> None:
    annual_terms = terms(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31),
        maturity_date=date(2025, 1, 31), coupon_frequency=frequency)
    schedule = generate_coupon_schedule(annual_terms)
    assert len(schedule) == expected_periods
    assert all(left.accrual_end == right.accrual_start for left, right in zip(schedule, schedule[1:]))


def test_short_and_long_final_stub_period_counts() -> None:
    base = dict(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31), maturity_date=date(2025, 4, 15), end_of_month=True)
    short = generate_coupon_schedule(terms(**base, stub_type=StubType.SHORT_LAST))
    long = generate_coupon_schedule(terms(**base, stub_type=StubType.LONG_LAST))
    assert len(short) == 3
    assert short[-1].accrual_start == date(2025, 1, 31)
    assert len(long) == 2
    assert long[-1].accrual_start == date(2024, 7, 31)
    assert long[-1].accrual_end == date(2025, 4, 15)

@given(st.dates(min_value=date(1990, 1, 1), max_value=date(2090, 1, 1)))
def test_schedule_periods_are_chronological_for_varied_issue_dates(issue: date) -> None:
    maturity = date(issue.year + 4, issue.month, issue.day)
    values = dict(issue_date=issue, settlement_date=issue, maturity_date=maturity,
        coupon_frequency=CouponFrequency.QUARTERLY, coupon_rate=Decimal("0.03"), face_value=Decimal("100"),
        day_count=DC.ACT_ACT_ICMA, business_day_convention=BDC.UNADJUSTED)
    periods = generate_coupon_schedule(BondTerms(**values))
    assert periods[0].accrual_start == issue
    assert periods[-1].accrual_end == maturity
    assert all(period.accrual_start < period.accrual_end for period in periods)
    assert all(periods[i].accrual_end == periods[i + 1].accrual_start for i in range(len(periods) - 1))




def test_invalid_settlement_and_enum_inputs_are_rejected() -> None:
    with pytest.raises(ValueError, match="settlement_date"):
        terms(settlement_date=date(2025, 1, 31))
    with pytest.raises(ValueError, match="coupon_frequency"):
        terms(coupon_frequency=3)
    with pytest.raises(ValueError, match="day_count"):
        terms(day_count="ACT/360")
    with pytest.raises(ValueError, match="business_day_convention"):
        terms(business_day_convention="following")


def test_non_eom_roll_recovers_anchor_day_after_short_month() -> None:
    schedule = generate_coupon_schedule(terms(issue_date=date(2024, 8, 29), settlement_date=date(2024, 8, 29),
        maturity_date=date(2025, 8, 29), end_of_month=False))
    assert [(period.accrual_start, period.accrual_end) for period in schedule] == [
        (date(2024, 8, 29), date(2025, 2, 28)),
        (date(2025, 2, 28), date(2025, 8, 29)),
    ]
    assert all(period.reference_period_end == period.accrual_end for period in schedule)
