from datetime import date
from bondforge.domain.conventions.business_day import adjust_business_day
from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.models import BusinessDayConvention as BDC

CAL = HolidayCalendar(holidays=frozenset({date(2024, 1, 1)}))


def test_following_and_preceding_with_configured_holiday() -> None:
    day = date(2024, 1, 1)
    assert adjust_business_day(day, BDC.FOLLOWING, CAL) == date(2024, 1, 2)
    assert adjust_business_day(day, BDC.PRECEDING, CAL) == date(2023, 12, 29)


def test_modified_following_stays_in_month() -> None:
    assert adjust_business_day(date(2024, 8, 31), BDC.MODIFIED_FOLLOWING, HolidayCalendar()) == date(2024, 8, 30)


def test_modified_preceding_stays_in_month() -> None:
    assert adjust_business_day(date(2024, 6, 1), BDC.MODIFIED_PRECEDING, HolidayCalendar()) == date(2024, 6, 3)


def test_unadjusted_and_custom_weekend_calendar() -> None:
    day = date(2024, 1, 6)
    assert adjust_business_day(day, BDC.UNADJUSTED, HolidayCalendar()) == day
    friday_saturday_weekend = HolidayCalendar(weekend_days=frozenset({4, 5}))
    assert adjust_business_day(day, BDC.FOLLOWING, friday_saturday_weekend) == date(2024, 1, 7)


def test_calendar_rejects_invalid_weekend_numbers() -> None:
    import pytest
    with pytest.raises(ValueError, match="weekend_days"):
        HolidayCalendar(weekend_days=frozenset({7}))
