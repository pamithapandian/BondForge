"""Pydantic contracts for Phase 4 risk analytics endpoints."""
from decimal import Decimal
from typing import Literal

from pydantic import Field

from bondforge.domain.pricing.compounding import CompoundingConvention
from bondforge.schemas.pricing import CurrencyCode, PricingRequestBase


class AnalyticsRequest(PricingRequestBase):
    yield_rate: Decimal
    bump_size_bps: Decimal = Field(default=Decimal("1"), gt=0, description="Central finite-difference bump in basis points")


class SensitivityRequest(AnalyticsRequest):
    yield_shocks_bps: tuple[Decimal, ...] | None = Field(default=None, min_length=1, max_length=101)


from pydantic import BaseModel


class DurationResponse(BaseModel):
    currency: CurrencyCode
    price_unit: Literal["currency_amount"] = "currency_amount"
    dirty_price: Decimal
    clean_price: Decimal
    accrued_interest: Decimal
    yield_rate: Decimal
    compounding: CompoundingConvention
    macaulay_duration: Decimal
    modified_duration: Decimal
    duration_unit: Literal["years"] = "years"
    cash_flow_count: int


class ConvexityResponse(BaseModel):
    currency: CurrencyCode
    price_unit: Literal["currency_amount"] = "currency_amount"
    dirty_price: Decimal
    clean_price: Decimal
    accrued_interest: Decimal
    yield_rate: Decimal
    compounding: CompoundingConvention
    convexity: Decimal
    convexity_unit: Literal["years_squared_per_yield_unit_squared"] = "years_squared_per_yield_unit_squared"
    cash_flow_count: int


class DV01Response(BaseModel):
    currency: CurrencyCode
    price_unit: Literal["currency_amount"] = "currency_amount"
    dirty_price: Decimal
    yield_rate: Decimal
    compounding: CompoundingConvention
    dv01: Decimal
    signed_pv01: Decimal
    bump_size_bps: Decimal
    duration_approximation: Decimal
    signed_duration_approximation: Decimal
    dv01_unit: Literal["currency_amount_per_basis_point"] = "currency_amount_per_basis_point"


class SensitivityScenarioResponse(BaseModel):
    yield_shock_bps: Decimal
    new_yield: Decimal
    status: Literal["valid", "invalid_yield"]
    dirty_price: Decimal | None
    clean_price: Decimal | None
    accrued_interest: Decimal | None
    price_change: Decimal | None
    absolute_price_change: Decimal | None
    percentage_price_change: Decimal | None
    error: str | None = None


class SensitivityResponse(BaseModel):
    currency: CurrencyCode
    price_unit: Literal["currency_amount"] = "currency_amount"
    base_yield: Decimal
    base_dirty_price: Decimal
    base_clean_price: Decimal
    base_accrued_interest: Decimal
    percentage_change_unit: Literal["percent"] = "percent"
    scenarios: tuple[SensitivityScenarioResponse, ...]


class RiskSummaryResponse(BaseModel):
    currency: CurrencyCode
    price_unit: Literal["currency_amount"] = "currency_amount"
    dirty_price: Decimal
    clean_price: Decimal
    accrued_interest: Decimal
    yield_rate: Decimal
    compounding: CompoundingConvention
    macaulay_duration: Decimal
    modified_duration: Decimal
    duration_unit: Literal["years"] = "years"
    convexity: Decimal
    convexity_unit: Literal["years_squared_per_yield_unit_squared"] = "years_squared_per_yield_unit_squared"
    dv01: Decimal
    signed_pv01: Decimal
    dv01_unit: Literal["currency_amount_per_basis_point"] = "currency_amount_per_basis_point"
    bump_size_bps: Decimal
    duration_approximation: Decimal
    signed_duration_approximation: Decimal
    percentage_change_unit: Literal["percent"] = "percent"
    scenarios: tuple[SensitivityScenarioResponse, ...]

