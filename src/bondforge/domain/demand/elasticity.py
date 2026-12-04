"""Constant-elasticity demand scenarios and midpoint arc elasticity.

This module does not estimate market demand. Results are conditional on supplied
observations or explicitly identified synthetic assumptions.
"""
from dataclasses import dataclass
from decimal import Decimal, DecimalException, localcontext
from enum import StrEnum
from collections.abc import Sequence


class DemandSource(StrEnum):
    OBSERVED = "observed"
    SYNTHETIC = "synthetic"


@dataclass(frozen=True)
class DemandObservation:
    price: Decimal
    quantity: Decimal


@dataclass(frozen=True)
class DemandProjection:
    price: Decimal
    quantity: Decimal
    base_source: DemandSource
    elasticity_source: DemandSource


_MAX_ABS_ELASTICITY = Decimal("20")
_MAX_PRICE_RATIO = Decimal("1000000")
_MIN_INPUT = Decimal("1e-18")
_MAX_INPUT = Decimal("1e18")


def _finite_decimal(value: Decimal, name: str) -> None:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise ValueError(f"{name} must be a finite Decimal")


def _price_quantity(price: Decimal, quantity: Decimal, prefix: str) -> None:
    _finite_decimal(price, f"{prefix} price")
    _finite_decimal(quantity, f"{prefix} quantity")
    if price < _MIN_INPUT or price > _MAX_INPUT:
        raise ValueError(f"{prefix} price must be between {_MIN_INPUT} and {_MAX_INPUT}")
    if quantity < 0 or quantity > _MAX_INPUT:
        raise ValueError(f"{prefix} quantity must be between zero and {_MAX_INPUT}")


def arc_price_elasticity(first: DemandObservation, second: DemandObservation) -> Decimal:
    """Return signed midpoint elasticity: quantity percent change using the midpoint / price percent change using the midpoint.

    Equal prices are undefined and rejected. If both quantities are zero, the
    midpoint quantity denominator is zero and the result is also undefined.
    """
    _price_quantity(first.price, first.quantity, "first")
    _price_quantity(second.price, second.quantity, "second")
    if first.price == second.price:
        raise ValueError("arc elasticity is undefined when prices are equal")
    quantity_midpoint = (first.quantity + second.quantity) / Decimal(2)
    if quantity_midpoint == 0:
        raise ValueError("arc elasticity is undefined when both quantities are zero")
    price_midpoint = (first.price + second.price) / Decimal(2)
    return ((second.quantity - first.quantity) / quantity_midpoint) / ((second.price - first.price) / price_midpoint)


def project_demand(
    base_price: Decimal, base_quantity: Decimal, elasticity: Decimal,
    scenario_prices: Sequence[Decimal], base_source: DemandSource, elasticity_source: DemandSource,
) -> tuple[DemandProjection, ...]:
    """Project quantities under Q(P)=Q0*(P/P0)^epsilon, using Decimal math."""
    _price_quantity(base_price, base_quantity, "base")
    _finite_decimal(elasticity, "elasticity")
    if abs(elasticity) > _MAX_ABS_ELASTICITY:
        raise ValueError(f"absolute elasticity must not exceed {_MAX_ABS_ELASTICITY}")
    if not isinstance(base_source, DemandSource) or not isinstance(elasticity_source, DemandSource):
        raise ValueError("base_source and elasticity_source must be observed or synthetic")
    if not scenario_prices:
        raise ValueError("at least one scenario price is required")
    if len(scenario_prices) > 100:
        raise ValueError("at most 100 scenario prices are supported")
    projections = []
    for index, price in enumerate(scenario_prices):
        _finite_decimal(price, f"scenario price {index}")
        if price < _MIN_INPUT or price > _MAX_INPUT:
            raise ValueError(f"scenario price {index} must be between {_MIN_INPUT} and {_MAX_INPUT}")
        try:
            with localcontext() as context:
                context.prec = 34
                ratio = price / base_price
                if ratio > _MAX_PRICE_RATIO or ratio < Decimal(1) / _MAX_PRICE_RATIO:
                    raise ValueError(f"scenario price ratio must be between 1/{_MAX_PRICE_RATIO} and {_MAX_PRICE_RATIO}")
                quantity = base_quantity * (ratio ** elasticity)
        except (DecimalException, OverflowError) as exc:
            raise ValueError("scenario produced an invalid or out-of-range demand quantity") from exc
        if not quantity.is_finite():
            raise ValueError("scenario produced a non-finite demand quantity")
        if quantity > _MAX_INPUT:
            raise ValueError(f"scenario demand quantity must not exceed {_MAX_INPUT}")
        projections.append(DemandProjection(price, quantity, base_source, elasticity_source))
    return tuple(projections)
