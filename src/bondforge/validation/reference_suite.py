"""Deterministic QuantLib comparisons limited to explicitly matched conventions."""
from datetime import date
from decimal import Decimal

import QuantLib as ql

from bondforge.domain.analytics.convexity import calculate_convexity
from bondforge.domain.analytics.duration import calculate_duration
from bondforge.domain.analytics.dv01 import calculate_dv01
from bondforge.domain.cashflows import generate_cash_flows
from bondforge.domain.conventions.calendars import HolidayCalendar
from bondforge.domain.conventions.day_count import year_fraction
from bondforge.domain.market_data.forward_rates import ForwardCompounding, calculate_forward_rate
from bondforge.domain.market_data.models import CurveNode, InterpolationMethod, ZeroCurve
from bondforge.domain.market_data.discount_factors import curve_discount_factor
from bondforge.domain.market_data.interpolation import interpolate_zero_rate
from bondforge.domain.models import (BondTerms, BusinessDayConvention, CouponFrequency,
                                     DayCountConvention, StubType)
from bondforge.domain.pricing.bond_pricing import price_bond
from bondforge.domain.pricing.compounding import CompoundingConvention
from bondforge.domain.pricing.curve_pricing import price_bond_from_curve
from bondforge.domain.pricing.yield_solver import solve_yield
from bondforge.domain.schedule import generate_coupon_schedule
from bondforge.validation.comparison import ComparisonResult, compare_decimal
from bondforge.validation.quantlib_adapter import (
    ql_calendar, ql_compounding, ql_compounding_frequency, ql_curve, ql_date,
    ql_day_counter, ql_fixed_rate_bond, ql_frequency, ql_schedule, ql_year_fraction,
)


def _terms(**overrides) -> BondTerms:
    values = dict(issue_date=date(2024, 1, 31), settlement_date=date(2024, 1, 31),
        maturity_date=date(2026, 1, 31), coupon_frequency=CouponFrequency.SEMI_ANNUAL,
        coupon_rate=Decimal("0.05"), face_value=Decimal("1000"),
        day_count=DayCountConvention.ACT_ACT_ICMA,
        business_day_convention=BusinessDayConvention.UNADJUSTED, end_of_month=True)
    values.update(overrides)
    return BondTerms(**values)


def _case_inputs(**kwargs):
    return {key: str(value) if isinstance(value, (Decimal, date)) else value for key, value in kwargs.items()}


def _skipped(case_id: str, convention: str, inputs: dict, explanation: str) -> ComparisonResult:
    return ComparisonResult(case_id, convention, inputs, "", "", "", "", "", "", "skipped", explanation)


def _day_count_cases() -> list[ComparisonResult]:
    start, end = date(2024, 1, 15), date(2024, 7, 15)
    ref_start, ref_end = start, end
    output = []
    cases = (
        DayCountConvention.ACT_ACT_ISDA, DayCountConvention.ACT_ACT_ICMA,
        DayCountConvention.ACT_365_FIXED, DayCountConvention.ACT_360,
        DayCountConvention.THIRTY_360_US, DayCountConvention.THIRTY_E_360,
        DayCountConvention.THIRTY_E_360_ISDA,
    )
    for convention in cases:
        kwargs = dict(reference_period_start=ref_start, reference_period_end=ref_end,
                      frequency=2) if convention is DayCountConvention.ACT_ACT_ICMA else {}
        bondforge = year_fraction(start, end, convention, **kwargs)
        reference = ql_year_fraction(start, end, convention,
            reference_period_start=ref_start if kwargs else None,
            reference_period_end=ref_end if kwargs else None)
        output.append(compare_decimal(f"day-count-{convention.name.lower()}", convention.value,
            _case_inputs(start=start, end=end, **kwargs), bondforge, reference,
            absolute_tolerance=Decimal("1e-12"), explanation="Same interval; ICMA uses the same explicit semiannual reference period."))
    leap_start, leap_end = date(2019, 12, 31), date(2020, 1, 2)
    bf = year_fraction(leap_start, leap_end, DayCountConvention.ACT_ACT_ISDA)
    ref = ql_year_fraction(leap_start, leap_end, DayCountConvention.ACT_ACT_ISDA)
    output.append(compare_decimal("day-count-isda-leap-boundary", "ACT/ACT ISDA",
        _case_inputs(start=leap_start, end=leap_end), bf, ref,
        absolute_tolerance=Decimal("1e-12"), explanation="Splits one day into 2019/365 and one day into 2020/366."))
    output.append(_skipped("day-count-30e-isda-maturity-exception", "30E/360 ISDA", {
        "start": "2024-01-31", "end": "2024-02-29", "is_maturity_date": True},
        "BondForge applies the ISDA final-maturity February exception; QuantLib Thirty360.ISDA exposes no maturity-date flag, so this case is not equivalent."))
    return output


