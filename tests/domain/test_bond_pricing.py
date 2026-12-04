"""Bond pricing and accrued-interest tests."""
from datetime import date
from decimal import Decimal, localcontext
import pytest

from bondforge.domain.models import BondTerms, BusinessDayConvention, CouponFrequency, DayCountConvention, StubType
from bondforge.domain.pricing.accrued_interest import accrued_interest
from bondforge.domain.pricing.bond_pricing import price_bond
from bondforge.domain.pricing.context import prepare_bond
from bondforge.domain.pricing.compounding import CompoundingConvention as CC


def make_terms(**changes: object) -> BondTerms:
    values = dict(issue_date=date(2024, 1, 1), settlement_date=date(2024, 4, 1), maturity_date=date(2026, 1, 1),
        coupon_frequency=CouponFrequency.SEMI_ANNUAL, coupon_rate=Decimal("0.06"), face_value=Decimal("1000"),
        day_count=DayCountConvention.ACT_ACT_ICMA, business_day_convention=BusinessDayConvention.UNADJUSTED)
    values.update(changes)
    return BondTerms(**values)


def test_accrued_interest_at_start_mid_period_and_before_coupon() -> None:
    at_start = make_terms(settlement_date=date(2024, 1, 1))
    midpoint = make_terms(settlement_date=date(2024, 4, 1))
    before_coupon = make_terms(settlement_date=date(2024, 6, 30))
    assert accrued_interest(at_start) == Decimal("0.00")
    assert accrued_interest(midpoint) == Decimal("15.00")
    assert accrued_interest(before_coupon) == Decimal("29.84")


def test_accrued_interest_resets_on_coupon_payment_date() -> None:
    terms = make_terms(settlement_date=date(2024, 7, 1))
    assert accrued_interest(terms) == Decimal("0.00")
    result = price_bond(terms, Decimal("0.05"), CC.SEMI_ANNUAL)
    assert all(item.payment_date > terms.settlement_date for item in result.cash_flow_present_values)


def test_accrued_interest_uses_30_360_convention() -> None:
    terms = make_terms(settlement_date=date(2024, 4, 1), day_count=DayCountConvention.THIRTY_360_US)
    assert accrued_interest(terms) == Decimal("15.00")


def test_clean_dirty_accrued_relationship_and_pv_breakdown() -> None:
    result = price_bond(make_terms(), Decimal("0.05"), CC.SEMI_ANNUAL)
    with localcontext() as context:
        context.prec = 34
        assert result.dirty_price == result.clean_price + result.accrued_interest
        assert result.dirty_price == sum((item.present_value for item in result.cash_flow_present_values), Decimal(0))


def test_request_local_prepared_context_preserves_price_and_rejects_mismatched_terms() -> None:
    bond = make_terms()
    prepared = prepare_bond(bond)
    assert price_bond(bond, Decimal("0.05"), CC.SEMI_ANNUAL, prepared=prepared) == price_bond(
        bond, Decimal("0.05"), CC.SEMI_ANNUAL)
    with pytest.raises(ValueError, match="does not match"):
        price_bond(make_terms(coupon_rate=Decimal("0.07")), Decimal("0.05"), CC.SEMI_ANNUAL,
                   prepared=prepared)


def test_premium_discount_and_zero_coupon_prices() -> None:
    terms = make_terms(settlement_date=date(2024, 1, 1), coupon_rate=Decimal("0.06"))
    premium = price_bond(terms, Decimal("0.04"), CC.SEMI_ANNUAL)
    discount = price_bond(terms, Decimal("0.08"), CC.SEMI_ANNUAL)
    par = price_bond(terms, Decimal("0.06"), CC.SEMI_ANNUAL)
    assert premium.dirty_price > par.dirty_price > discount.dirty_price
    zero_coupon = make_terms(settlement_date=date(2024, 1, 1), coupon_rate=Decimal(0))
    zero_flows = price_bond(zero_coupon, Decimal("0.04"), CC.SEMI_ANNUAL).cash_flow_present_values
    assert all(item.cash_flow_amount == 0 for item in zero_flows[:-1])
    assert zero_flows[-1].cash_flow_amount == Decimal("1000.00")


def test_pricing_an_irregular_stub_schedule() -> None:
    stub = make_terms(issue_date=date(2024, 1, 15), settlement_date=date(2024, 1, 15), maturity_date=date(2025, 1, 31), stub_type=StubType.LONG_FIRST, end_of_month=True)
    result = price_bond(stub, Decimal("0.05"), CC.SEMI_ANNUAL)
    assert len(result.cash_flow_present_values) == 2
    assert result.dirty_price > 0


def test_settlement_on_or_after_maturity_is_rejected_by_existing_terms_validation() -> None:
    with pytest.raises(ValueError, match="settlement_date"):
        make_terms(settlement_date=date(2026, 1, 1))
    with pytest.raises(ValueError, match="settlement_date"):
        make_terms(settlement_date=date(2025, 12, 31), maturity_date=date(2025, 12, 31))


def test_pricing_short_final_stub() -> None:
    short_stub = make_terms(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31),
        maturity_date=date(2025, 4, 15), stub_type=StubType.SHORT_LAST, end_of_month=True)
    result = price_bond(short_stub, Decimal("0.05"), CC.SEMI_ANNUAL)
    assert result.cash_flow_present_values[-1].payment_date == date(2025, 4, 15)
    assert result.cash_flow_present_values[-1].cash_flow_amount > Decimal("1000")
