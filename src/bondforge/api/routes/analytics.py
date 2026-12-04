"""HTTP endpoints for duration, convexity, DV01, and scenario risk."""
from decimal import Decimal, DecimalException

from fastapi import APIRouter, HTTPException

from bondforge.domain.analytics.convexity import convexity_from_pricing
from bondforge.domain.analytics.duration import duration_from_pricing
from bondforge.domain.analytics.dv01 import dv01_from_base
from bondforge.domain.analytics.risk_summary import calculate_risk_summary
from bondforge.domain.analytics.sensitivity import calculate_sensitivity
from bondforge.domain.pricing.bond_pricing import price_bond
from bondforge.schemas.analytics import (
    AnalyticsRequest,
    ConvexityResponse,
    DV01Response,
    DurationResponse,
    RiskSummaryResponse,
    SensitivityRequest,
    SensitivityResponse,
    SensitivityScenarioResponse,
)

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


def _raise_analytics_error(exc: Exception) -> None:
    raise HTTPException(status_code=422, detail=str(exc)) from exc


def _base_price(request: AnalyticsRequest):
    return price_bond(request.bond.to_domain(), request.yield_rate, request.compounding, request.calendar())


@router.post("/duration", response_model=DurationResponse, summary="Calculate Macaulay and modified duration")
def duration(request: AnalyticsRequest) -> DurationResponse:
    try:
        base = _base_price(request)
        result = duration_from_pricing(base, request.yield_rate, request.compounding)
        return DurationResponse(currency=request.currency, dirty_price=base.dirty_price, clean_price=base.clean_price,
            accrued_interest=base.accrued_interest, yield_rate=request.yield_rate, compounding=request.compounding,
            macaulay_duration=result.macaulay_duration, modified_duration=result.modified_duration,
            cash_flow_count=result.cash_flow_count)
    except (ValueError, DecimalException) as exc:
        _raise_analytics_error(exc)


@router.post("/convexity", response_model=ConvexityResponse, summary="Calculate bond convexity")
def convexity(request: AnalyticsRequest) -> ConvexityResponse:
    try:
        base = _base_price(request)
        result = convexity_from_pricing(base, request.yield_rate, request.compounding)
        return ConvexityResponse(currency=request.currency, dirty_price=base.dirty_price, clean_price=base.clean_price,
            accrued_interest=base.accrued_interest, yield_rate=request.yield_rate, compounding=request.compounding,
            convexity=result.convexity, cash_flow_count=result.cash_flow_count)
    except (ValueError, DecimalException) as exc:
        _raise_analytics_error(exc)


@router.post("/dv01", response_model=DV01Response, summary="Calculate DV01 and signed PV01")
def dv01(request: AnalyticsRequest) -> DV01Response:
    try:
        base = _base_price(request)
        result = dv01_from_base(request.bond.to_domain(), request.yield_rate, request.compounding, base,
            request.bump_size_bps / Decimal(10000), request.calendar())
        return DV01Response(currency=request.currency, dirty_price=base.dirty_price, yield_rate=request.yield_rate,
            compounding=request.compounding, dv01=result.dv01, signed_pv01=result.signed_pv01,
            bump_size_bps=request.bump_size_bps, duration_approximation=result.duration_approximation,
            signed_duration_approximation=result.signed_duration_approximation)
    except (ValueError, DecimalException) as exc:
        _raise_analytics_error(exc)


@router.post("/sensitivity", response_model=SensitivityResponse, summary="Calculate yield-shock price sensitivities")
def sensitivity(request: SensitivityRequest) -> SensitivityResponse:
    try:
        result = calculate_sensitivity(request.bond.to_domain(), request.yield_rate, request.compounding,
            request.yield_shocks_bps, request.calendar())
        return SensitivityResponse(currency=request.currency, base_yield=result.base_yield,
            base_dirty_price=result.base_dirty_price, base_clean_price=result.base_clean_price,
            base_accrued_interest=result.base_accrued_interest,
            scenarios=tuple(SensitivityScenarioResponse(**scenario.__dict__) for scenario in result.scenarios))
    except (ValueError, DecimalException) as exc:
        _raise_analytics_error(exc)


@router.post("/risk-summary", response_model=RiskSummaryResponse, summary="Calculate the complete bond risk summary")
def risk_summary(request: SensitivityRequest) -> RiskSummaryResponse:
    try:
        result = calculate_risk_summary(request.bond.to_domain(), request.yield_rate, request.compounding,
            request.calendar(), request.yield_shocks_bps, request.bump_size_bps / Decimal(10000))
        return RiskSummaryResponse(currency=request.currency, dirty_price=result.dirty_price,
            clean_price=result.clean_price, accrued_interest=result.accrued_interest, yield_rate=result.yield_rate,
            compounding=request.compounding, macaulay_duration=result.duration.macaulay_duration,
            modified_duration=result.duration.modified_duration, convexity=result.convexity.convexity,
            dv01=result.dv01.dv01, signed_pv01=result.dv01.signed_pv01, bump_size_bps=result.dv01.bump_size_basis_points,
            duration_approximation=result.dv01.duration_approximation,
            signed_duration_approximation=result.dv01.signed_duration_approximation,
            scenarios=tuple(SensitivityScenarioResponse(**scenario.__dict__) for scenario in result.sensitivity.scenarios))
    except (ValueError, DecimalException) as exc:
        _raise_analytics_error(exc)



