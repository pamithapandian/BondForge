"""Day-count fraction implementations, using [start, end) date intervals."""
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, localcontext

from bondforge.domain.models import DayCountConvention


class DayCountInputError(ValueError):
    pass


def _is_month_end(day: date) -> bool:
    return day.day == monthrange(day.year, day.month)[1]


def _days360_us(start: date, end: date) -> int:
    d1, d2 = start.day, end.day
    start_feb_end = start.month == 2 and _is_month_end(start)
    end_feb_end = end.month == 2 and _is_month_end(end)
    if start_feb_end:
        d1 = 30
    if end_feb_end and start_feb_end:
        d2 = 30
    if d1 == 31:
        d1 = 30
    if d2 == 31:
        if d1 < 30:
            d2 = 1
            end = _next_month(end)
        else:
            d2 = 30
    return 360 * (end.year - start.year) + 30 * (end.month - start.month) + d2 - d1


def _next_month(day: date) -> date:
    y, m = (day.year + (day.month == 12), 1 if day.month == 12 else day.month + 1)
    return date(y, m, min(day.day, monthrange(y, m)[1]))


def _thirty_e(start: date, end: date, isda: bool, maturity: bool) -> int:
    d1, d2 = start.day, end.day
    if d1 == 31 or (isda and start.month == 2 and _is_month_end(start)):
        d1 = 30
    if d2 == 31 or (isda and end.month == 2 and _is_month_end(end) and not maturity):
        d2 = 30
    return 360 * (end.year - start.year) + 30 * (end.month - start.month) + d2 - d1


def _add_months(day: date, months: int, eom: bool) -> date:
    serial = day.year * 12 + day.month - 1 + months
    year, month0 = divmod(serial, 12)
    month = month0 + 1
    last = monthrange(year, month)[1]
    return date(year, month, last if eom else min(day.day, last))


def _icma(start: date, end: date, ref_start: date, ref_end: date, frequency: int, eom: bool) -> Decimal:
    if frequency not in (1, 2, 4, 12):
        raise DayCountInputError("ICMA frequency must be 1, 2, 4, or 12")
    if ref_start >= ref_end:
        raise DayCountInputError("ICMA reference period must have positive length")
    months = 12 // frequency
    result = Decimal(0)
    cursor = start
    nominal_start, nominal_end = ref_start, ref_end
    while nominal_end <= cursor:
        nominal_start, nominal_end = nominal_end, _add_months(nominal_end, months, eom)
    while nominal_start > cursor:
        nominal_end, nominal_start = nominal_start, _add_months(nominal_start, -months, eom)
    with localcontext() as ctx:
        ctx.prec = 34
        while cursor < end:
            if cursor >= nominal_end:
                nominal_start, nominal_end = nominal_end, _add_months(nominal_end, months, eom)
            segment_end = min(end, nominal_end)
            overlap = (segment_end - cursor).days
            nominal_days = (nominal_end - nominal_start).days
            if nominal_days <= 0:
                raise DayCountInputError("ICMA nominal coupon period must have positive length")
            result += Decimal(overlap) / (Decimal(nominal_days) * frequency)
            cursor = segment_end
    return result


def year_fraction(
    start: date,
    end: date,
    convention: DayCountConvention,
    *,
    reference_period_start: date | None = None,
    reference_period_end: date | None = None,
    frequency: int | None = None,
    end_of_month: bool = False,
    is_maturity_date: bool = False,
) -> Decimal:
    """Return a high-precision year fraction; start included and end excluded."""
    if start > end:
        raise DayCountInputError("start date must not be after end date")
    if start == end:
        return Decimal(0)
    actual_days = (end - start).days
    with localcontext() as ctx:
        ctx.prec = 34
        if convention is DayCountConvention.ACT_ACT_ISDA:
            total = Decimal(0)
            cursor = start
            while cursor < end:
                boundary = min(end, date(cursor.year + 1, 1, 1))
                denominator = 366 if monthrange(cursor.year, 2)[1] == 29 else 365
                total += Decimal((boundary - cursor).days) / denominator
                cursor = boundary
            return total
        if convention is DayCountConvention.ACT_ACT_ICMA:
            if reference_period_start is None or reference_period_end is None or frequency is None:
                raise DayCountInputError("ACT/ACT ICMA requires reference period dates and coupon frequency")
            return _icma(start, end, reference_period_start, reference_period_end, frequency, end_of_month)
        if convention is DayCountConvention.ACT_365_FIXED:
            return Decimal(actual_days) / Decimal(365)
        if convention is DayCountConvention.ACT_360:
            return Decimal(actual_days) / Decimal(360)
        if convention is DayCountConvention.THIRTY_360_US:
            days = _days360_us(start, end)
        elif convention is DayCountConvention.THIRTY_E_360:
            days = _thirty_e(start, end, False, False)
        elif convention is DayCountConvention.THIRTY_E_360_ISDA:
            days = _thirty_e(start, end, True, is_maturity_date)
        else:
            raise DayCountInputError(f"Unsupported day-count convention: {convention}")
        return Decimal(days) / Decimal(360)


