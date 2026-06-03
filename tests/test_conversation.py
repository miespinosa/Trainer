"""Tests for conversational coaching."""

from datetime import date
from uuid import uuid4

import pytest

from backend.conversation import (
    CoachingResponse,
    build_system_prompt,
    generate_coaching_response,
)
from backend.domain.athlete_state import AthleteState
from backend.domain.coaching import CoachingInsights, Insight, InsightCategory, InsightPriority
from backend.domain.fatigue import FatigueAssessment, FatigueLevel, Recommendation
from backend.domain.patterns import PatternAssessment, TrainingPhase


@pytest.fixture
def state():
    return AthleteState(
        athlete_id=uuid4(), date=date(2025, 3, 15),
        ctl=52, atl=60, tsb=-8, readiness_score=55,
    )


@pytest.fixture
def fatigue():
    return FatigueAssessment(
        fatigue_level=FatigueLevel.LOW, signals=[], recommendation=Recommendation.PROCEED
    )


@pytest.fixture
def patterns():
    return PatternAssessment(patterns=[], training_phase=TrainingPhase.BUILDING)


@pytest.fixture
def insights():
    return CoachingInsights(
        summary="You're recovering well. Good to train.",
        insights=[Insight(
            category=InsightCategory.PATTERN, priority=InsightPriority.INFO,
            message="Fitness trending up.", source="fitness_building",
        )],
        suggested_action="Continue current training progression.",
    )


class TestFallbackWithoutLLM:
    @pytest.mark.asyncio
    async def test_returns_structured_insights(self, state, fatigue, patterns, insights):
        result = await generate_coaching_response(
            "How am I doing?", state, fatigue, patterns, insights, llm=None
        )
        assert result.fallback is True
        assert insights.summary in result.message
        assert insights.suggested_action in result.message
        assert "fitness_building" in result.insights_used


class TestFallbackOnLLMError:
    @pytest.mark.asyncio
    async def test_connection_error_falls_back(self, state, fatigue, patterns, insights):
        class FailingLLM:
            async def generate(self, system_prompt: str, user_message: str) -> str:
                raise ConnectionError("Ollama not running")

        result = await generate_coaching_response(
            "Should I train today?", state, fatigue, patterns, insights, llm=FailingLLM()
        )
        assert result.fallback is True
        assert result.message != ""


class TestWithMockLLM:
    @pytest.mark.asyncio
    async def test_uses_llm_response(self, state, fatigue, patterns, insights):
        class MockLLM:
            async def generate(self, system_prompt: str, user_message: str) -> str:
                return "Your fitness is building nicely with CTL at 52. Keep it up!"

        result = await generate_coaching_response(
            "How's my fitness?", state, fatigue, patterns, insights, llm=MockLLM()
        )
        assert result.fallback is False
        assert "52" in result.message
        assert result.insights_used == ["fitness_building"]


class TestSystemPrompt:
    def test_includes_athlete_context(self, state, fatigue, patterns, insights):
        prompt = build_system_prompt(state, fatigue, patterns, insights)
        assert "52" in prompt  # CTL
        assert "60" in prompt  # ATL
        assert "-8" in prompt  # TSB
        assert "low" in prompt  # fatigue level
        assert "building" in prompt  # training phase
        assert "recovering well" in prompt.lower()

    def test_includes_constraints(self, state, fatigue, patterns, insights):
        prompt = build_system_prompt(state, fatigue, patterns, insights)
        assert "Do not invent" in prompt


class TestInsightsUsed:
    @pytest.mark.asyncio
    async def test_lists_sources(self, state, fatigue, patterns, insights):
        result = await generate_coaching_response(
            "test", state, fatigue, patterns, insights, llm=None
        )
        assert result.insights_used == ["fitness_building"]
