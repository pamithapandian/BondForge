"""Bracketed Brent-Dekker yield solver implemented with Decimal arithmetic."""
from dataclasses import dataclass
from decimal import Decimal, localcontext
from typing import Callable

from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.models import BondTerms
from bondforge.domain.pricing.bond_pricing import BondPriceResult, price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention, validate_yield
from bondforge.domain.pricing.context import prepare_bond
from bondforge.domain.pricing.errors import YieldBracketError, YieldConvergenceError


@dataclass(frozen=True)
class YieldSolution:
    yield_rate: Decimal
    iterations: int
    repriced_dirty_price: Decimal
    pricing_difference: Decimal
    pricing: BondPriceResult


def _brent(
    function: Callable[[Decimal], Decimal], lower: Decimal, upper: Decimal,
    tolerance: Decimal, max_iterations: int,
) -> tuple[Decimal, int]:
    a, b = lower, upper
    fa, fb = function(a), function(b)
    if fa == 0:
        return a, 0
    if fb == 0:
        return b, 0
    if fa * fb > 0:
        raise YieldBracketError("market dirty price is not bracketed by the configured yield bounds")
    c, fc = a, fa
    d = b - a
    e = d
    for iteration in range(1, max_iterations + 1):
        if fb * fc > 0:
            c, fc = a, fa
            d = b - a
            e = d
        if abs(fc) < abs(fb):
            a, b, c = b, c, b
            fa, fb, fc = fb, fc, fb
        midpoint = (c - b) / Decimal(2)
        if abs(midpoint) <= tolerance or fb == 0:
            return b, iteration
        if abs(e) >= tolerance and abs(fa) > abs(fb):
            ratio = fb / fa
            if a == c:
                p = Decimal(2) * midpoint * ratio
                q = Decimal(1) - ratio
            else:
                q = fa / fc
                r = fb / fc
                p = ratio * (Decimal(2) * midpoint * q * (q - r) - (b - a) * (r - Decimal(1)))
                q = (q - Decimal(1)) * (r - Decimal(1)) * (ratio - Decimal(1))
            if p > 0:
                q = -q
            else:
                p = -p
            previous_e = e
            e = d
            if q != 0 and Decimal(2) * p < min(Decimal(3) * midpoint * q - abs(tolerance * q), abs(previous_e * q)):
                d = p / q
            else:
                d = midpoint
                e = midpoint
        else:
            d = midpoint
            e = midpoint
        a, fa = b, fb
        step = d if abs(d) > tolerance else (tolerance if midpoint > 0 else -tolerance)
        b += step
        fb = function(b)
    raise YieldConvergenceError(f"yield solver did not converge within {max_iterations} iterations")


def solve_yield(
    terms: BondTerms,
    market_dirty_price: Decimal,
    compounding: CompoundingConvention,
    *,
    tolerance: Decimal = Decimal("1e-12"),
    max_iterations: int = 100,
    lower_bound: Decimal | None = None,
    upper_bound: Decimal = Decimal("10"),
    calendar: HolidayCalendar | None = None,
) -> YieldSolution:
    if not isinstance(compounding, CompoundingConvention):
        raise ValueError("compounding must be a CompoundingConvention")
    if not isinstance(market_dirty_price, Decimal) or not market_dirty_price.is_finite() or market_dirty_price <= 0:
        raise ValueError("market_dirty_price must be a finite positive Decimal")
    if not isinstance(tolerance, Decimal) or not tolerance.is_finite() or tolerance <= 0:
        raise ValueError("solver tolerance must be a finite positive Decimal")
    if not isinstance(max_iterations, int) or isinstance(max_iterations, bool) or max_iterations <= 0:
        raise ValueError("max_iterations must be a positive integer")
    if lower_bound is not None and (not isinstance(lower_bound, Decimal) or not lower_bound.is_finite()):
        raise ValueError("lower yield bound must be a finite Decimal")
    if not isinstance(upper_bound, Decimal) or not upper_bound.is_finite():
        raise ValueError("upper yield bound must be a finite Decimal")
    if lower_bound is None:
        lower_bound = Decimal("-10") if compounding is CompoundingConvention.CONTINUOUS else Decimal(-compounding.periods_per_year) + Decimal("1e-8")
    if lower_bound >= upper_bound:
        raise ValueError("lower yield bound must be below upper yield bound")
    validate_yield(lower_bound, compounding)
    validate_yield(upper_bound, compounding)
    prepared = prepare_bond(terms, calendar)
    with localcontext() as context:
        context.prec = 34

        def difference(yield_rate: Decimal) -> Decimal:
            return price_bond(terms, yield_rate, compounding, calendar, prepared=prepared).dirty_price - market_dirty_price

        root, iterations = _brent(difference, lower_bound, upper_bound, tolerance, max_iterations)
        pricing = price_bond(terms, root, compounding, calendar, prepared=prepared)
        return YieldSolution(root, iterations, pricing.dirty_price, pricing.dirty_price - market_dirty_price, pricing)



