import uuid

from fastapi import Header

from app.core.errors import AppError


def get_session_id(x_session_id: str | None = Header(default=None)) -> str:
    """The anonymous session that owns documents. This is NOT user authentication."""
    if not x_session_id:
        raise AppError(400, "missing_session", "The X-Session-Id header is required.")
    try:
        return str(uuid.UUID(x_session_id))
    except ValueError:
        raise AppError(400, "invalid_session", "The X-Session-Id header must be a valid UUID.") from None