"""Curve discount factors using the selected zero-rate convention."""
from decimal import Decimal, DecimalException, localcontext

from bondforge.domain.market_data.interpolation import interpolate_log_discount_factor
from bondforge.domain.market_data.models import InterpolationMethod, ZeroCurve
from bondforge.domain.pricing.compounding import discount_factor


def node_discount_factor(curve: ZeroCurve, node_index: int) -> Decimal:
    node = curve.nodes[node_index]
    time = curve.time_to(node.maturity_date)
    result = discount_factor(node.zero_rate, time, curve.compounding)
    if not result.is_finite() or result <= 0:
        raise ValueError("curve node produced a non-positive or non-finite discount factor")
    return result


def curve_discount_factor(curve: ZeroCurve, maturity_date) -> Decimal:
    if maturity_date == curve.valuation_date:
        return Decimal(1)
    if maturity_date < curve.valuation_date:
        raise ValueError("requested date must not precede curve valuation_date")
    if maturity_date < curve.nodes[0].maturity_date or maturity_date > curve.nodes[-1].maturity_date:
        raise ValueError("requested maturity is outside the supported curve node range")
    if curve.interpolation is InterpolationMethod.LINEAR_LOG_DISCOUNT_FACTOR:
        with localcontext() as context:
            context.prec = 34
            factor = interpolate_log_discount_factor(curve, maturity_date).exp()
    else:
        from bondforge.domain.market_data.interpolation import interpolate_zero_rate
        factor = discount_factor(interpolate_zero_rate(curve, maturity_date), curve.time_to(maturity_date), curve.compounding)
    if not factor.is_finite() or factor <= 0:
        raise ValueError("discount factor must be finite and positive")
    return factor
