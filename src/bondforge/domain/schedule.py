"""Coupon schedule generation with explicit stub and custom coupon-date support."""
from calendar import monthrange
from dataclasses import dataclass
from datetime import date

from bondforge.domain.models import BondTerms, StubType


@dataclass(frozen=True)
class CouponPeriod:
    accrual_start: date
    accrual_end: date
    reference_period_start: date
    reference_period_end: date


def add_months(day: date, months: int, end_of_month: bool) -> date:
    serial = day.year * 12 + day.month - 1 + months
    year, month0 = divmod(serial, 12)
    month = month0 + 1
    last_day = monthrange(year, month)[1]
    return date(year, month, last_day if end_of_month else min(day.day, last_day))


def _dates_backward(anchor: date, start: date, months: int, eom: bool) -> list[date]:
    generated = [anchor]
    offset = months
    while True:
        candidate = add_months(anchor, -offset, eom)
        if candidate <= start:
            break
        generated.append(candidate)
        offset += months
    generated.append(start)
    return sorted(set(generated))


def _dates_forward(anchor: date, end: date, months: int, eom: bool) -> list[date]:
    generated = [anchor]
    offset = months
    while True:
        candidate = add_months(anchor, offset, eom)
        if candidate >= end:
            break
        generated.append(candidate)
        offset += months
    generated.append(end)
    return sorted(set(generated))


def _is_regular(start: date, end: date, months: int, eom: bool) -> bool:
    if add_months(start, months, eom) == end:
        return True
    # A non-EOM roll can temporarily clamp a 29th/30th/31st onto a short month.
    # The following period is still regular when the roll date returns afterward.
    month_delta = (end.year - start.year) * 12 + end.month - start.month
    if month_delta != months or eom:
        return False
    start_is_month_end = start.day == monthrange(start.year, start.month)[1]
    end_is_month_end = end.day == monthrange(end.year, end.month)[1]
    return start.day == end.day or start_is_month_end or end_is_month_end


def generate_coupon_schedule(terms: BondTerms) -> tuple[CouponPeriod, ...]:
    """Generate contiguous unadjusted accrual periods and ICMA nominal references."""
    months = terms.coupon_frequency.months
    eom = terms.end_of_month if terms.end_of_month is not None else terms.maturity_date.day == monthrange(terms.maturity_date.year, terms.maturity_date.month)[1]

    if terms.first_coupon_date is not None:
        if terms.last_coupon_date is not None:
            boundaries = _dates_forward(terms.first_coupon_date, terms.last_coupon_date, months, eom)
            boundaries.extend((terms.issue_date, terms.maturity_date))
        else:
            boundaries = _dates_forward(terms.first_coupon_date, terms.maturity_date, months, eom)
            boundaries.append(terms.issue_date)
    elif terms.last_coupon_date is not None:
        boundaries = _dates_backward(terms.last_coupon_date, terms.issue_date, months, eom)
        boundaries.append(terms.maturity_date)
    elif terms.stub_type in (StubType.SHORT_LAST, StubType.LONG_LAST):
        boundaries = _dates_forward(terms.issue_date, terms.maturity_date, months, eom)
    else:
        boundaries = _dates_backward(terms.maturity_date, terms.issue_date, months, eom)

    boundaries = sorted(set(boundaries))
    if boundaries[0] != terms.issue_date or boundaries[-1] != terms.maturity_date:
        raise ValueError("generated schedule must start at issue_date and end at maturity_date")
    if terms.stub_type is StubType.LONG_FIRST and len(boundaries) > 2 and not _is_regular(boundaries[0], boundaries[1], months, eom):
        del boundaries[1]
    if terms.stub_type is StubType.LONG_LAST and len(boundaries) > 2 and not _is_regular(boundaries[-2], boundaries[-1], months, eom):
        del boundaries[-2]

    periods: list[CouponPeriod] = []
    for start, end in zip(boundaries, boundaries[1:]):
        if _is_regular(start, end, months, eom):
            reference_start, reference_end = start, end
        elif start == terms.issue_date:
            reference_end = end
            reference_start = add_months(reference_end, -months, eom)
        else:
            reference_start = start
            reference_end = add_months(reference_start, months, eom)
        periods.append(CouponPeriod(start, end, reference_start, reference_end))
    if any(periods[i].accrual_end != periods[i + 1].accrual_start for i in range(len(periods) - 1)):
        raise ValueError("coupon periods are not contiguous")
    return tuple(periods)

