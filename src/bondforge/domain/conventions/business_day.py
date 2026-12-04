"""Business-day adjustment rules independent of a specific country calendar."""
from datetime import date, timedelta
from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.models import BusinessDayConvention


def _roll(day: date, calendar: HolidayCalendar, direction: int) -> date:
    result = day
    while not calendar.is_business_day(result):
        result += timedelta(days=direction)
    return result


def adjust_business_day(day: date, convention: BusinessDayConvention, calendar: HolidayCalendar) -> date:
    if convention is BusinessDayConvention.UNADJUSTED or calendar.is_business_day(day):
        return day
    if convention is BusinessDayConvention.FOLLOWING:
        return _roll(day, calendar, 1)
    if convention is BusinessDayConvention.PRECEDING:
        return _roll(day, calendar, -1)
    if convention is BusinessDayConvention.MODIFIED_FOLLOWING:
        rolled = _roll(day, calendar, 1)
        return _roll(day, calendar, -1) if rolled.month != day.month else rolled
    if convention is BusinessDayConvention.MODIFIED_PRECEDING:
        rolled = _roll(day, calendar, -1)
        return _roll(day, calendar, 1) if rolled.month != day.month else rolled
    raise ValueError(f"Unsupported business-day convention: {convention}")
