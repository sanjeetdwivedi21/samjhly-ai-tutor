
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import ask, documents, health, learning, progress, topics
from app.core.config import get_settings
from app.core.errors import error_response, register_error_handlers
from app.services.ai.base import AIProviderError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

for noisy_logger in ("httpx", "httpx2", "httpcore", "openai"):
    logging.getLogger(noisy_logger).setLevel(logging.WARNING)

settings = get_settings()

app = FastAPI(title=settings.app_name, version="0.6.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,

    # Allows production and preview deployments of this Vercel project
    allow_origin_regex=(
        r"https://samjhly-ai-tutor"
        r"(?:-[a-zA-Z0-9-]+)?"
        r"\.vercel\.app"
    ),

    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_error_handlers(app)

AI_ERROR_STATUS = {
    "ai_rate_limited": 429,
    "ai_auth_error": 503,
    "ai_model_unavailable": 503,
    "ai_not_configured": 503,
}


@app.exception_handler(AIProviderError)
async def handle_ai_error(
    _request: Request,
    error: AIProviderError
) -> JSONResponse:
    return error_response(
        AI_ERROR_STATUS.get(error.code, 502),
        error.code,
        error.message
    )


app.include_router(health.router)
app.include_router(documents.router)
app.include_router(topics.router)
app.include_router(ask.router)
app.include_router(learning.router)
app.include_router(progress.router)
