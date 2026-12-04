"""Macaulay and modified duration derived from Phase 3 present values."""
from dataclasses import dataclass
from decimal import Decimal, localcontext

from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.models import BondTerms
from bondforge.domain.pricing.bond_pricing import BondPriceResult, price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention, validate_yield
from bondforge.domain.analytics._common import validate_pricing_result


@dataclass(frozen=True)
class DurationResult:
    macaulay_duration: Decimal
    modified_duration: Decimal
    dirty_price: Decimal
    cash_flow_count: int


def duration_from_pricing(
    result: BondPriceResult, yield_rate: Decimal, compounding: CompoundingConvention,
) -> DurationResult:
    validate_yield(yield_rate, compounding)
    validate_pricing_result(result)
    with localcontext() as context:
        context.prec = 34
        weighted_time = sum((item.time_years * item.present_value for item in result.cash_flow_present_values), Decimal(0))
        macaulay = weighted_time / result.dirty_price
        periods = compounding.periods_per_year
        modified = macaulay if periods is None else macaulay / (Decimal(1) + yield_rate / Decimal(periods))
        if not macaulay.is_finite() or not modified.is_finite() or macaulay < 0 or modified < 0:
            raise ValueError("duration calculation produced an invalid result")
        return DurationResult(macaulay, modified, result.dirty_price, len(result.cash_flow_present_values))


def calculate_duration(
    terms: BondTerms, yield_rate: Decimal, compounding: CompoundingConvention,
    calendar: HolidayCalendar | None = None,
) -> DurationResult:
    return duration_from_pricing(price_bond(terms, yield_rate, compounding, calendar), yield_rate, compounding)
