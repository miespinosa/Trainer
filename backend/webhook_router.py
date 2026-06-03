"""Strava webhook endpoints."""

from fastapi import APIRouter, Depends, Query, Response

from backend.domain.ingestion import StravaWebhookEvent
from backend.ingestion import IngestionService

webhook_router = APIRouter(prefix="/api/v1/strava", tags=["Strava Webhook"])


async def get_ingestion_service() -> IngestionService:
    """Dependency placeholder — overridden at app startup."""
    raise NotImplementedError


@webhook_router.get("/webhook")
async def webhook_validation(
    hub_mode: str = Query(alias="hub.mode"),
    hub_challenge: str = Query(alias="hub.challenge"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
) -> dict:
    """Respond to Strava webhook subscription validation."""
    return {"hub.challenge": hub_challenge}


@webhook_router.post("/webhook", status_code=200)
async def webhook_event(
    event: StravaWebhookEvent,
    service: IngestionService = Depends(get_ingestion_service),
) -> Response:
    """Receive Strava webhook event and trigger ingestion."""
    await service.handle_webhook(event)
    return Response(status_code=200)
