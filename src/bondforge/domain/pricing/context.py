"""Immutable request-local schedule and cash-flow preparation shared by calculations."""
from dataclasses import dataclass
from decimal import Decimal

from bondforge.domain.cashflows import CashFlow, generate_cash_flows
from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.models import BondTerms
from bondforge.domain.schedule import CouponPeriod, generate_coupon_schedule


@dataclass(frozen=True)
class PreparedBond:
    terms: BondTerms
    calendar: HolidayCalendar
    schedule: tuple[CouponPeriod, ...]
    cash_flows: tuple[CashFlow, ...]
    payment_times: tuple[Decimal | None, ...]


def prepare_bond(terms: BondTerms, calendar: HolidayCalendar | None = None) -> PreparedBond:
    """Build immutable schedule/cash-flow inputs once for one pricing operation."""
    resolved_calendar = calendar or HolidayCalendar()
    schedule = generate_coupon_schedule(terms)
    cash_flows = generate_cash_flows(terms, resolved_calendar, schedule=schedule)
    payment_times: list[Decimal | None] = [None] * len(cash_flows)
    if terms.settlement_date < terms.maturity_date:
        # Imported lazily to keep preparation independent of the PV module at import time.
        from bondforge.domain.pricing.present_value import _time_to_payment
        for index, flow in enumerate(cash_flows):
            if flow.payment_date > terms.settlement_date:
                payment_times[index] = _time_to_payment(terms, terms.settlement_date, cash_flows, schedule, index)
    return PreparedBond(terms, resolved_calendar, schedule, cash_flows, tuple(payment_times))


def validate_prepared_bond(terms: BondTerms, calendar: HolidayCalendar, prepared: PreparedBond) -> None:
    if prepared.terms != terms or prepared.calendar != calendar:
        raise ValueError("prepared bond context does not match terms and holiday calendar")
