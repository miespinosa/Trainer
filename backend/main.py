"""FastAPI application entrypoint."""

import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import asyncpg
from fastapi import FastAPI
from fastapi.responses import FileResponse

from backend.auth_router import auth_router
from backend.auth_router import get_repository as auth_get_repo
from backend.chat_router import chat_router
from backend.chat_router import get_llm as chat_get_llm
from backend.chat_router import get_repository as chat_get_repo
from backend.conversation import GroqProvider, LLMProvider, OllamaProvider
from backend.ingestion import IngestionService
from backend.repository import AthleteStateRepository
from backend.router import get_repository, router
from backend.strava_client import StravaClient
from backend.webhook_router import get_ingestion_service, webhook_router

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://localhost:5432/trainer")


def _create_llm_provider() -> LLMProvider | None:
    """Create LLM provider from environment config."""
    groq_key = os.environ.get("GROQ_API_KEY")
    if groq_key:
        model = os.environ.get("GROQ_MODEL", "llama-3.1-8b-instant")
        return GroqProvider(api_key=groq_key, model=model)

    ollama_url = os.environ.get("OLLAMA_URL")
    if ollama_url:
        model = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")
        return OllamaProvider(base_url=ollama_url, model=model)

    return None  # fallback mode


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage connection pool lifecycle."""
    pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)
    repo = AthleteStateRepository(pool)
    strava = StravaClient()
    ingestion = IngestionService(repo, strava)
    llm = _create_llm_provider()

    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[chat_get_repo] = lambda: repo
    app.dependency_overrides[auth_get_repo] = lambda: repo
    app.dependency_overrides[get_ingestion_service] = lambda: ingestion
    app.dependency_overrides[chat_get_llm] = lambda: llm
    yield
    await pool.close()


app = FastAPI(title="Trainer - AI Coaching", version="0.3.0", lifespan=lifespan)
app.include_router(router)
app.include_router(webhook_router)
app.include_router(chat_router)
app.include_router(auth_router)


@app.get("/health")
async def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/")
async def index() -> FileResponse:
    """Serve chat UI."""
    return FileResponse("backend/static/index.html")
