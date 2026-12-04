from datetime import date
from decimal import Decimal

import pytest

from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.conventions.day_count import year_fraction
from bondforge.domain.conventions.business_day import adjust_business_day
from bondforge.domain.models import BondTerms, BusinessDayConvention, CouponFrequency, DayCountConvention
from bondforge.domain.pricing.bond_pricing import price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention as CC
from bondforge.domain.pricing.errors import NoFutureCashFlowsError
from bondforge.domain.schedule import generate_coupon_schedule

pytestmark = pytest.mark.edge


def terms(**changes):
    values = dict(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31),
        maturity_date=date(2026, 1, 31), coupon_frequency=CouponFrequency.SEMI_ANNUAL,
        coupon_rate=Decimal("0.05"), face_value=Decimal("1000"),
        day_count=DayCountConvention.ACT_ACT_ICMA,
        business_day_convention=BusinessDayConvention.UNADJUSTED, end_of_month=True)
    values.update(changes)
    return BondTerms(**values)


def test_calendar_rejects_no_possible_business_day():
    with pytest.raises(ValueError, match="at least one weekday"):
        HolidayCalendar(weekend_days=frozenset(range(7)))


@pytest.mark.parametrize("day", [date(2023, 2, 28), date(2024, 2, 29), date(2024, 1, 31),
                                  date(2024, 3, 31), date(2024, 12, 31)])
def test_month_end_and_leap_date_30e_isda_are_finite(day):
    end = date(day.year + 1, day.month, min(day.day, 28))
    result = year_fraction(day, end, DayCountConvention.THIRTY_E_360_ISDA,
                           is_maturity_date=end.day == 28 and end.month == 2)
    assert result.is_finite() and result >= 0


def test_one_day_maturity_and_long_maturity_schedules():
    short = terms(issue_date=date(2024, 2, 28), settlement_date=date(2024, 2, 28),
        maturity_date=date(2024, 2, 29), coupon_frequency=CouponFrequency.MONTHLY,
        day_count=DayCountConvention.ACT_365_FIXED, end_of_month=False)
    schedule = generate_coupon_schedule(short)
    assert len(schedule) == 1 and schedule[0].accrual_end == short.maturity_date
    long = terms(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31),
        maturity_date=date(2054, 1, 31), coupon_frequency=CouponFrequency.MONTHLY)
    assert len(generate_coupon_schedule(long)) == 360


@pytest.mark.parametrize("yield_rate", [Decimal(0), Decimal("0.000001"), Decimal("-0.01"), Decimal("10")])
def test_zero_low_negative_and_high_yield_are_finite_when_valid(yield_rate):
    result = price_bond(terms(day_count=DayCountConvention.ACT_365_FIXED), yield_rate, CC.ANNUAL)
    assert result.dirty_price.is_finite() and result.dirty_price > 0


@pytest.mark.parametrize("face", [Decimal("0.01"), Decimal("1000000000000000000")])
def test_smallest_cent_and_large_face_values_remain_finite(face):
    result = price_bond(terms(face_value=face), Decimal("0.05"), CC.SEMI_ANNUAL)
    assert result.dirty_price.is_finite() and result.dirty_price > 0


def test_settlement_before_and_after_coupon_date_and_at_maturity():
    before = terms(settlement_date=date(2024, 7, 30))
    after = terms(settlement_date=date(2024, 8, 1))
    assert price_bond(before, Decimal("0.05"), CC.SEMI_ANNUAL).dirty_price > 0
    assert price_bond(after, Decimal("0.05"), CC.SEMI_ANNUAL).dirty_price > 0
    with pytest.raises(ValueError, match="settlement_date"):
        terms(settlement_date=date(2026, 1, 31))


def test_business_day_adjustment_leaves_accrual_boundary_separate():
    accrual_date = date(2024, 6, 30)  # Sunday
    adjusted = adjust_business_day(accrual_date, BusinessDayConvention.FOLLOWING, HolidayCalendar())
    assert accrual_date == date(2024, 6, 30)
    assert adjusted == date(2024, 7, 1)

