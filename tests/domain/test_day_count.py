"""Regression and property tests for financial day-count conventions."""
from datetime import date
from decimal import Decimal, localcontext
import pytest
from hypothesis import given, strategies as st

from bondforge.domain.conventions.day_count import DayCountInputError, year_fraction
from bondforge.domain.models import DayCountConvention as DC


def fraction(numerator: int, denominator: int) -> Decimal:
    with localcontext() as context:
        context.prec = 34
        return Decimal(numerator) / Decimal(denominator)


def test_actual_actual_isda_splits_leap_year_boundary() -> None:
    result = year_fraction(date(2019, 12, 31), date(2020, 1, 2), DC.ACT_ACT_ISDA)
    with localcontext() as context:
        context.prec = 34
        assert result == fraction(1, 365) + fraction(1, 366)


def test_actual_actual_icma_requires_schedule_context() -> None:
    with pytest.raises(DayCountInputError):
        year_fraction(date(2024, 1, 1), date(2024, 7, 1), DC.ACT_ACT_ICMA)


def test_actual_actual_icma_regular_semiannual_period_is_half_year() -> None:
    result = year_fraction(date(2024, 1, 31), date(2024, 7, 31), DC.ACT_ACT_ICMA,
        reference_period_start=date(2024, 1, 31), reference_period_end=date(2024, 7, 31), frequency=2, end_of_month=True)
    assert result == Decimal("0.5")


def test_actual_actual_icma_long_stub_splits_over_nominal_periods() -> None:
    result = year_fraction(date(2024, 1, 31), date(2025, 1, 31), DC.ACT_ACT_ICMA,
        reference_period_start=date(2024, 7, 31), reference_period_end=date(2025, 1, 31), frequency=2, end_of_month=True)
    assert result == Decimal("1.0")


def test_actual_365_fixed_and_actual_360() -> None:
    start, end = date(2024, 1, 1), date(2024, 2, 1)
    assert year_fraction(start, end, DC.ACT_365_FIXED) == fraction(31, 365)
    assert year_fraction(start, end, DC.ACT_360) == fraction(31, 360)


def test_30_360_us_february_to_march_month_end() -> None:
    assert year_fraction(date(2024, 2, 29), date(2024, 3, 31), DC.THIRTY_360_US) == fraction(30, 360)


def test_30e_360_caps_day_31_without_isda_february_rule() -> None:
    assert year_fraction(date(2024, 1, 31), date(2024, 3, 31), DC.THIRTY_E_360) == fraction(60, 360)
    assert year_fraction(date(2024, 2, 29), date(2024, 3, 31), DC.THIRTY_E_360) == fraction(31, 360)


def test_30e_360_isda_february_end_maturity_exception() -> None:
    args = (date(2023, 1, 31), date(2023, 2, 28), DC.THIRTY_E_360_ISDA)
    assert year_fraction(*args) == fraction(30, 360)
    assert year_fraction(*args, is_maturity_date=True) == fraction(28, 360)


@given(st.dates(min_value=date(1901, 1, 1), max_value=date(2098, 12, 30)), st.integers(min_value=1, max_value=365))
def test_actual_fractions_are_positive_and_ordered(start: date, delta: int) -> None:
    end = start.fromordinal(min(start.toordinal() + delta, date(2099, 12, 31).toordinal()))
    assert year_fraction(start, end, DC.ACT_365_FIXED) > 0
    assert year_fraction(start, end, DC.ACT_360) > year_fraction(start, end, DC.ACT_365_FIXED)
