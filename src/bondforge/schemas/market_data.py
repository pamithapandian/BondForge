"""Validated market-data and curve API payloads."""
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, StringConstraints
from typing_extensions import Annotated

from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.market_data.models import CurveNode, InterpolationMethod, MarketInstrumentType, ZeroCurve
from bondforge.domain.models import DayCountConvention
from bondforge.domain.pricing.compounding import CompoundingConvention
from bondforge.schemas.pricing import BondTermsRequest

CurrencyCode = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]


class CurveNodeRequest(BaseModel):
    maturity_date: date
    zero_rate: Decimal = Field(description="Annual rate as a decimal fraction; 0.05 means 5%")
    instrument_type: MarketInstrumentType = MarketInstrumentType.ZERO_RATE
    instrument_id: str | None = None
    tenor: str | None = None
    source_id: str | None = None
    quoted_rate: Decimal | None = None
    rate_unit: Literal["decimal"] = "decimal"
    timestamp: datetime | None = None

    def to_domain(self) -> CurveNode:
        return CurveNode(**self.model_dump())


class CurveRequest(BaseModel):
    curve_id: str = Field(min_length=1)
    currency: CurrencyCode
    valuation_date: date
    nodes: tuple[CurveNodeRequest, ...]
    compounding: CompoundingConvention
    day_count: DayCountConvention
    interpolation: InterpolationMethod = InterpolationMethod.LINEAR_ZERO
    source_id: str = "user_supplied"
    timestamp: datetime | None = None
    market_data_id: str | None = None

    def to_domain(self) -> ZeroCurve:
        return ZeroCurve(self.curve_id, self.currency, self.valuation_date,
                         tuple(node.to_domain() for node in self.nodes), self.compounding,
                         self.day_count, self.interpolation, self.source_id,
                         self.timestamp, self.market_data_id)


class CurveNodeResponse(BaseModel):
    maturity_date: date
    time_to_maturity: Decimal
    zero_rate: Decimal | None
    discount_factor: Decimal
    slope_from_previous: Decimal | None = None
    continuous_forward_from_previous: Decimal | None = None


class CurveResponse(BaseModel):
    curve_id: str
    currency: CurrencyCode
    valuation_date: date
    compounding: CompoundingConvention
    day_count: DayCountConvention
    interpolation: InterpolationMethod
    source_id: str
    synthetic: bool = False
    nodes: tuple[CurveNodeResponse, ...]


class CurveQueryRequest(BaseModel):
    curve: CurveRequest
    maturity_dates: tuple[date, ...] = Field(min_length=1)


class CurveQueryResponse(BaseModel):
    curve_id: str
    currency: CurrencyCode
    points: tuple[CurveNodeResponse, ...]


class ForwardRateRequest(BaseModel):
    curve: CurveRequest
    start_date: date
    end_date: date
    compounding: Literal["continuous", "simple"] = "continuous"


class ForwardRateResponse(BaseModel):
    currency: CurrencyCode
    start_date: date
    end_date: date
    accrual_fraction: Decimal
    start_discount_factor: Decimal
    end_discount_factor: Decimal
    compounding: Literal["continuous", "simple"]
    forward_rate: Decimal
    rate_unit: Literal["decimal_annual"] = "decimal_annual"


class CurveAnalyticsRequest(BaseModel):
    curve: CurveRequest


class CurveAnalyticsResponse(CurveResponse):
    pass


class CurveBondPricingRequest(BaseModel):
    bond: BondTermsRequest
    currency: CurrencyCode
    curve: CurveRequest
    holiday_dates: tuple[date, ...] = ()
    weekend_days: frozenset[int] = frozenset({5, 6})

    def calendar(self) -> HolidayCalendar:
        return HolidayCalendar(frozenset(self.holiday_dates), self.weekend_days)


class CurveCashFlowPVResponse(BaseModel):
    payment_date: date
    cash_flow_amount: Decimal
    curve_discount_factor: Decimal
    settlement_relative_discount_factor: Decimal
    present_value: Decimal


class CurveBondPricingResponse(BaseModel):
    currency: CurrencyCode
    valuation_date: date
    settlement_date: date
    price_unit: Literal["currency_amount"] = "currency_amount"
    dirty_price: Decimal
    clean_price: Decimal
    accrued_interest: Decimal
    present_value_breakdown: tuple[CurveCashFlowPVResponse, ...]
