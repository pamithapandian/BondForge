"""Pydantic request and response models for bond pricing routes."""
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, StringConstraints
from typing_extensions import Annotated

from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.models import (
    BondTerms,
    BusinessDayConvention,
    CouponFrequency,
    DayCountConvention,
    StubType,
)
from bondforge.domain.pricing.compounding import CompoundingConvention


CurrencyCode = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]


class BondTermsRequest(BaseModel):
    issue_date: date
    settlement_date: date
    maturity_date: date
    coupon_frequency: CouponFrequency
    coupon_rate: Decimal = Field(ge=0, description="Annual coupon as a decimal rate; 5% is 0.05")
    face_value: Decimal = Field(gt=0)
    day_count: DayCountConvention
    business_day_convention: BusinessDayConvention
    first_coupon_date: date | None = None
    last_coupon_date: date | None = None
    stub_type: StubType = StubType.SHORT_FIRST
    end_of_month: bool | None = None

    def to_domain(self) -> BondTerms:
        return BondTerms(**self.model_dump())


class PricingRequestBase(BaseModel):
    bond: BondTermsRequest
    currency: CurrencyCode
    holiday_dates: tuple[date, ...] = ()
    weekend_days: frozenset[int] = frozenset({5, 6})
    compounding: CompoundingConvention

    def calendar(self) -> HolidayCalendar:
        return HolidayCalendar(frozenset(self.holiday_dates), self.weekend_days)


class PriceRequest(PricingRequestBase):
    yield_rate: Decimal


class YieldRequest(PricingRequestBase):
    market_dirty_price: Decimal = Field(gt=0)
    solver_tolerance: Decimal = Field(default=Decimal("1e-12"), gt=0)
    max_iterations: int = Field(default=100, ge=1, le=1000)
    lower_yield_bound: Decimal | None = None
    upper_yield_bound: Decimal = Decimal("10")


class CashFlowPVResponse(BaseModel):
    payment_date: date
    cash_flow_amount: Decimal
    time_years: Decimal
    discount_factor: Decimal
    present_value: Decimal


class PriceResponse(BaseModel):
    currency: CurrencyCode
    price_unit: Literal["currency_amount"] = "currency_amount"
    dirty_price: Decimal
    clean_price: Decimal
    accrued_interest: Decimal
    present_value_breakdown: tuple[CashFlowPVResponse, ...]


class YieldResponse(PriceResponse):
    yield_rate: Decimal
    convergence_status: Literal["converged"] = "converged"
    iteration_count: int
    repriced_dirty_price: Decimal
    pricing_difference: Decimal



