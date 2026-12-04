"""Discrepancy classification without changing core engine outputs."""
from dataclasses import dataclass
from enum import Enum


class DiscrepancyClass(str, Enum):
    BONDFORGE_DEFECT = "bondforge_implementation_defect"
    CONVENTION_MISMATCH = "reference_convention_mismatch"
    UNSUPPORTED = "unsupported_reference_feature"
    NUMERICAL = "numerical_precision_difference"
    UNRESOLVED = "unresolved_discrepancy"


@dataclass(frozen=True)
class Discrepancy:
    case_id: str
    classification: DiscrepancyClass
    inputs_verified: bool
    convention_mapping: str
    explanation: str
    correction_proposal: str | None = None
