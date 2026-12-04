"""Forward rates implied by discount factor ratios."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, localcontext
from enum import Enum

from bondforge.domain.conventions.day_count import year_fraction
from bondforge.domain.market_data.discount_factors import curve_discount_factor
from bondforge.domain.market_data.models import ZeroCurve


class ForwardCompounding(str, Enum):
    CONTINUOUS = "continuous"
    SIMPLE = "simple"


@dataclass(frozen=True)
class ForwardRateResult:
    start_date: date
    end_date: date
    accrual_fraction: Decimal
    start_discount_factor: Decimal
    end_discount_factor: Decimal
    compounding: ForwardCompounding
    forward_rate: Decimal


def calculate_forward_rate(curve: ZeroCurve, start_date: date, end_date: date,
                           compounding: ForwardCompounding = ForwardCompounding.CONTINUOUS) -> ForwardRateResult:
    if start_date < curve.valuation_date or end_date <= start_date:
        raise ValueError("forward interval must satisfy valuation_date <= start_date < end_date")
    if not isinstance(compounding, ForwardCompounding):
        raise ValueError("forward compounding must be continuous or simple")
    alpha = year_fraction(start_date, end_date, curve.day_count)
    if alpha <= 0:
        raise ValueError("forward accrual fraction must be positive")
    df1, df2 = curve_discount_factor(curve, start_date), curve_discount_factor(curve, end_date)
    with localcontext() as context:
        context.prec = 34
        ratio = df1 / df2
        rate = ratio.ln() / alpha if compounding is ForwardCompounding.CONTINUOUS else (ratio - Decimal(1)) / alpha
    if not rate.is_finite():
        raise ValueError("forward rate calculation produced a non-finite result")
    return ForwardRateResult(start_date, end_date, alpha, df1, df2, compounding, rate)
