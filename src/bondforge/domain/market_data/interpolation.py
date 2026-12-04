"""Interpolation of zero rates or log discount factors without extrapolation."""
from decimal import Decimal, localcontext

from datetime import date

from bondforge.domain.market_data.models import InterpolationMethod, ZeroCurve


def _node_times(curve: ZeroCurve) -> tuple[Decimal, ...]:
    return tuple(curve.time_to(node.maturity_date) for node in curve.nodes)


def interpolate_zero_rate(curve: ZeroCurve, maturity_date: date) -> Decimal:
    """Look up a zero rate; exact nodes are preserved and unsupported extrapolation rejected."""
    if maturity_date == curve.valuation_date:
        raise ValueError("zero rate at valuation_date is undefined")
    target = curve.time_to(maturity_date)
    times = _node_times(curve)
    if maturity_date < curve.nodes[0].maturity_date or maturity_date > curve.nodes[-1].maturity_date:
        raise ValueError("requested maturity is outside the supported curve node range")
    for node, time in zip(curve.nodes, times):
        if maturity_date == node.maturity_date:
            return node.zero_rate
    for index in range(len(times) - 1):
        if times[index] < target < times[index + 1]:
            with localcontext() as context:
                context.prec = 34
                weight = (target - times[index]) / (times[index + 1] - times[index])
                if curve.interpolation is InterpolationMethod.LINEAR_ZERO:
                    left, right = curve.nodes[index].zero_rate, curve.nodes[index + 1].zero_rate
                else:
                    log_df = interpolate_log_discount_factor(curve, maturity_date)
                    return _rate_from_log_df(curve, target, log_df)
                return left + weight * (right - left)
    raise ValueError("unable to interpolate requested maturity")


def _rate_from_log_df(curve: ZeroCurve, time: Decimal, log_df: Decimal) -> Decimal:
    periods = curve.compounding.periods_per_year
    if periods is None:
        return -log_df / time
    with localcontext() as context:
        context.prec = 34
        return Decimal(periods) * ((-log_df / (Decimal(periods) * time)).exp() - Decimal(1))


def interpolate_log_discount_factor(curve: ZeroCurve, maturity_date) -> Decimal:
    """Return interpolated ln(DF); this is the primitive for log-DF interpolation."""
    if maturity_date == curve.valuation_date:
        return Decimal(0)
    if maturity_date < curve.nodes[0].maturity_date or maturity_date > curve.nodes[-1].maturity_date:
        raise ValueError("requested maturity is outside the supported curve node range")
    for index, node in enumerate(curve.nodes):
        if maturity_date == node.maturity_date:
            from bondforge.domain.market_data.discount_factors import node_discount_factor
            with localcontext() as context:
                context.prec = 34
                return node_discount_factor(curve, index).ln()
    target = curve.time_to(maturity_date)
    times = _node_times(curve)
    for index in range(len(times) - 1):
        if times[index] < target < times[index + 1]:
            from bondforge.domain.market_data.discount_factors import node_discount_factor
            with localcontext() as context:
                context.prec = 34
                weight = (target - times[index]) / (times[index + 1] - times[index])
                left = node_discount_factor(curve, index).ln()
                right = node_discount_factor(curve, index + 1).ln()
                return left + weight * (right - left)
    raise ValueError("unable to interpolate requested maturity")
