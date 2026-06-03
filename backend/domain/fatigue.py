"""Domain models for fatigue detection."""

from enum import StrEnum

from pydantic import BaseModel


class FatigueLevel(StrEnum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class Severity(StrEnum):
    MODERATE = "moderate"
    HIGH = "high"


class Recommendation(StrEnum):
    PROCEED = "proceed"
    REDUCE = "reduce"
    REST = "rest"


class FatigueSignal(BaseModel):
    name: str
    severity: Severity
    detail: str


class FatigueAssessment(BaseModel):
    fatigue_level: FatigueLevel
    signals: list[FatigueSignal]
    recommendation: Recommendation
