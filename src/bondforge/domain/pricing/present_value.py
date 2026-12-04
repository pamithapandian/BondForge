"""Present value calculation over Phase 2 cash flows."""
from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, localcontext

from bondforge.domain.cashflows import CashFlow
from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.conventions.day_count import year_fraction
from bondforge.domain.models import BondTerms, DayCountConvention
from bondforge.domain.pricing.compounding import CompoundingConvention, discount_factor
from bondforge.domain.pricing.errors import NoFutureCashFlowsError
from bondforge.domain.pricing.context import PreparedBond, prepare_bond, validate_prepared_bond
from bondforge.domain.schedule import CouponPeriod


@dataclass(frozen=True)
class CashFlowPresentValue:
    payment_date: date
    cash_flow_amount: Decimal
    time_years: Decimal
    discount_factor: Decimal
    present_value: Decimal


def _fraction(terms: BondTerms, start: date, end: date, period: CouponPeriod) -> Decimal:
    if start == end:
        return Decimal(0)
    if start > end:
        raise ValueError("year-fraction start must not be after end")
    return year_fraction(
        start, end, terms.day_count,
        reference_period_start=period.reference_period_start,
        reference_period_end=period.reference_period_end,
        frequency=terms.coupon_frequency.value,
        end_of_month=terms.end_of_month if terms.end_of_month is not None else terms.maturity_date.day == monthrange(terms.maturity_date.year, terms.maturity_date.month)[1],
        is_maturity_date=end == terms.maturity_date,
    )


def _icma_time_to_payment(
    terms: BondTerms, settlement: date, cash_flows: tuple[CashFlow, ...],
    periods: tuple[CouponPeriod, ...], target_index: int,
) -> Decimal:
    target = periods[target_index]
    payment_date = cash_flows[target_index].payment_date
    current_index = next((i for i, period in enumerate(periods) if period.accrual_end > settlement), len(periods))
    if target_index < current_index:
        # A following-adjusted payment may remain outstanding briefly after accrual end.
        return _fraction(terms, settlement, payment_date, target)
    if current_index >= len(periods):
        raise NoFutureCashFlowsError("settlement leaves no accrual periods before maturity")
    result = Decimal(0)
    with localcontext() as context:
        context.prec = 34
        for index in range(current_index, target_index + 1):
            period = periods[index]
            segment_start = max(settlement, period.accrual_start) if index == current_index else period.accrual_start
            if index == target_index:
                if payment_date <= period.accrual_end:
                    result += _fraction(terms, segment_start, payment_date, period)
                else:
                    result += _fraction(terms, segment_start, period.accrual_end, period)
                    result += _fraction(terms, period.accrual_end, payment_date, period)
            else:
                result += _fraction(terms, segment_start, period.accrual_end, period)
    return result


def _time_to_payment(
    terms: BondTerms, settlement: date, cash_flows: tuple[CashFlow, ...],
    periods: tuple[CouponPeriod, ...], target_index: int,
) -> Decimal:
    payment_date = cash_flows[target_index].payment_date
    if terms.day_count is DayCountConvention.ACT_ACT_ICMA:
        return _icma_time_to_payment(terms, settlement, cash_flows, periods, target_index)
    return year_fraction(
        settlement, payment_date, terms.day_count,
        reference_period_start=periods[target_index].reference_period_start,
        reference_period_end=periods[target_index].reference_period_end,
        frequency=terms.coupon_frequency.value,
        end_of_month=terms.end_of_month if terms.end_of_month is not None else terms.maturity_date.day == monthrange(terms.maturity_date.year, terms.maturity_date.month)[1],
        is_maturity_date=periods[target_index].accrual_end == terms.maturity_date,
    )


def calculate_present_values(
    terms: BondTerms,
    yield_rate: Decimal,
    compounding: CompoundingConvention,
    calendar: HolidayCalendar | None = None,
    *, prepared: PreparedBond | None = None,
) -> tuple[CashFlowPresentValue, ...]:
    """Discount each unpaid Phase 2 cash flow to settlement; excludes payments on settlement."""
    if terms.settlement_date >= terms.maturity_date:
        raise NoFutureCashFlowsError("settlement on or after maturity has no future cash flows")
    calendar = calendar or HolidayCalendar()
    prepared = prepare_bond(terms, calendar) if prepared is None else prepared
    validate_prepared_bond(terms, calendar, prepared)
    all_flows, schedule = prepared.cash_flows, prepared.schedule
    future = [(index, flow) for index, flow in enumerate(all_flows) if flow.payment_date > terms.settlement_date]
    if not future:
        raise NoFutureCashFlowsError("no unpaid cash flows remain after settlement")
    output: list[CashFlowPresentValue] = []
    with localcontext() as context:
        context.prec = 34
        for index, flow in future:
            time_years = prepared.payment_times[index]
            if time_years is None:
                raise ValueError("prepared bond is missing a future cash-flow time")
            if time_years < 0:
                raise ValueError("cash-flow time from settlement cannot be negative")
            factor = discount_factor(yield_rate, time_years, compounding)
            pv = flow.total_cash_flow * factor
            output.append(CashFlowPresentValue(flow.payment_date, flow.total_cash_flow, time_years, factor, pv))
    return tuple(output)


def present_value(
    terms: BondTerms,
    yield_rate: Decimal,
    compounding: CompoundingConvention,
    calendar: HolidayCalendar | None = None,
) -> Decimal:
    with localcontext() as context:
        context.prec = 34
        return sum((item.present_value for item in calculate_present_values(terms, yield_rate, compounding, calendar)), Decimal(0))


