"""Pydantic request and response contracts for demand response scenarios."""
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from bondforge.domain.demand.elasticity import DemandSource

PositiveFinitePrice = Annotated[Decimal, Field(ge=Decimal("1e-18"), le=Decimal("1e18"), allow_inf_nan=False)]
NonnegativeFiniteQuantity = Annotated[Decimal, Field(ge=0, le=Decimal("1e18"), allow_inf_nan=False)]
ScenarioPrice = Annotated[Decimal, Field(ge=Decimal("1e-18"), le=Decimal("1e18"), allow_inf_nan=False)]


class DemandScenarioRequest(BaseModel):
    base_price: PositiveFinitePrice
    base_quantity: NonnegativeFiniteQuantity
    elasticity: Decimal = Field(ge=-20, le=20, allow_inf_nan=False,
        description="Assumed signed constant elasticity; a negative value models lower demand at higher prices")
    scenario_prices: tuple[ScenarioPrice, ...] = Field(min_length=1, max_length=100)
    base_source: DemandSource = Field(description="provenance of the base price and quantity")
    elasticity_source: DemandSource = Field(description="observed if estimated from observations; synthetic if assumed")


class ArcElasticityRequest(BaseModel):
    first_price: PositiveFinitePrice
    first_quantity: NonnegativeFiniteQuantity
    second_price: PositiveFinitePrice
    second_quantity: NonnegativeFiniteQuantity
    source: DemandSource


class DemandProjectionResponse(BaseModel):
    price: Decimal
    quantity: Decimal
    base_source: DemandSource
    elasticity_source: DemandSource
    interpretation: Literal["modeled scenario estimate; not observed market demand"] = "modeled scenario estimate; not observed market demand"


class DemandScenarioResponse(BaseModel):
    base_price: Decimal
    base_quantity: Decimal
    elasticity: Decimal
    base_source: DemandSource
    elasticity_source: DemandSource
    model: Literal["constant_elasticity"] = "constant_elasticity"
    projections: tuple[DemandProjectionResponse, ...]
    interpretation: Literal["scenario projections are modeled, not observations at the scenario prices"] = (
        "scenario projections are modeled, not observations at the scenario prices")


class ArcElasticityResponse(BaseModel):
    first_price: Decimal
    first_quantity: Decimal
    second_price: Decimal
    second_quantity: Decimal
    elasticity: Decimal
    source: DemandSource
    method: Literal["midpoint_arc"] = "midpoint_arc"
