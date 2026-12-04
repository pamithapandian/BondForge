from datetime import date
from decimal import Decimal

import pytest

from bondforge.domain.market_data.models import CurveNode, InterpolationMethod, MarketInstrumentType, ZeroCurve
from bondforge.domain.models import DayCountConvention
from bondforge.domain.pricing.compounding import CompoundingConvention as CC


def make_curve(nodes=None, **changes):
    values = dict(curve_id="test-usd", currency="USD", valuation_date=date(2025, 1, 1),
                  nodes=(CurveNode(date(2026, 1, 1), Decimal("0.03")),
                                  CurveNode(date(2027, 1, 1), Decimal("0.04"))),
                  compounding=CC.CONTINUOUS, day_count=DayCountConvention.ACT_365_FIXED)
    if nodes is not None:
        values["nodes"] = nodes
    values.update(changes)
    return ZeroCurve(**values)


def test_valid_zero_curve_preserves_metadata_and_decimal_rates():
    curve = make_curve()
    assert curve.nodes[0].zero_rate == Decimal("0.03")
    assert curve.nodes[0].rate_unit == "decimal"


@pytest.mark.parametrize("nodes, message", [
    ((), "at least one node"),
    ((CurveNode(date(2027, 1, 1), Decimal("0.03")), CurveNode(date(2026, 1, 1), Decimal("0.04"))), "increasing"),
    ((CurveNode(date(2026, 1, 1), Decimal("0.03")), CurveNode(date(2026, 1, 1), Decimal("0.04"))), "increasing|unique"),
])
def test_invalid_curve_nodes_are_rejected(nodes, message):
    with pytest.raises(ValueError, match=message):
        make_curve(nodes=nodes)


def test_currency_and_curve_time_convention_are_validated():
    with pytest.raises(ValueError, match="currency"):
        make_curve(currency="usd")
    with pytest.raises(ValueError, match="ICMA"):
        make_curve(day_count=DayCountConvention.ACT_ACT_ICMA)


def test_curve_rejects_periodic_rate_outside_compounding_domain():
    with pytest.raises(ValueError, match="yield_rate"):
        make_curve(nodes=(CurveNode(date(2026, 1, 1), Decimal("-2")),),
                   compounding=CC.SEMI_ANNUAL)


def test_incompatible_instrument_types_are_rejected():
    nodes = (CurveNode(date(2026, 1, 1), Decimal("0.03"), MarketInstrumentType.DEPOSIT),
             CurveNode(date(2027, 1, 1), Decimal("0.04"), MarketInstrumentType.SWAP))
    with pytest.raises(ValueError, match="consistent market instrument"):
        make_curve(nodes=nodes)


def test_node_rejects_percent_rate_units_and_nonfinite_rate():
    with pytest.raises(ValueError, match="finite Decimal"):
        CurveNode(date(2026, 1, 1), Decimal("NaN"))
    with pytest.raises(ValueError, match="rate_unit"):
        CurveNode(date(2026, 1, 1), Decimal("3"), rate_unit="percent")

