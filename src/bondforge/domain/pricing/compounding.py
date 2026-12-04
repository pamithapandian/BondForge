"""Compounding conventions and Decimal discount factors.

Periodic yields are nominal annual rates convertible m times per year:
DF = (1 + y / m) ** (-m * t). Continuous yields use DF = exp(-y * t).
"""
from decimal import Decimal, DecimalException, localcontext
from enum import Enum


class CompoundingConvention(str, Enum):
    ANNUAL = "annual"
    SEMI_ANNUAL = "semiannual"
    QUARTERLY = "quarterly"
    MONTHLY = "monthly"
    CONTINUOUS = "continuous"

    @property
    def periods_per_year(self) -> int | None:
        return {
            CompoundingConvention.ANNUAL: 1,
            CompoundingConvention.SEMI_ANNUAL: 2,
            CompoundingConvention.QUARTERLY: 4,
            CompoundingConvention.MONTHLY: 12,
        }.get(self)


def validate_yield(yield_rate: Decimal, convention: CompoundingConvention) -> None:
    if not isinstance(convention, CompoundingConvention):
        raise ValueError("compounding must be a CompoundingConvention")
    if not isinstance(yield_rate, Decimal) or not yield_rate.is_finite():
        raise ValueError("yield_rate must be a finite Decimal")
    periods = convention.periods_per_year
    if periods is not None and yield_rate <= Decimal(-periods):
        raise ValueError(f"yield_rate must be greater than {-periods} for {convention.value} compounding")


def discount_factor(yield_rate: Decimal, time_years: Decimal, convention: CompoundingConvention) -> Decimal:
    """Return the convention-specific discount factor at 34-digit Decimal precision."""
    validate_yield(yield_rate, convention)
    if not isinstance(time_years, Decimal) or not time_years.is_finite() or time_years < 0:
        raise ValueError("time_years must be a finite, non-negative Decimal")
    if time_years == 0 or yield_rate == 0:
        return Decimal(1)
    with localcontext() as context:
        context.prec = 34
        try:
            periods = convention.periods_per_year
            if periods is None:
                factor = (-yield_rate * time_years).exp()
            else:
                base = Decimal(1) + yield_rate / Decimal(periods)
                if base <= 0:
                    raise ValueError("yield produces a non-positive discount base")
                factor = base ** (-Decimal(periods) * time_years)
            if factor == 0:
                raise ValueError("discount factor underflowed to zero")
            return factor
        except (DecimalException, OverflowError) as exc:
            raise ValueError("yield and time produce an invalid discount factor") from exc
