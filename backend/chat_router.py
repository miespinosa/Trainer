"""Chat endpoint — connects the full coaching pipeline end-to-end."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.coaching import generate_insights
from backend.conversation import CoachingResponse, LLMProvider, generate_coaching_response
from backend.domain.athlete_state import AthleteState
from backend.fatigue import assess_fatigue
from backend.patterns import detect_patterns
from backend.repository import AthleteStateRepository

chat_router = APIRouter(prefix="/api/v1", tags=["Coaching"])


async def get_repository() -> AthleteStateRepository:
    raise NotImplementedError


async def get_llm() -> LLMProvider | None:
    raise NotImplementedError


class ChatRequest(BaseModel):
    message: str


@chat_router.post("/athletes/{athlete_id}/chat", response_model=CoachingResponse)
async def chat(
    athlete_id: UUID,
    request: ChatRequest,
    repo: AthleteStateRepository = Depends(get_repository),
    llm: LLMProvider | None = Depends(get_llm),
) -> CoachingResponse:
    """Full coaching pipeline: state → fatigue → patterns → insights → response."""
    # Get current state
    current = await repo.get_latest_state(athlete_id)
    if not current:
        raise HTTPException(status_code=404, detail="No state found for athlete")

    # Get recent state history (14 days)
    recent_states = await repo.get_recent_states(athlete_id, days=14)

    # Get CTL from 7 days ago for ramp rate
    ctl_7_days_ago = recent_states[0].ctl if len(recent_states) >= 7 else None

    # Get recent sleep scores
    recent_sleep = await repo.get_recent_sleep_scores(athlete_id, days=3)

    # Run fatigue detection
    fatigue = assess_fatigue(
        current=current,
        recent_states=recent_states,
        ctl_7_days_ago=ctl_7_days_ago,
        recent_sleep_scores=recent_sleep if recent_sleep else None,
    )

    # Run pattern detection
    patterns = detect_patterns(recent_states)

    # Generate coaching insights
    insights = generate_insights(fatigue, patterns, current)

    # Generate conversational response
    return await generate_coaching_response(
        user_message=request.message,
        state=current,
        fatigue=fatigue,
        patterns=patterns,
        insights=insights,
        llm=llm,
    )
