"""Accrued coupon interest from unadjusted Phase 2 accrual periods."""
from calendar import monthrange
from decimal import Decimal, localcontext

from bondforge.domain.cashflows import CashFlow, generate_cash_flows, round_currency
from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.conventions.day_count import year_fraction
from bondforge.domain.models import BondTerms
from bondforge.domain.pricing.errors import NoFutureCashFlowsError
from bondforge.domain.schedule import CouponPeriod, generate_coupon_schedule


def accrued_interest(terms: BondTerms, calendar: HolidayCalendar | None = None, *,
                     schedule: tuple[CouponPeriod, ...] | None = None,
                     cash_flows: tuple[CashFlow, ...] | None = None) -> Decimal:
    """Calculate accrued coupon as face × rate × elapsed convention year fraction.

    The coupon period starts on its unadjusted accrual start. Currency interest is
    rounded to cents with the Phase 2 ROUND_HALF_UP rule.
    """
    settlement = terms.settlement_date
    if settlement >= terms.maturity_date:
        raise NoFutureCashFlowsError("settlement on or after maturity has no accrued interest")
    calendar = calendar or HolidayCalendar()
    schedule = generate_coupon_schedule(terms) if schedule is None else schedule
    flows = generate_cash_flows(terms, calendar, schedule=schedule) if cash_flows is None else cash_flows
    paid_indices = [i for i, flow in enumerate(flows) if flow.payment_date <= settlement]
    if paid_indices:
        last_paid = paid_indices[-1]
        if settlement < schedule[last_paid].accrual_end:
            # A preceding adjustment can pay the coupon before its unadjusted accrual end.
            return Decimal("0.00")
    period: CouponPeriod | None = next(
        (item for item in schedule if item.accrual_start <= settlement < item.accrual_end), None
    )
    if period is None:
        return Decimal("0.00")
    fraction = year_fraction(
        period.accrual_start, settlement, terms.day_count,
        reference_period_start=period.reference_period_start,
        reference_period_end=period.reference_period_end,
        frequency=terms.coupon_frequency.value,
        end_of_month=terms.end_of_month if terms.end_of_month is not None else terms.maturity_date.day == monthrange(terms.maturity_date.year, terms.maturity_date.month)[1],
    )
    with localcontext() as context:
        context.prec = 34
        return round_currency(terms.face_value * terms.coupon_rate * fraction)

