"""Settlement-date valuation of Phase 2 cash flows using a zero curve."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, localcontext

from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.market_data.discount_factors import curve_discount_factor
from bondforge.domain.market_data.models import ZeroCurve
from bondforge.domain.models import BondTerms
from bondforge.domain.pricing.accrued_interest import accrued_interest
from bondforge.domain.pricing.context import prepare_bond
from bondforge.domain.pricing.errors import NoFutureCashFlowsError


@dataclass(frozen=True)
class CurveCashFlowPV:
    payment_date: date
    cash_flow_amount: Decimal
    curve_discount_factor: Decimal
    settlement_relative_discount_factor: Decimal
    present_value: Decimal


@dataclass(frozen=True)
class CurveBondPriceResult:
    valuation_date: date
    settlement_date: date
    currency: str
    dirty_price: Decimal
    clean_price: Decimal
    accrued_interest: Decimal
    cash_flow_present_values: tuple[CurveCashFlowPV, ...]


def price_bond_from_curve(terms: BondTerms, curve: ZeroCurve, currency: str,
                          calendar: HolidayCalendar | None = None) -> CurveBondPriceResult:
    if currency != curve.currency:
        raise ValueError("bond currency must match curve currency")
    if curve.valuation_date > terms.settlement_date:
        raise ValueError("curve valuation_date must be on or before bond settlement_date")
    calendar = calendar or HolidayCalendar()
    prepared = prepare_bond(terms, calendar)
    flows = prepared.cash_flows
    future = tuple(flow for flow in flows if flow.payment_date > terms.settlement_date)
    if not future:
        raise NoFutureCashFlowsError("no unpaid cash flows remain after settlement")
    settlement_df = curve_discount_factor(curve, terms.settlement_date)
    if settlement_df <= 0:
        raise ValueError("settlement discount factor must be positive")
    output: list[CurveCashFlowPV] = []
    with localcontext() as context:
        context.prec = 34
        for flow in future:
            curve_df = curve_discount_factor(curve, flow.payment_date)
            factor = curve_df / settlement_df
            if not factor.is_finite() or factor <= 0:
                raise ValueError("settlement-relative discount factor must be finite and positive")
            output.append(CurveCashFlowPV(flow.payment_date, flow.total_cash_flow, curve_df, factor,
                                          flow.total_cash_flow * factor))
        dirty = sum((item.present_value for item in output), Decimal(0))
        accrued = accrued_interest(terms, calendar, schedule=prepared.schedule, cash_flows=prepared.cash_flows)
        clean = dirty - accrued
    return CurveBondPriceResult(curve.valuation_date, terms.settlement_date, currency, dirty, clean,
                                accrued, tuple(output))
