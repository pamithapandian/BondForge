"""Risk-summary service combines Phase 3 price and all Phase 4 measures."""
from datetime import date
from decimal import Decimal, localcontext

from bondforge.domain.analytics.risk_summary import calculate_risk_summary
from bondforge.domain.models import BondTerms, BusinessDayConvention, CouponFrequency, DayCountConvention
from bondforge.domain.pricing.compounding import CompoundingConvention as CC


def test_risk_summary_has_consistent_price_basis_and_custom_scenarios() -> None:
    bond = BondTerms(date(2024, 1, 31), date(2024, 4, 1), date(2026, 1, 31),
        CouponFrequency.SEMI_ANNUAL, Decimal("0.05"), Decimal("1000"), DayCountConvention.ACT_ACT_ICMA,
        BusinessDayConvention.UNADJUSTED, end_of_month=True)
    result = calculate_risk_summary(bond, Decimal("0.05"), CC.SEMI_ANNUAL,
        yield_shocks_bps=(Decimal("-10"), Decimal(0), Decimal("10")))
    assert result.dirty_price == result.sensitivity.base_dirty_price
    with localcontext() as context:
        context.prec = 34
        assert result.clean_price == result.dirty_price - result.accrued_interest
    assert result.duration.dirty_price == result.dirty_price
    assert result.convexity.dirty_price == result.dirty_price
    assert result.dv01.dirty_price == result.dirty_price
    assert len(result.sensitivity.scenarios) == 3

