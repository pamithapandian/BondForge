"""Reusable invariant checks that exercise, but do not duplicate, production formulas."""
from decimal import Decimal, localcontext

from bondforge.domain.market_data.models import ZeroCurve
from bondforge.domain.pricing.bond_pricing import BondPriceResult


def assert_price_decomposition(result: BondPriceResult) -> None:
    with localcontext() as context:
        context.prec = 34
        assert result.dirty_price == result.clean_price + result.accrued_interest
        assert result.dirty_price == sum((item.present_value for item in result.cash_flow_present_values), Decimal(0))


def assert_curve_node_ordering(curve: ZeroCurve) -> None:
    maturities = tuple(node.maturity_date for node in curve.nodes)
    assert maturities == tuple(sorted(maturities)) and len(set(maturities)) == len(maturities)
