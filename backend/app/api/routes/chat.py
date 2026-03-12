import json
import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.core.redis_client import get_redis
from app.services.ai.chat_agent import chat, stream_chat
from app.services.ai.prompt_templates import detect_injection

logger = logging.getLogger(__name__)


class _NullRedis:
    """Fallback no-op Redis client used when Redis is unavailable."""
    async def lrange(self, *a, **kw): return []
    async def rpush(self, *a, **kw): return 0
    async def expire(self, *a, **kw): return 0
    async def ping(self, *a, **kw): return False


async def _get_redis_safe():
    """Returns the real Redis client, or a no-op fallback if unavailable."""
    try:
        r = await get_redis()
        await r.ping()
        return r
    except Exception as exc:
        logger.warning("chat.redis_unavailable — history disabled (%s)", exc)
        return _NullRedis()

router = APIRouter()

INJECTION_ERROR = {
    "error": "message_rejected",
    "detail": "Your message contains content that cannot be processed by the lending assistant.",
    "code": "PROMPT_INJECTION_DETECTED",
}


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    application_id: Optional[str] = None
    session_id: Optional[str] = None  # auto-generated if not provided


class ChatResponse(BaseModel):
    session_id: str
    response: str
    message_id: str


class HistoryEntry(BaseModel):
    role: str
    content: str


class ChatHistoryResponse(BaseModel):
    session_id: str
    history: list[HistoryEntry]


@router.post(
    "",
    response_model=ChatResponse,
    summary="Send a message to the AI lending assistant",
)
async def send_message(
    payload: ChatRequest,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    redis = await _get_redis_safe()
    session_id = payload.session_id or f"{current_user['sub']}:{uuid.uuid4()}"

    try:
        response_text = await chat(
            message=payload.message,
            session_id=session_id,
            redis=redis,
            application_id=payload.application_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=INJECTION_ERROR,
        )

    return ChatResponse(
        session_id=session_id,
        response=response_text,
        message_id=str(uuid.uuid4()),
    )


@router.get(
    "/stream",
    summary="Streaming SSE chat with the AI lending assistant",
)
async def stream_message(
    message: str,
    current_user: CurrentUser,
    session_id: Optional[str] = None,
    application_id: Optional[str] = None,
) -> StreamingResponse:
    redis = await _get_redis_safe()
    _session_id = session_id or f"{current_user['sub']}:{uuid.uuid4()}"

    # Inline safety check before starting the stream
    is_injection, _ = detect_injection(message)
    if is_injection:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=INJECTION_ERROR,
        )

    async def event_generator():
        # Send session_id as first event
        yield f"data: {json.dumps({'type': 'session', 'session_id': _session_id})}\n\n"

        try:
            async for chunk in stream_chat(
                message=message,
                session_id=_session_id,
                redis=redis,
                application_id=application_id,
            ):
                yield f"data: {json.dumps({'type': 'token', 'text': chunk})}\n\n"
        except ValueError as exc:
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)})}\n\n"

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get(
    "/history",
    response_model=ChatHistoryResponse,
    summary="Get conversation history for a session",
)
async def get_history(
    session_id: str,
    current_user: CurrentUser,
) -> ChatHistoryResponse:
    redis = await _get_redis_safe()
    from app.services.ai.chat_agent import _get_history
    history = await _get_history(redis, session_id)

    return ChatHistoryResponse(
        session_id=session_id,
        history=[HistoryEntry(role=h["role"], content=h["content"]) for h in history],
    )
