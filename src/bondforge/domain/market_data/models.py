"""Market data value objects. Rates are annual Decimal fractions (0.05 means 5%)."""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
import re

from bondforge.domain.models import DayCountConvention
from bondforge.domain.pricing.compounding import CompoundingConvention


class MarketInstrumentType(str, Enum):
    DEPOSIT = "deposit"
    GOVERNMENT_BOND = "government_bond"
    SWAP = "swap"
    ZERO_RATE = "zero_rate"


class InterpolationMethod(str, Enum):
    LINEAR_ZERO = "linear_zero"
    LINEAR_LOG_DISCOUNT_FACTOR = "linear_log_discount_factor"


@dataclass(frozen=True)
class CurveNode:
    maturity_date: date
    zero_rate: Decimal
    instrument_type: MarketInstrumentType = MarketInstrumentType.ZERO_RATE
    instrument_id: str | None = None
    tenor: str | None = None
    source_id: str | None = None
    quoted_rate: Decimal | None = None
    rate_unit: str = "decimal"
    timestamp: datetime | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.maturity_date, date):
            raise ValueError("maturity_date must be a date")
        if not isinstance(self.zero_rate, Decimal) or not self.zero_rate.is_finite():
            raise ValueError("zero_rate must be a finite Decimal annual rate")
        if not isinstance(self.instrument_type, MarketInstrumentType):
            raise ValueError("instrument_type must be a MarketInstrumentType")
        if self.rate_unit != "decimal":
            raise ValueError("rate_unit must be 'decimal'; 0.05 represents 5 percent")
        if self.quoted_rate is not None and (not isinstance(self.quoted_rate, Decimal) or not self.quoted_rate.is_finite()):
            raise ValueError("quoted_rate must be a finite Decimal")


@dataclass(frozen=True)
class ZeroCurve:
    curve_id: str
    currency: str
    valuation_date: date
    nodes: tuple[CurveNode, ...]
    compounding: CompoundingConvention
    day_count: DayCountConvention
    interpolation: InterpolationMethod = InterpolationMethod.LINEAR_ZERO
    source_id: str = "user_supplied"
    timestamp: datetime | None = None
    market_data_id: str | None = None

    def __post_init__(self) -> None:
        if not self.curve_id or not isinstance(self.curve_id, str):
            raise ValueError("curve_id must be a non-empty string")
        if not re.fullmatch(r"[A-Z]{3}", self.currency or ""):
            raise ValueError("currency must be a three-letter uppercase ISO-style code")
        if not isinstance(self.valuation_date, date):
            raise ValueError("valuation_date must be a date")
        if not self.nodes:
            raise ValueError("curve must contain at least one node")
        if not isinstance(self.compounding, CompoundingConvention):
            raise ValueError("compounding must be a CompoundingConvention")
        if not isinstance(self.day_count, DayCountConvention):
            raise ValueError("day_count must be a DayCountConvention")
        if not isinstance(self.interpolation, InterpolationMethod):
            raise ValueError("interpolation must be an InterpolationMethod")
        maturities = tuple(node.maturity_date for node in self.nodes)
        if any(maturity <= self.valuation_date for maturity in maturities):
            raise ValueError("all curve node maturities must be after valuation_date")
        if maturities != tuple(sorted(maturities)):
            raise ValueError("curve nodes must be supplied in strictly increasing maturity order")
        if len(set(maturities)) != len(maturities):
            raise ValueError("curve node maturities must be unique")
        instrument_types = {node.instrument_type for node in self.nodes}
        if len(instrument_types) != 1:
            raise ValueError("curve nodes must use one consistent market instrument type")
        if self.day_count is DayCountConvention.ACT_ACT_ICMA:
            raise ValueError("ACT/ACT ICMA requires coupon reference periods and cannot define zero-curve time")
        from bondforge.domain.pricing.compounding import discount_factor
        for node in self.nodes:
            factor = discount_factor(node.zero_rate, self.time_to(node.maturity_date), self.compounding)
            if not factor.is_finite() or factor <= 0:
                raise ValueError("every curve node must produce a finite, positive discount factor")

    def time_to(self, maturity_date: date) -> Decimal:
        from bondforge.domain.conventions.day_count import year_fraction

        if maturity_date < self.valuation_date:
            raise ValueError("requested date must not precede curve valuation_date")
        return year_fraction(self.valuation_date, maturity_date, self.day_count)
