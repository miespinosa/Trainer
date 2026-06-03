"""Domain models for physiological pattern detection."""

from enum import StrEnum

from pydantic import BaseModel


class PatternType(StrEnum):
    FITNESS_BUILDING = "fitness_building"
    FITNESS_PLATEAU = "fitness_plateau"
    DETRAINING = "detraining"
    OVERREACHING = "overreaching"
    FRESHENING = "freshening"


class TrainingPhase(StrEnum):
    BUILDING = "building"
    MAINTAINING = "maintaining"
    DETRAINING = "detraining"
    OVERREACHING = "overreaching"
    TAPERING = "tapering"
    UNKNOWN = "unknown"


class DetectedPattern(BaseModel):
    pattern: PatternType
    confidence: float  # 0-1
    detail: str


class PatternAssessment(BaseModel):
    patterns: list[DetectedPattern]
    training_phase: TrainingPhase
