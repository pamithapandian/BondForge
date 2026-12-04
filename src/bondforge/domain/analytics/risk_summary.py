"""Combined risk summary using one consistent settlement, yield, and schedule."""
from dataclasses import dataclass
from decimal import Decimal

from bondforge.domain.analytics.convexity import ConvexityResult, convexity_from_pricing
from bondforge.domain.analytics.duration import DurationResult, duration_from_pricing
from bondforge.domain.analytics.dv01 import DEFAULT_BUMP, DV01Result, dv01_from_base
from bondforge.domain.analytics.sensitivity import SensitivityResult, calculate_sensitivity
from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.models import BondTerms
from bondforge.domain.pricing.bond_pricing import price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention
from bondforge.domain.pricing.context import prepare_bond


@dataclass(frozen=True)
class RiskSummary:
    yield_rate: Decimal
    dirty_price: Decimal
    clean_price: Decimal
    accrued_interest: Decimal
    duration: DurationResult
    convexity: ConvexityResult
    dv01: DV01Result
    sensitivity: SensitivityResult


def calculate_risk_summary(
    terms: BondTerms, yield_rate: Decimal, compounding: CompoundingConvention,
    calendar: HolidayCalendar | None = None,
    yield_shocks_bps: tuple[Decimal, ...] | None = None,
    bump_size: Decimal = DEFAULT_BUMP,
) -> RiskSummary:
    prepared = prepare_bond(terms, calendar)
    base = price_bond(terms, yield_rate, compounding, calendar, prepared=prepared)
    duration = duration_from_pricing(base, yield_rate, compounding)
    convexity = convexity_from_pricing(base, yield_rate, compounding)
    dv01 = dv01_from_base(terms, yield_rate, compounding, base, bump_size, calendar, prepared=prepared)
    sensitivity = calculate_sensitivity(terms, yield_rate, compounding, yield_shocks_bps, calendar,
                                        prepared=prepared)
    return RiskSummary(yield_rate, base.dirty_price, base.clean_price, base.accrued_interest,
        duration, convexity, dv01, sensitivity)
