"""Typed financial conventions and validated fixed-rate bond inputs."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum


class CouponFrequency(Enum):
    ANNUAL = 1
    SEMI_ANNUAL = 2
    QUARTERLY = 4
    MONTHLY = 12

    @property
    def months(self) -> int:
        return 12 // self.value


class DayCountConvention(str, Enum):
    ACT_ACT_ISDA = "ACT/ACT ISDA"
    ACT_ACT_ICMA = "ACT/ACT ICMA"
    ACT_365_FIXED = "ACT/365 Fixed"
    ACT_360 = "ACT/360"
    THIRTY_360_US = "30/360 US"
    THIRTY_E_360 = "30E/360"
    THIRTY_E_360_ISDA = "30E/360 ISDA"


class BusinessDayConvention(str, Enum):
    FOLLOWING = "following"
    MODIFIED_FOLLOWING = "modified_following"
    PRECEDING = "preceding"
    MODIFIED_PRECEDING = "modified_preceding"
    UNADJUSTED = "unadjusted"


class StubType(str, Enum):
    SHORT_FIRST = "short_first"
    LONG_FIRST = "long_first"
    SHORT_LAST = "short_last"
    LONG_LAST = "long_last"


@dataclass(frozen=True)
class BondTerms:
    issue_date: date
    settlement_date: date
    maturity_date: date
    coupon_frequency: CouponFrequency
    coupon_rate: Decimal
    face_value: Decimal
    day_count: DayCountConvention
    business_day_convention: BusinessDayConvention
    first_coupon_date: date | None = None
    last_coupon_date: date | None = None
    stub_type: StubType = StubType.SHORT_FIRST
    end_of_month: bool | None = None

    def __post_init__(self) -> None:
        for name, value in (("issue_date", self.issue_date), ("settlement_date", self.settlement_date), ("maturity_date", self.maturity_date)):
            if not isinstance(value, date):
                raise ValueError(f"{name} must be a date")
        if self.issue_date >= self.maturity_date:
            raise ValueError("issue_date must be before maturity_date")
        if not self.issue_date <= self.settlement_date < self.maturity_date:
            raise ValueError("settlement_date must be on or after issue_date and before maturity_date")
        if not isinstance(self.coupon_frequency, CouponFrequency):
            raise ValueError("coupon_frequency must be a CouponFrequency")
        if not isinstance(self.coupon_rate, Decimal) or not self.coupon_rate.is_finite() or self.coupon_rate < 0:
            raise ValueError("coupon_rate must be a finite, non-negative Decimal")
        if not isinstance(self.face_value, Decimal) or not self.face_value.is_finite() or self.face_value <= 0:
            raise ValueError("face_value must be a finite, positive Decimal")
        if not isinstance(self.day_count, DayCountConvention):
            raise ValueError("day_count must be a DayCountConvention")
        if not isinstance(self.business_day_convention, BusinessDayConvention):
            raise ValueError("business_day_convention must be a BusinessDayConvention")
        if not isinstance(self.stub_type, StubType):
            raise ValueError("stub_type must be a StubType")
        if self.end_of_month is not None and not isinstance(self.end_of_month, bool):
            raise ValueError("end_of_month must be bool or None")
        for label, coupon_date in (("first_coupon_date", self.first_coupon_date), ("last_coupon_date", self.last_coupon_date)):
            if coupon_date is not None:
                if not isinstance(coupon_date, date):
                    raise ValueError(f"{label} must be a date")
                if not self.issue_date < coupon_date < self.maturity_date:
                    raise ValueError(f"{label} must be strictly between issue_date and maturity_date")
        if self.first_coupon_date and self.last_coupon_date and self.first_coupon_date >= self.last_coupon_date:
            raise ValueError("first_coupon_date must be before last_coupon_date")
