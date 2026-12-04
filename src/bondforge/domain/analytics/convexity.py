"""Analytical convexity for Phase 3 periodic and continuous discount factors."""
from dataclasses import dataclass
from decimal import Decimal, localcontext

from bondforge.domain.analytics._common import validate_pricing_result
from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.models import BondTerms
from bondforge.domain.pricing.bond_pricing import BondPriceResult, price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention, validate_yield


@dataclass(frozen=True)
class ConvexityResult:
    convexity: Decimal
    dirty_price: Decimal
    cash_flow_count: int
    unit: str = "years_squared_per_yield_unit_squared"


def convexity_from_pricing(
    result: BondPriceResult, yield_rate: Decimal, compounding: CompoundingConvention,
) -> ConvexityResult:
    validate_yield(yield_rate, compounding)
    validate_pricing_result(result)
    periods = compounding.periods_per_year
    with localcontext() as context:
        context.prec = 34
        if periods is None:
            weighted_second_derivative = sum(
                (item.present_value * item.time_years * item.time_years for item in result.cash_flow_present_values),
                Decimal(0),
            )
        else:
            base = Decimal(1) + yield_rate / Decimal(periods)
            if base <= 0:
                raise ValueError("yield produces a non-positive compounding base")
            denominator = base * base
            weighted_second_derivative = sum((
                item.present_value * (item.time_years * item.time_years + item.time_years / Decimal(periods)) / denominator
                for item in result.cash_flow_present_values
            ), Decimal(0))
        value = weighted_second_derivative / result.dirty_price
        if not value.is_finite() or value < 0:
            raise ValueError("convexity calculation produced an invalid result")
        return ConvexityResult(value, result.dirty_price, len(result.cash_flow_present_values))


def calculate_convexity(
    terms: BondTerms, yield_rate: Decimal, compounding: CompoundingConvention,
    calendar: HolidayCalendar | None = None,
) -> ConvexityResult:
    result = price_bond(terms, yield_rate, compounding, calendar)
    return convexity_from_pricing(result, yield_rate, compounding)
