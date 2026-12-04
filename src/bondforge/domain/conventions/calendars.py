"""Configurable weekday and holiday calendars."""
from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class HolidayCalendar:
    holidays: frozenset[date] = field(default_factory=frozenset)
    weekend_days: frozenset[int] = field(default_factory=lambda: frozenset({5, 6}))

    def __post_init__(self) -> None:
        if any(not isinstance(day, date) for day in self.holidays):
            raise ValueError("holidays must contain date values")
        if any(not isinstance(day, int) or day < 0 or day > 6 for day in self.weekend_days):
            raise ValueError("weekend_days must contain weekday numbers from 0 (Monday) to 6 (Sunday)")
        if len(self.weekend_days) == 7:
            raise ValueError("weekend_days must leave at least one weekday available as a business day")

    def is_business_day(self, day: date) -> bool:
        return day.weekday() not in self.weekend_days and day not in self.holidays
