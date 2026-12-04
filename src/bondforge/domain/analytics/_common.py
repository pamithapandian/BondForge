"""Shared validation for analytics derived from the Phase 3 dirty price."""
from decimal import Decimal

from bondforge.domain.pricing.bond_pricing import BondPriceResult
from bondforge.domain.pricing.errors import NoFutureCashFlowsError


class AnalyticsInputError(ValueError):
    """An analytics request violates its financial or numeric domain."""


def validate_pricing_result(result: BondPriceResult) -> None:
    if not result.cash_flow_present_values:
        raise NoFutureCashFlowsError("risk analytics require at least one future cash flow")
    if not isinstance(result.dirty_price, Decimal) or not result.dirty_price.is_finite() or result.dirty_price <= 0:
        raise AnalyticsInputError("dirty price must be finite and positive for risk analytics")
    for item in result.cash_flow_present_values:
        if not item.time_years.is_finite() or item.time_years < 0:
            raise AnalyticsInputError("cash-flow time factors must be finite and non-negative")
        if not item.present_value.is_finite():
            raise AnalyticsInputError("cash-flow present values must be finite")
