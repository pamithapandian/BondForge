"""Deterministic synthetic curves for examples and tests; never live market quotes."""
from datetime import date
from decimal import Decimal

from bondforge.domain.market_data.models import CurveNode, InterpolationMethod, MarketInstrumentType, ZeroCurve
from bondforge.domain.models import DayCountConvention
from bondforge.domain.pricing.compounding import CompoundingConvention


SYNTHETIC_SHAPES: dict[str, tuple[Decimal, ...]] = {
    "upward": tuple(map(Decimal, ("0.020", "0.025", "0.030", "0.035"))),
    "flat": tuple(map(Decimal, ("0.030", "0.030", "0.030", "0.030"))),
    "inverted": tuple(map(Decimal, ("0.040", "0.035", "0.030", "0.025"))),
}


def synthetic_curve(shape: str = "upward", currency: str = "USD", valuation_date: date = date(2025, 1, 2),
                    compounding: CompoundingConvention = CompoundingConvention.CONTINUOUS,
                    day_count: DayCountConvention = DayCountConvention.ACT_365_FIXED,
                    interpolation: InterpolationMethod = InterpolationMethod.LINEAR_ZERO) -> ZeroCurve:
    if shape not in SYNTHETIC_SHAPES:
        raise ValueError("shape must be upward, flat, or inverted")
    from datetime import timedelta
    maturities = (90, 180, 365, 730)
    nodes = tuple(CurveNode(valuation_date + timedelta(days=days), rate,
                            instrument_type=MarketInstrumentType.ZERO_RATE,
                            instrument_id=f"synthetic-{days}d", source_id="synthetic_demo")
                  for days, rate in zip(maturities, SYNTHETIC_SHAPES[shape]))
    return ZeroCurve(f"synthetic-{currency.lower()}-{shape}", currency, valuation_date, nodes,
                     compounding, day_count, interpolation, source_id="synthetic_demo")
