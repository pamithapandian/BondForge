"""Structured tolerance comparison records for independent references."""
from dataclasses import asdict, dataclass
from decimal import Decimal, localcontext
from typing import Any


@dataclass(frozen=True)
class ComparisonResult:
    case_id: str
    convention: str
    inputs: dict[str, Any]
    bondforge_result: str
    reference_result: str
    absolute_difference: str
    relative_difference: str
    absolute_tolerance: str
    relative_tolerance: str
    status: str
    explanation: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compare_decimal(case_id: str, convention: str, inputs: dict[str, Any], bondforge: Decimal,
                    reference: Decimal, *, absolute_tolerance: Decimal,
                    relative_tolerance: Decimal = Decimal(0), explanation: str = "") -> ComparisonResult:
    if not bondforge.is_finite() or not reference.is_finite():
        raise ValueError("comparison values must be finite Decimal values")
    with localcontext() as context:
        context.prec = 34
        absolute = abs(bondforge - reference)
        denominator = max(abs(reference), Decimal("1e-30"))
        relative = absolute / denominator
    passed = absolute <= absolute_tolerance or relative <= relative_tolerance
    return ComparisonResult(case_id, convention, inputs, str(bondforge), str(reference), str(absolute),
                            str(relative), str(absolute_tolerance), str(relative_tolerance),
                            "pass" if passed else "fail", explanation)
