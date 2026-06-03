"""Conversational coaching — LLM-powered contextual responses."""

from typing import Protocol

import httpx

from backend.domain.athlete_state import AthleteState
from backend.domain.coaching import CoachingInsights
from backend.domain.fatigue import FatigueAssessment
from backend.domain.patterns import PatternAssessment
from pydantic import BaseModel


class CoachingResponse(BaseModel):
    message: str
    insights_used: list[str]
    fallback: bool = False


class LLMProvider(Protocol):
    async def generate(self, system_prompt: str, user_message: str) -> str: ...


class GroqProvider:
    """Groq LLM provider (free tier, OpenAI-compatible)."""

    def __init__(self, api_key: str, model: str = "llama-3.1-8b-instant") -> None:
        self._api_key = api_key
        self._model = model

    async def generate(self, system_prompt: str, user_message: str) -> str:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={
                    "model": self._model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                },
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]


class OllamaProvider:
    """Ollama LLM provider for local development."""

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.1:8b") -> None:
        self._base_url = base_url
        self._model = model

    async def generate(self, system_prompt: str, user_message: str) -> str:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{self._base_url}/v1/chat/completions",
                json={
                    "model": self._model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                },
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]


def build_system_prompt(
    state: AthleteState,
    fatigue: FatigueAssessment,
    patterns: PatternAssessment,
    insights: CoachingInsights,
) -> str:
    """Construct system prompt with full athlete context."""
    return f"""You are an experienced endurance cycling coach. Respond concisely (2-4 sentences).

ATHLETE STATE:
- CTL (fitness): {state.ctl}
- ATL (fatigue): {state.atl}
- TSB (form): {state.tsb}
- Readiness: {state.readiness_score}/100

FATIGUE ASSESSMENT:
- Level: {fatigue.fatigue_level.value}
- Recommendation: {fatigue.recommendation.value}

TRAINING PHASE: {patterns.training_phase.value}

COACHING SUMMARY: {insights.summary}
SUGGESTED ACTION: {insights.suggested_action}

RULES:
- Only reference metrics provided above. Do not invent numbers.
- Stay grounded in the data. If unsure, say so.
- If the question is outside training scope, redirect politely.
- Be encouraging but honest."""


async def generate_coaching_response(
    user_message: str,
    state: AthleteState,
    fatigue: FatigueAssessment,
    patterns: PatternAssessment,
    insights: CoachingInsights,
    llm: LLMProvider | None = None,
) -> CoachingResponse:
    """Generate a coaching response, falling back to structured insights if LLM unavailable."""
    insights_used = [i.source for i in insights.insights]

    if llm is None:
        return CoachingResponse(
            message=f"{insights.summary} {insights.suggested_action}",
            insights_used=insights_used,
            fallback=True,
        )

    system_prompt = build_system_prompt(state, fatigue, patterns, insights)
    try:
        message = await llm.generate(system_prompt, user_message)
    except (httpx.HTTPError, httpx.ConnectError, Exception):
        return CoachingResponse(
            message=f"{insights.summary} {insights.suggested_action}",
            insights_used=insights_used,
            fallback=True,
        )

    return CoachingResponse(message=message, insights_used=insights_used, fallback=False)