def _schedule_cases() -> list[ComparisonResult]:
    output = []
    for frequency in CouponFrequency:
        terms = _terms(maturity_date=date(2026, 1, 31), coupon_frequency=frequency)
        bf_schedule = generate_coupon_schedule(terms)
        ql_dates = ql.Schedule(ql_date(terms.issue_date), ql_date(terms.maturity_date),
            ql.Period(terms.coupon_frequency.months, ql.Months), ql.NullCalendar(),
            ql.Unadjusted, ql.Unadjusted, ql.DateGeneration.Backward, True)
        bf_dates = [bf_schedule[0].accrual_start, *(period.accrual_end for period in bf_schedule)]
        ql_py_dates = [date(item.year(), item.month(), item.dayOfMonth()) for item in ql_dates]
        equal = bf_dates == ql_py_dates
        output.append(ComparisonResult(f"schedule-regular-{frequency.value}", "unadjusted EOM schedule",
            {"frequency": frequency.value, "issue_date": str(terms.issue_date), "maturity_date": str(terms.maturity_date),
             "end_of_month": True}, str(bf_dates), str(ql_py_dates), "0" if equal else "date-sequence-mismatch",
            "0" if equal else "n/a", "exact dates", "exact dates", "pass" if equal else "fail",
            "Both generators use backward date generation, identical tenor, and end-of-month rolling."))
    stub_examples = (
        ("short-first", StubType.SHORT_FIRST, date(2024, 1, 15), date(2026, 1, 31)),
        ("long-first", StubType.LONG_FIRST, date(2024, 1, 15), date(2026, 1, 31)),
        ("short-last", StubType.SHORT_LAST, date(2024, 1, 31), date(2026, 4, 15)),
        ("long-last", StubType.LONG_LAST, date(2024, 1, 31), date(2026, 4, 15)),
    )
    for label, stub, issue, maturity in stub_examples:
        terms = _terms(issue_date=issue, settlement_date=issue, maturity_date=maturity, stub_type=stub)
        periods = generate_coupon_schedule(terms)
        first_date = ql_date(periods[0].accrual_end) if stub is StubType.LONG_FIRST else ql.Date()
        next_to_last = ql_date(periods[-1].accrual_start) if stub is StubType.LONG_LAST else ql.Date()
        rule = ql.DateGeneration.Forward if stub in (StubType.SHORT_LAST, StubType.LONG_LAST) else ql.DateGeneration.Backward
        ql_stub_dates = ql.Schedule(ql_date(issue), ql_date(maturity), ql.Period(6, ql.Months),
            ql.NullCalendar(), ql.Unadjusted, ql.Unadjusted, rule, True, first_date, next_to_last)
        bf_dates = [periods[0].accrual_start, *(period.accrual_end for period in periods)]
        reference_dates = [date(item.year(), item.month(), item.dayOfMonth()) for item in ql_stub_dates]
        equal = bf_dates == reference_dates
        output.append(ComparisonResult(f"schedule-{label}", label, {"issue_date": str(issue),
            "maturity_date": str(maturity), "frequency": 2, "explicit_stub_date": str(first_date if first_date != ql.Date() else next_to_last)},
            str(bf_dates), str(reference_dates), "0" if equal else "date-sequence-mismatch",
            "0" if equal else "n/a", "exact dates", "exact dates", "pass" if equal else "fail",
            "QuantLib uses the equivalent backward/forward generation rule and explicit first or next-to-last date for long stubs."))
    # Explicit custom first/last coupon dates are represented as QL firstDate/nextToLastDate.
    custom_terms = _terms(issue_date=date(2024, 1, 15), settlement_date=date(2024, 1, 15),
        maturity_date=date(2026, 1, 31), coupon_frequency=CouponFrequency.QUARTERLY,
        first_coupon_date=date(2024, 4, 30), last_coupon_date=date(2025, 10, 31),
        day_count=DayCountConvention.ACT_365_FIXED)
    custom_periods = generate_coupon_schedule(custom_terms)
    custom_dates = [custom_periods[0].accrual_start, *(period.accrual_end for period in custom_periods)]
    custom_ql = ql.Schedule(ql_date(custom_terms.issue_date), ql_date(custom_terms.maturity_date),
        ql.Period(3, ql.Months), ql.NullCalendar(), ql.Unadjusted, ql.Unadjusted,
        ql.DateGeneration.Forward, True, ql_date(custom_terms.first_coupon_date),
        ql_date(custom_terms.last_coupon_date))
    custom_reference_dates = [date(item.year(), item.month(), item.dayOfMonth()) for item in custom_ql]
    equal = custom_dates == custom_reference_dates
    output.append(ComparisonResult("schedule-custom-first-last", "custom coupon dates",
        {"first_coupon_date": str(custom_terms.first_coupon_date), "last_coupon_date": str(custom_terms.last_coupon_date)},
        str(custom_dates), str(custom_reference_dates), "0" if equal else "date-sequence-mismatch",
        "0" if equal else "n/a", "exact dates", "exact dates", "pass" if equal else "fail",
        "Custom first and last coupon dates map to QuantLib firstDate and nextToLastDate."))
    # Independent adjusted-payment-date comparison with weekends and an explicit holiday.
    terms = _terms(issue_date=date(2024, 1, 6), settlement_date=date(2024, 1, 6),
        maturity_date=date(2025, 1, 6), coupon_frequency=CouponFrequency.QUARTERLY,
        day_count=DayCountConvention.ACT_365_FIXED, business_day_convention=BusinessDayConvention.FOLLOWING,
        end_of_month=False)
    calendar = HolidayCalendar(frozenset({date(2024, 7, 8)}))
    flows = generate_cash_flows(terms, calendar)
    periods = generate_coupon_schedule(terms)
    bond = ql_fixed_rate_bond(terms, periods, calendar)
    ql_payment_dates = [date(flow.date().year(), flow.date().month(), flow.date().dayOfMonth())
                        for flow in bond.cashflows()]
    bf_payment_dates = [flow.payment_date for flow in flows]
    # QL exposes coupon payments plus redemption; compare coupon dates separately.
    ql_coupon_dates = ql_payment_dates[:-1]
    equal = bf_payment_dates == ql_coupon_dates and ql_payment_dates[-1] == terms.maturity_date
    output.append(ComparisonResult("schedule-following-weekend-holiday", "Following",
        {"calendar": "Saturday/Sunday plus 2024-07-08 holiday", "accrual_dates_unadjusted": True},
        str(bf_payment_dates), str(ql_payment_dates), "0" if equal else "date-sequence-mismatch",
        "0" if equal else "n/a", "exact dates", "exact dates", "pass" if equal else "fail",
        "QuantLib uses a bespoke calendar with the same weekend and explicit holiday; accrual dates are not adjusted."))
    return output


