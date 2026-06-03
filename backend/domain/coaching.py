"""Domain models for coaching insights."""

from enum import StrEnum

from pydantic import BaseModel


class InsightCategory(StrEnum):
    FATIGUE = "fatigue"
    PATTERN = "pattern"
    READINESS = "readiness"
    LOAD = "load"


class InsightPriority(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ALERT = "alert"


class Insight(BaseModel):
    category: InsightCategory
    priority: InsightPriority
    message: str
    source: str


class CoachingInsights(BaseModel):
    summary: str
    insights: list[Insight]
    suggested_action: str
