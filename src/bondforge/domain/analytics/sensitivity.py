"""Deterministic dirty-price sensitivity scenarios in yield basis points."""
from dataclasses import dataclass
from decimal import Decimal, localcontext

from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.models import BondTerms
from bondforge.domain.pricing.bond_pricing import BondPriceResult, price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention, validate_yield
from bondforge.domain.pricing.context import PreparedBond, prepare_bond

DEFAULT_SHOCKS_BPS: tuple[Decimal, ...] = tuple(map(Decimal, (
    "-100", "-50", "-25", "-10", "-5", "-1", "0", "1", "5", "10", "25", "50", "100",
)))


@dataclass(frozen=True)
class SensitivityScenario:
    yield_shock_bps: Decimal
    new_yield: Decimal
    status: str
    dirty_price: Decimal | None
    clean_price: Decimal | None
    accrued_interest: Decimal | None
    price_change: Decimal | None
    absolute_price_change: Decimal | None
    percentage_price_change: Decimal | None
    error: str | None = None


@dataclass(frozen=True)
class SensitivityResult:
    base_yield: Decimal
    base_dirty_price: Decimal
    base_clean_price: Decimal
    base_accrued_interest: Decimal
    scenarios: tuple[SensitivityScenario, ...]


def calculate_sensitivity(
    terms: BondTerms, yield_rate: Decimal, compounding: CompoundingConvention,
    yield_shocks_bps: tuple[Decimal, ...] | None = None,
    calendar: HolidayCalendar | None = None,
    *, prepared: PreparedBond | None = None,
) -> SensitivityResult:
    validate_yield(yield_rate, compounding)
    shocks = DEFAULT_SHOCKS_BPS if yield_shocks_bps is None else yield_shocks_bps
    if not shocks or len(shocks) > 101:
        raise ValueError("yield_shocks_bps must contain between 1 and 101 shocks")
    if any(not isinstance(shock, Decimal) or not shock.is_finite() for shock in shocks):
        raise ValueError("each yield shock must be a finite Decimal basis-point value")
    ordered = tuple(sorted(shocks))
    if len(set(ordered)) != len(ordered):
        raise ValueError("yield shocks must not contain duplicates")
    prepared = prepare_bond(terms, calendar) if prepared is None else prepared
    base: BondPriceResult = price_bond(terms, yield_rate, compounding, calendar, prepared=prepared)
    scenarios: list[SensitivityScenario] = []
    with localcontext() as context:
        context.prec = 34
        for shock in ordered:
            scenario_yield = yield_rate + shock / Decimal(10000)
            try:
                validate_yield(scenario_yield, compounding)
            except ValueError as exc:
                scenarios.append(SensitivityScenario(shock, scenario_yield, "invalid_yield", None, None, None,
                    None, None, None, str(exc)))
                continue
            scenario_price = base if shock == 0 else price_bond(terms, scenario_yield, compounding, calendar, prepared=prepared)
            change = scenario_price.dirty_price - base.dirty_price
            percent = change / base.dirty_price * Decimal(100)
            if not all(value.is_finite() for value in (change, percent)):
                raise ValueError("sensitivity calculation produced a non-finite result")
            scenarios.append(SensitivityScenario(shock, scenario_yield, "valid", scenario_price.dirty_price,
                scenario_price.clean_price, scenario_price.accrued_interest, change, abs(change), percent))
    return SensitivityResult(yield_rate, base.dirty_price, base.clean_price, base.accrued_interest, tuple(scenarios))