def _bond_cases() -> list[ComparisonResult]:
    output: list[ComparisonResult] = []
    test_terms = (
        ("regular-semiannual", _terms(), CompoundingConvention.SEMI_ANNUAL, Decimal("0.05")),
        ("zero-coupon", _terms(coupon_rate=Decimal(0), day_count=DayCountConvention.ACT_365_FIXED),
         CompoundingConvention.ANNUAL, Decimal("0.04")),
        ("annual-compounding", _terms(coupon_frequency=CouponFrequency.ANNUAL,
         day_count=DayCountConvention.ACT_365_FIXED), CompoundingConvention.ANNUAL, Decimal("0.04")),
        ("quarterly-compounding", _terms(coupon_frequency=CouponFrequency.QUARTERLY,
         day_count=DayCountConvention.ACT_365_FIXED), CompoundingConvention.QUARTERLY, Decimal("0.035")),
        ("monthly-compounding", _terms(coupon_frequency=CouponFrequency.MONTHLY,
         day_count=DayCountConvention.ACT_360), CompoundingConvention.MONTHLY, Decimal("0.03")),
        ("thirty-360-us", _terms(day_count=DayCountConvention.THIRTY_360_US),
         CompoundingConvention.SEMI_ANNUAL, Decimal("0.045")),
        ("thirty-e-360", _terms(day_count=DayCountConvention.THIRTY_E_360),
         CompoundingConvention.SEMI_ANNUAL, Decimal("0.045")),
        ("quarterly-coupon-continuous-yield", _terms(coupon_frequency=CouponFrequency.QUARTERLY,
         day_count=DayCountConvention.ACT_365_FIXED), CompoundingConvention.CONTINUOUS, Decimal("0.035")),
    )
    for case_id, terms, compounding, yield_rate in test_terms:
        periods = generate_coupon_schedule(terms)
        bf = price_bond(terms, yield_rate, compounding)
        bond = ql_fixed_rate_bond(terms, periods)
        schedule = ql_schedule(terms, periods)
        dc = ql_day_counter(terms.day_count, schedule)
        comp, freq = ql_compounding(compounding), ql_compounding_frequency(compounding)
        settlement = ql_date(terms.settlement_date)
        scale = float(terms.face_value) / 100.0
        ql_dirty = Decimal(str(bond.dirtyPrice(float(yield_rate), dc, comp, freq, settlement) * scale))
        ql_clean = Decimal(str(bond.cleanPrice(float(yield_rate), dc, comp, freq, settlement) * scale))
        ql_accrued = Decimal(str(bond.accruedAmount(settlement) * scale))
        # Coupon and accrued amounts round to cents in BondForge; allow half a cent per rounded item.
        rounding_bound = Decimal("0.005") * (len(periods) + 1) + Decimal("1e-8")
        bf_times = tuple(item.time_years for item in bf.cash_flow_present_values)
        max_time = max(bf_times, default=Decimal(0))
        bf_duration = calculate_duration(terms, yield_rate, compounding) if terms.coupon_rate > 0 else None
        duration_rounding_tolerance = (Decimal(2) * rounding_bound * max_time / bf.dirty_price
                                       if bf_duration is not None else Decimal("1e-8"))
        convexity_rounding_tolerance = (Decimal(2) * rounding_bound *
            (max_time * max_time + max_time) / bf.dirty_price if bf_duration is not None else Decimal("1e-8"))
        yield_rounding_tolerance = (Decimal(2) * rounding_bound /
            (bf.dirty_price * bf_duration.modified_duration) if bf_duration is not None else Decimal("1e-8"))
        common_inputs = _case_inputs(face=terms.face_value, coupon=terms.coupon_rate,
            frequency=terms.coupon_frequency.value, yield_rate=yield_rate,
            compounding=compounding.value, day_count=terms.day_count.value,
            settlement=terms.settlement_date)
        for name, bf_value, ql_value, explanation in (
            ("dirty-price", bf.dirty_price, ql_dirty, "QL returns a per-100 price scaled to the same face amount."),
            ("clean-price", bf.clean_price, ql_clean, "Clean price is dirty price less accrued interest in both engines."),
            ("accrued-interest", bf.accrued_interest, ql_accrued, "BondForge rounds accrued cash interest to cents; QL retains double precision."),
        ):
            output.append(compare_decimal(f"{case_id}-{name}", terms.day_count.value, common_inputs,
                bf_value, ql_value, absolute_tolerance=rounding_bound, explanation=explanation))
        # Risk metrics are meaningful for a conventional positive-cashflow bond.
        if terms.coupon_rate > 0 and compounding is not CompoundingConvention.CONTINUOUS:
            dur = bf_duration
            convexity = calculate_convexity(terms, yield_rate, compounding)
            ql_mac = Decimal(str(ql.BondFunctions.duration(bond, float(yield_rate), dc, comp, freq,
                ql.Duration.Macaulay, settlement)))
            ql_mod = Decimal(str(ql.BondFunctions.duration(bond, float(yield_rate), dc, comp, freq,
                ql.Duration.Modified, settlement)))
            ql_conv = Decimal(str(ql.BondFunctions.convexity(bond, float(yield_rate), dc, comp, freq, settlement)))
            for name, bf_value, ql_value in (("macaulay-duration", dur.macaulay_duration, ql_mac),
                ("modified-duration", dur.modified_duration, ql_mod), ("convexity", convexity.convexity, ql_conv)):
                output.append(compare_decimal(f"{case_id}-{name}", terms.day_count.value, common_inputs,
                    bf_value, ql_value, absolute_tolerance=(convexity_rounding_tolerance if name == "convexity" else duration_rounding_tolerance),
                    explanation="Matched settlement date, coupon schedule, compounding, and reference day counter; tolerance is derived from half-cent-per-cash-flow rounding error and the metric's price sensitivity."))
            dv01 = calculate_dv01(terms, yield_rate, compounding)
            bump = Decimal("0.0001")
            ql_down = Decimal(str(bond.dirtyPrice(float(yield_rate - bump), dc, comp, freq, settlement) * scale))
            ql_up = Decimal(str(bond.dirtyPrice(float(yield_rate + bump), dc, comp, freq, settlement) * scale))
            ql_dv01 = (ql_down - ql_up) / Decimal(2)
            output.append(compare_decimal(f"{case_id}-dv01", "central 1 bp finite difference",
                {**common_inputs, "bump_bps": "1"}, dv01.dv01, ql_dv01,
                absolute_tolerance=rounding_bound, explanation="Both values use central repricing at yield +/- 1 bp."))
        elif terms.coupon_rate > 0:
            for metric in ("macaulay-duration", "modified-duration", "convexity", "dv01"):
                output.append(_skipped(f"{case_id}-{metric}", "continuous yield", common_inputs,
                    "QuantLib 1.44 BondFunctions duration/convexity requires compounded rates; no equivalent comparison was forced."))
        # YTM round-trip through QuantLib from BondForge's dirty price.
        ql_price_per_100 = float(bf.dirty_price / terms.face_value * Decimal(100))
        if compounding is CompoundingConvention.CONTINUOUS:
            output.append(_skipped(f"{case_id}-yield-round-trip", "continuous yield", common_inputs,
                "QuantLib bondYield does not support continuous compounding for this reference API."))
        else:
            ql_yield = Decimal(str(bond.bondYield(ql.BondPrice(ql_price_per_100, ql.BondPrice.Dirty), dc,
                comp, freq, settlement, 1e-12, 1000, float(yield_rate))))
            output.append(compare_decimal(f"{case_id}-yield-round-trip", terms.day_count.value,
                {**common_inputs, "source_dirty_price": str(bf.dirty_price)}, yield_rate, ql_yield,
                absolute_tolerance=yield_rounding_tolerance, explanation="QuantLib solves yield from the same dirty-price basis; tolerance converts the cumulative cent-rounding price bound through modified duration."))
            bf_yield = solve_yield(terms, ql_dirty, compounding, tolerance=Decimal("1e-12"), max_iterations=200)
            output.append(compare_decimal(f"{case_id}-yield-from-reference-price", terms.day_count.value,
                {**common_inputs, "reference_dirty_price": str(ql_dirty)}, bf_yield.yield_rate, yield_rate,
                absolute_tolerance=yield_rounding_tolerance, explanation="BondForge reprices the QuantLib dirty price; tolerance converts the cumulative cent-rounding price bound through modified duration."))
    # Valid zero and negative yields plus premium/discount directions.
    terms = _terms(day_count=DayCountConvention.ACT_365_FIXED)
    for yield_rate in (Decimal(0), Decimal("-0.02"), Decimal("0.04"), Decimal("0.06")):
        bf = price_bond(terms, yield_rate, CompoundingConvention.SEMI_ANNUAL)
        periods = generate_coupon_schedule(terms)
        bond = ql_fixed_rate_bond(terms, periods)
        dc, settle = ql_day_counter(terms.day_count, ql_schedule(terms, periods)), ql_date(terms.settlement_date)
        ql_price = Decimal(str(bond.dirtyPrice(float(yield_rate), dc, ql.Compounded, ql.Semiannual, settle) * 10))
        output.append(compare_decimal(f"yield-scenario-{yield_rate}", "semiannual", _case_inputs(yield_rate=yield_rate),
            bf.dirty_price, ql_price, absolute_tolerance=Decimal("0.03"),
            explanation="Includes zero/negative yield and premium/discount cases; cent coupon rounding bound is applied."))
    # Accrued-interest and settlement treatment before and after a coupon payment date.
    for label, settlement_date in (("before-coupon", date(2024, 7, 30)),
                                   ("after-coupon", date(2024, 8, 1))):
        terms = _terms(settlement_date=settlement_date)
        periods = generate_coupon_schedule(terms)
        bf = price_bond(terms, Decimal("0.05"), CompoundingConvention.SEMI_ANNUAL)
        bond = ql_fixed_rate_bond(terms, periods)
        schedule = ql_schedule(terms, periods)
        dc, settlement = ql_day_counter(terms.day_count, schedule), ql_date(settlement_date)
        scale = float(terms.face_value) / 100.0
        ql_dirty = Decimal(str(bond.dirtyPrice(0.05, dc, ql.Compounded, ql.Semiannual, settlement) * scale))
        ql_clean = Decimal(str(bond.cleanPrice(0.05, dc, ql.Compounded, ql.Semiannual, settlement) * scale))
        ql_accrued = Decimal(str(bond.accruedAmount(settlement) * scale))
        for measure, bf_value, ql_value in (("dirty", bf.dirty_price, ql_dirty),
                ("clean", bf.clean_price, ql_clean), ("accrued", bf.accrued_interest, ql_accrued)):
            output.append(compare_decimal(f"settlement-{label}-{measure}", "ACT/ACT ICMA",
                _case_inputs(settlement=settlement_date), bf_value, ql_value,
                absolute_tolerance=Decimal("0.03"), explanation="Explicit settlement immediately before/after the coupon date; cent accrual/coupon rounding included."))
    return output


