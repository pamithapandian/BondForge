"""Bond clean/dirty pricing composed from present values and accrued interest."""
from dataclasses import dataclass
from decimal import Decimal, localcontext

from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.models import BondTerms
from bondforge.domain.pricing.accrued_interest import accrued_interest
from bondforge.domain.pricing.compounding import CompoundingConvention
from bondforge.domain.pricing.context import PreparedBond, prepare_bond, validate_prepared_bond
from bondforge.domain.pricing.present_value import CashFlowPresentValue, calculate_present_values


@dataclass(frozen=True)
class BondPriceResult:
    dirty_price: Decimal
    clean_price: Decimal
    accrued_interest: Decimal
    cash_flow_present_values: tuple[CashFlowPresentValue, ...]


def price_bond(
    terms: BondTerms,
    yield_rate: Decimal,
    compounding: CompoundingConvention,
    calendar: HolidayCalendar | None = None,
    *, prepared: PreparedBond | None = None,
) -> BondPriceResult:
    calendar = calendar or HolidayCalendar()
    prepared = prepare_bond(terms, calendar) if prepared is None else prepared
    validate_prepared_bond(terms, calendar, prepared)
    present_values = calculate_present_values(terms, yield_rate, compounding, calendar, prepared=prepared)
    accrued = accrued_interest(terms, calendar, schedule=prepared.schedule, cash_flows=prepared.cash_flows)
    with localcontext() as context:
        context.prec = 34
        dirty = sum((item.present_value for item in present_values), Decimal(0))
        clean = dirty - accrued
    return BondPriceResult(dirty, clean, accrued, present_values)
