"""Optional QuantLib reference adapters. This module is never imported by core pricing."""
from datetime import date
from calendar import monthrange
from decimal import Decimal
import QuantLib as ql

from bondforge.domain.market_data.models import InterpolationMethod, ZeroCurve
from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.models import BondTerms, BusinessDayConvention, DayCountConvention
from bondforge.domain.pricing.compounding import CompoundingConvention
from bondforge.domain.schedule import CouponPeriod


def ql_date(value: date) -> ql.Date:
    return ql.Date(value.day, value.month, value.year)


def python_date(value: ql.Date) -> date:
    return date(value.year(), value.month(), value.dayOfMonth())


def ql_day_counter(convention: DayCountConvention, schedule: ql.Schedule | None = None) -> ql.DayCounter:
    if convention is DayCountConvention.ACT_ACT_ISDA:
        return ql.ActualActual(ql.ActualActual.ISDA)
    if convention is DayCountConvention.ACT_ACT_ICMA:
        return ql.ActualActual(ql.ActualActual.ISMA, schedule or ql.Schedule())
    if convention is DayCountConvention.ACT_365_FIXED:
        return ql.Actual365Fixed()
    if convention is DayCountConvention.ACT_360:
        return ql.Actual360()
    if convention is DayCountConvention.THIRTY_360_US:
        return ql.Thirty360(ql.Thirty360.USA)
    if convention is DayCountConvention.THIRTY_E_360:
        return ql.Thirty360(ql.Thirty360.European)
    if convention is DayCountConvention.THIRTY_E_360_ISDA:
        return ql.Thirty360(ql.Thirty360.ISDA)
    raise ValueError(f"no QuantLib day-counter mapping for {convention}")


def ql_year_fraction(start: date, end: date, convention: DayCountConvention, *,
                     reference_period_start: date | None = None,
                     reference_period_end: date | None = None,
                     schedule: ql.Schedule | None = None) -> Decimal:
    counter = ql_day_counter(convention, schedule)
    if convention is DayCountConvention.ACT_ACT_ICMA and reference_period_start is not None and reference_period_end is not None:
        value = counter.yearFraction(ql_date(start), ql_date(end),
                                    ql_date(reference_period_start), ql_date(reference_period_end))
    elif convention is DayCountConvention.ACT_ACT_ICMA and schedule is None:
        raise ValueError("ACT/ACT ICMA reference requires explicit reference dates or a coupon schedule")
    else:
        value = counter.yearFraction(ql_date(start), ql_date(end))
    return Decimal(str(value))


def ql_frequency(terms: BondTerms) -> int:
    return {1: ql.Annual, 2: ql.Semiannual, 4: ql.Quarterly, 12: ql.Monthly}[terms.coupon_frequency.value]


def ql_compounding(convention: CompoundingConvention) -> int:
    if convention is CompoundingConvention.CONTINUOUS:
        return ql.Continuous
    return ql.Compounded


def ql_compounding_frequency(convention: CompoundingConvention) -> int:
    periods = convention.periods_per_year
    if periods is None:
        return ql.NoFrequency
    return {1: ql.Annual, 2: ql.Semiannual, 4: ql.Quarterly, 12: ql.Monthly}[periods]


def ql_business_day_convention(convention: BusinessDayConvention) -> int:
    return {
        BusinessDayConvention.UNADJUSTED: ql.Unadjusted,
        BusinessDayConvention.FOLLOWING: ql.Following,
        BusinessDayConvention.MODIFIED_FOLLOWING: ql.ModifiedFollowing,
        BusinessDayConvention.PRECEDING: ql.Preceding,
        BusinessDayConvention.MODIFIED_PRECEDING: ql.ModifiedPreceding,
    }[convention]


def ql_calendar(calendar: HolidayCalendar | None = None) -> ql.BespokeCalendar:
    calendar = calendar or HolidayCalendar()
    reference = ql.BespokeCalendar("BondForge validation calendar")
    for weekday in calendar.weekend_days:
        reference.addWeekend((weekday + 1) % 7 + 1)
    for holiday in calendar.holidays:
        reference.addHoliday(ql_date(holiday))
    return reference


def ql_schedule(terms: BondTerms, periods: tuple[CouponPeriod, ...], calendar: ql.Calendar | None = None) -> ql.Schedule:
    """Build a QL schedule using the engine's explicit accrual boundaries and regularity flags."""
    boundaries = [periods[0].accrual_start, *(period.accrual_end for period in periods)]
    regular = [period.accrual_start == period.reference_period_start and
               period.accrual_end == period.reference_period_end for period in periods]
    return ql.Schedule([ql_date(day) for day in boundaries], calendar or ql.NullCalendar(),
                       ql.Unadjusted, ql.Unadjusted,
                       ql.Period(12 // terms.coupon_frequency.value, ql.Months),
                       ql.DateGeneration.Backward,
                       terms.end_of_month if terms.end_of_month is not None else
                       terms.maturity_date.day == monthrange(terms.maturity_date.year, terms.maturity_date.month)[1],
                       regular)


def ql_fixed_rate_bond(terms: BondTerms, periods: tuple[CouponPeriod, ...],
                       calendar: HolidayCalendar | None = None) -> ql.FixedRateBond:
    accrual_calendar = ql.NullCalendar()
    payment_calendar = ql_calendar(calendar)
    schedule = ql_schedule(terms, periods, accrual_calendar)
    day_counter = ql_day_counter(terms.day_count, schedule)
    return ql.FixedRateBond(0, float(terms.face_value), schedule, [float(terms.coupon_rate)],
                            day_counter, ql_business_day_convention(terms.business_day_convention),
                            100.0, ql_date(terms.issue_date), payment_calendar)


def ql_curve(curve: ZeroCurve) -> ql.YieldTermStructure:
    """Construct the equivalent QL curve for matching interpolation policies."""
    dates = [ql_date(curve.valuation_date), *(ql_date(node.maturity_date) for node in curve.nodes)]
    day_counter = ql_day_counter(curve.day_count)
    calendar = ql.NullCalendar()
    ql_freq = ql_compounding_frequency(curve.compounding)
    if curve.interpolation is InterpolationMethod.LINEAR_ZERO:
        rates = [float(curve.nodes[0].zero_rate), *(float(node.zero_rate) for node in curve.nodes)]
        return ql.ZeroCurve(dates, rates, day_counter, calendar, ql.Linear(),
                            ql_compounding(curve.compounding), ql_freq)
    from bondforge.domain.market_data.discount_factors import node_discount_factor
    discounts = [1.0, *(float(node_discount_factor(curve, index)) for index in range(len(curve.nodes)))]
    return ql.DiscountCurve(dates, discounts, day_counter, calendar, ql.LogLinear())


def quantlib_version() -> str:
    return str(ql.__version__)


def available() -> bool:
    return True

