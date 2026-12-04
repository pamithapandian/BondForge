"""Curve lookup and visualization-ready analytics."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, localcontext

from bondforge.domain.market_data.discount_factors import curve_discount_factor
from bondforge.domain.market_data.interpolation import interpolate_zero_rate
from bondforge.domain.market_data.models import ZeroCurve


@dataclass(frozen=True)
class CurvePoint:
    maturity_date: date
    time_to_maturity: Decimal
    zero_rate: Decimal | None
    discount_factor: Decimal


@dataclass(frozen=True)
class CurveNodeAnalytics:
    maturity_date: date
    time_to_maturity: Decimal
    zero_rate: Decimal
    discount_factor: Decimal
    slope_from_previous: Decimal | None
    continuous_forward_from_previous: Decimal | None


def curve_point(curve: ZeroCurve, maturity_date: date) -> CurvePoint:
    if maturity_date == curve.valuation_date:
        return CurvePoint(maturity_date, Decimal(0), None, Decimal(1))
    return CurvePoint(maturity_date, curve.time_to(maturity_date),
                      interpolate_zero_rate(curve, maturity_date), curve_discount_factor(curve, maturity_date))


def curve_analytics(curve: ZeroCurve) -> tuple[CurveNodeAnalytics, ...]:
    output: list[CurveNodeAnalytics] = []
    previous: tuple[Decimal, Decimal, Decimal] | None = None
    for node in curve.nodes:
        time = curve.time_to(node.maturity_date)
        with localcontext() as context:
            context.prec = 34
            slope = None if previous is None else (node.zero_rate - previous[1]) / (time - previous[0])
            factor = curve_discount_factor(curve, node.maturity_date)
            forward = None if previous is None else (previous[2] / factor).ln() / (time - previous[0])
        output.append(CurveNodeAnalytics(node.maturity_date, time, node.zero_rate, factor, slope, forward))
        previous = time, node.zero_rate, factor
    return tuple(output)
