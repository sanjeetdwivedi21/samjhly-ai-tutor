import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import documents, health
from app.core.config import get_settings
from app.core.errors import register_error_handlers

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
# These libraries log every HTTP request at INFO level, which is just noise here.
for noisy_logger in ("httpx", "httpx2", "httpcore", "openai"):
    logging.getLogger(noisy_logger).setLevel(logging.WARNING)

settings = get_settings()

app = FastAPI(title=settings.app_name, version="0.3.0")

register_error_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Session-Id"],
)

app.include_router(health.router)
app.include_router(documents.router)