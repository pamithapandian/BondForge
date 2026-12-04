"""Scenario-based demand response API, distinct from bond yield sensitivity."""
from fastapi import APIRouter, HTTPException

from bondforge.domain.demand.elasticity import DemandObservation, arc_price_elasticity, project_demand
from bondforge.schemas.demand import (
    ArcElasticityRequest, ArcElasticityResponse, DemandProjectionResponse,
    DemandScenarioRequest, DemandScenarioResponse,
)

router = APIRouter(prefix="/api/v1/demand", tags=["demand response scenarios"])


@router.post("/scenarios", response_model=DemandScenarioResponse,
             summary="Project explicitly assumed or supplied demand across prices")
def demand_scenarios(request: DemandScenarioRequest) -> DemandScenarioResponse:
    try:
        projections = project_demand(request.base_price, request.base_quantity, request.elasticity,
                                     request.scenario_prices, request.base_source, request.elasticity_source)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return DemandScenarioResponse(base_price=request.base_price, base_quantity=request.base_quantity,
        elasticity=request.elasticity, base_source=request.base_source, elasticity_source=request.elasticity_source,
        projections=tuple(DemandProjectionResponse(price=row.price, quantity=row.quantity, base_source=row.base_source, elasticity_source=row.elasticity_source)
                          for row in projections))


@router.post("/arc-elasticity", response_model=ArcElasticityResponse,
             summary="Calculate midpoint arc elasticity from two supplied observations")
def arc_elasticity(request: ArcElasticityRequest) -> ArcElasticityResponse:
    first = DemandObservation(request.first_price, request.first_quantity)
    second = DemandObservation(request.second_price, request.second_quantity)
    try:
        result = arc_price_elasticity(first, second)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return ArcElasticityResponse(first_price=first.price, first_quantity=first.quantity,
        second_price=second.price, second_quantity=second.quantity, elasticity=result, source=request.source)
