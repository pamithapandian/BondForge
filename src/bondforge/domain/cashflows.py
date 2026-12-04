"""Fixed-rate cash-flow schedule generation with explicit currency rounding."""
from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, localcontext

from bondforge.domain.conventions.business_day import adjust_business_day
from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.conventions.day_count import year_fraction
from bondforge.domain.models import BondTerms
from bondforge.domain.schedule import CouponPeriod, generate_coupon_schedule

CURRENCY_QUANTUM = Decimal("0.01")


def round_currency(amount: Decimal) -> Decimal:
    """Round cash amounts to cents using ROUND_HALF_UP; intermediates stay unrounded."""
    required_precision = len(amount.as_tuple().digits) + max(amount.as_tuple().exponent, 0) + 2
    with localcontext() as context:
        context.prec = max(34, required_precision)
        return amount.quantize(CURRENCY_QUANTUM, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class CashFlow:
    accrual_start_date: date
    accrual_end_date: date
    payment_date: date
    day_count_fraction: Decimal
    coupon_amount: Decimal
    principal_redemption_amount: Decimal
    total_cash_flow: Decimal


def generate_cash_flows(terms: BondTerms, calendar: HolidayCalendar | None = None, *,
                        schedule: tuple[CouponPeriod, ...] | None = None) -> tuple[CashFlow, ...]:
    calendar = calendar or HolidayCalendar()
    schedule = generate_coupon_schedule(terms) if schedule is None else schedule
    flows: list[CashFlow] = []
    for period in schedule:
        fraction = year_fraction(
            period.accrual_start,
            period.accrual_end,
            terms.day_count,
            reference_period_start=period.reference_period_start,
            reference_period_end=period.reference_period_end,
            frequency=terms.coupon_frequency.value,
            end_of_month=terms.end_of_month if terms.end_of_month is not None else terms.maturity_date.day == monthrange(terms.maturity_date.year, terms.maturity_date.month)[1],
            is_maturity_date=period.accrual_end == terms.maturity_date,
        )
        with localcontext() as ctx:
            ctx.prec = 34
            coupon = round_currency(terms.face_value * terms.coupon_rate * fraction)
        principal = round_currency(terms.face_value) if period.accrual_end == terms.maturity_date else Decimal("0.00")
        payment = adjust_business_day(period.accrual_end, terms.business_day_convention, calendar)
        flows.append(CashFlow(period.accrual_start, period.accrual_end, payment, fraction, coupon, principal, coupon + principal))
    return tuple(flows)