def _curve_cases() -> list[ComparisonResult]:
    output = []
    for method in InterpolationMethod:
        curve = ZeroCurve("ql-check", "USD", date(2025, 1, 1),
            (CurveNode(date(2026, 1, 1), Decimal("0.03")),
             CurveNode(date(2027, 1, 1), Decimal("0.04"))),
            CompoundingConvention.CONTINUOUS, DayCountConvention.ACT_365_FIXED, method)
        ql_ts = ql_curve(curve)
        query = date(2026, 7, 2)
        ql_df = Decimal(str(ql_ts.discount(ql_date(query))))
        bf_df = curve_discount_factor(curve, query)
        output.append(compare_decimal(f"curve-discount-{method.value}", method.value,
            _case_inputs(valuation_date=curve.valuation_date, query=query), bf_df, ql_df,
            absolute_tolerance=Decimal("1e-12"), explanation="QuantLib ZeroCurve linear-zero or DiscountCurve LogLinear maps the same dates and nodes."))
        bf_zero = interpolate_zero_rate(curve, query)
        ql_zero = Decimal(str(ql_ts.zeroRate(ql_date(query), ql_day_counter(curve.day_count),
            ql.Continuous, ql.Annual, True).rate()))
        output.append(compare_decimal(f"curve-zero-rate-{method.value}", method.value,
            _case_inputs(valuation_date=curve.valuation_date, query=query), bf_zero, ql_zero,
            absolute_tolerance=Decimal("1e-12"), explanation="Zero rate at the same interior date, day count, and continuous compounding convention."))
        start, end = date(2026, 1, 1), date(2027, 1, 1)
        bf_forward = calculate_forward_rate(curve, start, end, ForwardCompounding.CONTINUOUS).forward_rate
        ql_forward = Decimal(str(ql_ts.forwardRate(ql_date(start), ql_date(end),
            ql_day_counter(curve.day_count), ql.Continuous, ql.Annual).rate()))
        output.append(compare_decimal(f"curve-forward-{method.value}", "continuous", _case_inputs(start=start, end=end),
            bf_forward, ql_forward, absolute_tolerance=Decimal("1e-12"),
            explanation="Continuous forward rate reconstructed from the same interpolated discount factors."))
        bf_simple = calculate_forward_rate(curve, start, end, ForwardCompounding.SIMPLE).forward_rate
        ql_simple = Decimal(str(ql_ts.forwardRate(ql_date(start), ql_date(end),
            ql_day_counter(curve.day_count), ql.Simple, ql.Once).rate()))
        output.append(compare_decimal(f"curve-forward-simple-{method.value}", "simple", _case_inputs(start=start, end=end),
            bf_simple, ql_simple, absolute_tolerance=Decimal("1e-12"),
            explanation="Simple forward rate uses the same discount-factor ratio and curve day-count accrual fraction."))
    # Curve-based fixed-rate bond present value versus QuantLib term-structure pricing.
    valuation = date(2025, 1, 1)
    terms = _terms(issue_date=valuation, settlement_date=valuation, maturity_date=date(2027, 1, 1),
        day_count=DayCountConvention.ACT_365_FIXED, coupon_frequency=CouponFrequency.SEMI_ANNUAL,
        end_of_month=False)
    nodes = tuple(CurveNode(day, Decimal(rate)) for day, rate in (
        (date(2025, 7, 1), "0.03"), (date(2026, 1, 1), "0.032"),
        (date(2026, 7, 1), "0.034"), (date(2027, 1, 1), "0.036")))
    curve = ZeroCurve("curve-price-ref", "USD", valuation, nodes,
        CompoundingConvention.CONTINUOUS, DayCountConvention.ACT_365_FIXED)
    bf = price_bond_from_curve(terms, curve, "USD")
    periods = generate_coupon_schedule(terms)
    ql_bond = ql_fixed_rate_bond(terms, periods)
    ql_value = Decimal(str(ql.BondFunctions.dirtyPrice(ql_bond, ql_curve(curve), ql_date(valuation)) * 10))
    output.append(compare_decimal("curve-bond-dirty-price", "continuous zero curve / linear zero",
        _case_inputs(face=terms.face_value, currency="USD", settlement=valuation), bf.dirty_price, ql_value,
        absolute_tolerance=Decimal("0.03"), explanation="Same curve nodes, interpolation, day count, and outstanding coupon dates; tolerance includes cent coupon rounding."))
    settlement = date(2025, 4, 1)
    settled_terms = _terms(issue_date=valuation, settlement_date=settlement, maturity_date=date(2027, 1, 1),
        day_count=DayCountConvention.ACT_365_FIXED, coupon_frequency=CouponFrequency.SEMI_ANNUAL,
        end_of_month=False)
    settled_nodes = (CurveNode(settlement, Decimal("0.029")), *nodes)
    settled_curve = ZeroCurve("curve-price-settlement-ref", "USD", valuation, settled_nodes,
        CompoundingConvention.CONTINUOUS, DayCountConvention.ACT_365_FIXED)
    settled_bf = price_bond_from_curve(settled_terms, settled_curve, "USD")
    settled_periods = generate_coupon_schedule(settled_terms)
    settled_bond = ql_fixed_rate_bond(settled_terms, settled_periods)
    settled_q = Decimal(str(ql.BondFunctions.dirtyPrice(settled_bond, ql_curve(settled_curve),
        ql_date(settlement)) * 10))
    output.append(compare_decimal("curve-bond-settlement-relative-price", "continuous zero curve / linear zero",
        _case_inputs(valuation_date=valuation, settlement=settlement, currency="USD"), settled_bf.dirty_price,
        settled_q, absolute_tolerance=Decimal("0.03"),
        explanation="Settlement is after curve valuation; both engines normalize payment discount factors to the settlement date."))
    return output


def run_reference_comparisons() -> list[ComparisonResult]:
    """Run deterministic cases only when caller has confirmed QuantLib is importable."""
    return _day_count_cases() + _schedule_cases() + _bond_cases() + _curve_cases()
