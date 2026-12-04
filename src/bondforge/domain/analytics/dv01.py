"""One-basis-point central finite-difference DV01 and signed PV01."""
from dataclasses import dataclass
from decimal import Decimal, localcontext

from bondforge.domain.analytics.duration import duration_from_pricing
from bondforge.domain.analytics._common import validate_pricing_result
from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.models import BondTerms
from bondforge.domain.pricing.bond_pricing import BondPriceResult, price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention, validate_yield
from bondforge.domain.pricing.context import PreparedBond, prepare_bond

DEFAULT_BUMP = Decimal("0.0001")


@dataclass(frozen=True)
class DV01Result:
    dv01: Decimal
    signed_pv01: Decimal
    bump_size_yield: Decimal
    bump_size_basis_points: Decimal
    duration_approximation: Decimal
    signed_duration_approximation: Decimal
    dirty_price: Decimal


def dv01_from_base(
    terms: BondTerms, yield_rate: Decimal, compounding: CompoundingConvention,
    base: BondPriceResult, bump_size: Decimal = DEFAULT_BUMP,
    calendar: HolidayCalendar | None = None,
    *, prepared: PreparedBond | None = None,
) -> DV01Result:
    prepared = prepare_bond(terms, calendar) if prepared is None else prepared
    validate_yield(yield_rate, compounding)
    validate_pricing_result(base)
    if not isinstance(bump_size, Decimal) or not bump_size.is_finite() or bump_size <= 0:
        raise ValueError("finite-difference bump_size must be a finite positive Decimal yield amount")
    down_yield, up_yield = yield_rate - bump_size, yield_rate + bump_size
    # Both sides are required for a true central difference; never substitute an invalid shock.
    validate_yield(down_yield, compounding)
    validate_yield(up_yield, compounding)
    down_price = price_bond(terms, down_yield, compounding, calendar, prepared=prepared).dirty_price
    up_price = price_bond(terms, up_yield, compounding, calendar, prepared=prepared).dirty_price
    with localcontext() as context:
        context.prec = 34
        # Normalize the central difference to currency per one basis point,
        # even when callers choose a wider numerical bump.
        bump_basis_points = bump_size * Decimal(10000)
        signed = (up_price - down_price) / (Decimal(2) * bump_basis_points)
        dv01 = (down_price - up_price) / (Decimal(2) * bump_basis_points)
        duration = duration_from_pricing(base, yield_rate, compounding)
        one_basis_point = Decimal("0.0001")
        signed_approximation = -base.dirty_price * duration.modified_duration * one_basis_point
        approximation = abs(signed_approximation)
        if not all(value.is_finite() for value in (signed, dv01, approximation, signed_approximation)):
            raise ValueError("DV01 calculation produced a non-finite result")
        return DV01Result(dv01, signed, bump_size, bump_basis_points, approximation,
            signed_approximation, base.dirty_price)


def calculate_dv01(
    terms: BondTerms, yield_rate: Decimal, compounding: CompoundingConvention,
    bump_size: Decimal = DEFAULT_BUMP, calendar: HolidayCalendar | None = None,
) -> DV01Result:
    prepared = prepare_bond(terms, calendar)
    base = price_bond(terms, yield_rate, compounding, calendar, prepared=prepared)
    return dv01_from_base(terms, yield_rate, compounding, base, bump_size, calendar, prepared=prepared)

