"""Pricing and yield API routes."""
from decimal import DecimalException

from fastapi import APIRouter, HTTPException

from bondforge.domain.pricing.bond_pricing import BondPriceResult, price_bond
from bondforge.domain.pricing.errors import YieldBracketError, YieldConvergenceError
from bondforge.domain.pricing.yield_solver import solve_yield
from bondforge.schemas.pricing import (
    CashFlowPVResponse,
    PriceRequest,
    PriceResponse,
    YieldRequest,
    YieldResponse,
)

router = APIRouter(prefix="/api/v1/pricing", tags=["pricing"])


def _price_response(currency: str, result: BondPriceResult) -> PriceResponse:
    return PriceResponse(
        currency=currency,
        dirty_price=result.dirty_price,
        clean_price=result.clean_price,
        accrued_interest=result.accrued_interest,
        present_value_breakdown=tuple(CashFlowPVResponse(**item.__dict__) for item in result.cash_flow_present_values),
    )


@router.post("/price", response_model=PriceResponse, summary="Price a fixed-rate bond from yield")
def price_from_yield(request: PriceRequest) -> PriceResponse:
    try:
        result = price_bond(request.bond.to_domain(), request.yield_rate, request.compounding, request.calendar())
        return _price_response(request.currency, result)
    except (ValueError, DecimalException) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/yield", response_model=YieldResponse, summary="Solve bond yield from market dirty price")
def yield_from_price(request: YieldRequest) -> YieldResponse:
    try:
        solution = solve_yield(
            request.bond.to_domain(), request.market_dirty_price, request.compounding,
            tolerance=request.solver_tolerance, max_iterations=request.max_iterations,
            lower_bound=request.lower_yield_bound, upper_bound=request.upper_yield_bound,
            calendar=request.calendar(),
        )
    except YieldConvergenceError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (ValueError, DecimalException) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    base = _price_response(request.currency, solution.pricing)
    return YieldResponse(
        **base.model_dump(), yield_rate=solution.yield_rate,
        iteration_count=solution.iterations,
        repriced_dirty_price=solution.repriced_dirty_price,
        pricing_difference=solution.pricing_difference,
    )

