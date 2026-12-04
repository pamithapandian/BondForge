"""Market-data curve validation, lookup, analytics, and forward-rate endpoints."""
from decimal import DecimalException

from fastapi import APIRouter, HTTPException

from bondforge.domain.market_data.forward_rates import ForwardCompounding, calculate_forward_rate
from bondforge.domain.market_data.yield_curve import curve_analytics, curve_point
from bondforge.domain.pricing.curve_pricing import price_bond_from_curve
from bondforge.schemas.market_data import (
    CurveAnalyticsRequest, CurveAnalyticsResponse, CurveBondPricingRequest,
    CurveBondPricingResponse, CurveCashFlowPVResponse, CurveNodeResponse,
    CurveQueryRequest, CurveQueryResponse, CurveRequest, CurveResponse,
    ForwardRateRequest, ForwardRateResponse,
)

router = APIRouter(prefix="/api/v1/market-data", tags=["market-data"])
curve_pricing_router = APIRouter(prefix="/api/v1/pricing", tags=["pricing"])


def _curve_response(curve_request: CurveRequest) -> CurveResponse:
    curve = curve_request.to_domain()
    rows = curve_analytics(curve)
    return CurveResponse(curve_id=curve.curve_id, currency=curve.currency, valuation_date=curve.valuation_date,
        compounding=curve.compounding, day_count=curve.day_count, interpolation=curve.interpolation,
        source_id=curve.source_id, synthetic=curve.source_id == "synthetic_demo",
        nodes=tuple(CurveNodeResponse(**row.__dict__) for row in rows))


@router.post("/curves", response_model=CurveResponse, summary="Validate and return a zero curve")
def create_curve(request: CurveRequest) -> CurveResponse:
    try:
        return _curve_response(request)
    except (ValueError, DecimalException) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/curves/query", response_model=CurveQueryResponse, summary="Query zero rates and discount factors")
def query_curve(request: CurveQueryRequest) -> CurveQueryResponse:
    try:
        curve = request.curve.to_domain()
        points = tuple(CurveNodeResponse(maturity_date=point.maturity_date,
            time_to_maturity=point.time_to_maturity, zero_rate=point.zero_rate,
            discount_factor=point.discount_factor) for point in
            (curve_point(curve, day) for day in request.maturity_dates))
        return CurveQueryResponse(curve_id=curve.curve_id, currency=curve.currency, points=points)
    except (ValueError, DecimalException) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/forward-rates", response_model=ForwardRateResponse, summary="Calculate a discount-curve forward rate")
def forward_rate(request: ForwardRateRequest) -> ForwardRateResponse:
    try:
        curve = request.curve.to_domain()
        result = calculate_forward_rate(curve, request.start_date, request.end_date,
                                        ForwardCompounding(request.compounding))
        return ForwardRateResponse(currency=curve.currency, **result.__dict__)
    except (ValueError, DecimalException) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/curves/analytics", response_model=CurveAnalyticsResponse, summary="Return curve node slopes and visualization data")
def analyze_curve(request: CurveAnalyticsRequest) -> CurveAnalyticsResponse:
    try:
        return CurveAnalyticsResponse(**_curve_response(request.curve).__dict__)
    except (ValueError, DecimalException) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@curve_pricing_router.post("/curve-based", response_model=CurveBondPricingResponse,
             summary="Price a fixed-rate bond using a zero discount curve")
def curve_based_price(request: CurveBondPricingRequest) -> CurveBondPricingResponse:
    try:
        result = price_bond_from_curve(request.bond.to_domain(), request.curve.to_domain(),
                                       request.currency, request.calendar())
        return CurveBondPricingResponse(currency=result.currency, valuation_date=result.valuation_date,
            settlement_date=result.settlement_date, dirty_price=result.dirty_price,
            clean_price=result.clean_price, accrued_interest=result.accrued_interest,
            present_value_breakdown=tuple(CurveCashFlowPVResponse(**item.__dict__)
                                          for item in result.cash_flow_present_values))
    except (ValueError, DecimalException) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
