from contextlib import asynccontextmanager

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse, RedirectResponse

from app.core.config import settings
from app.core.redis_client import close_redis, get_redis

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("startup env=%s version=%s", settings.APP_ENV, settings.APP_VERSION)
    try:
        redis = await get_redis()
        await redis.ping()
        logger.info("redis connected")
    except Exception as exc:
        # Redis is optional — app functions without it (chat memory won't persist)
        logger.warning("redis unavailable — chat history disabled (%s)", exc)
    yield
    await close_redis()
    logger.info("shutdown")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_TITLE,
        description=settings.APP_DESCRIPTION,
        version=settings.APP_VERSION,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        lifespan=lifespan,
    )

    # ─── Middleware ──────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    if settings.is_production:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=["*"])

    # ─── Routers ─────────────────────────────────────────────────
    from app.api.routes import auth, applications, decisions, documents, chat

    app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
    app.include_router(
        applications.router, prefix="/api/v1/applications", tags=["Applications"]
    )
    app.include_router(
        decisions.router, prefix="/api/v1/decisions", tags=["Decisions"]
    )
    app.include_router(
        documents.router, prefix="/api/v1/documents", tags=["Documents"]
    )
    app.include_router(chat.router, prefix="/api/v1/chat", tags=["Chat"])

    # ─── Root redirect ───────────────────────────────────────────
    @app.get("/", include_in_schema=False)
    async def root():
        """Redirect bare root to the interactive API docs."""
        return RedirectResponse(url="/docs")

    # ─── Health endpoint ─────────────────────────────────────────
    @app.get("/health", tags=["Health"], response_model=dict)
    async def health_check():
        from sqlalchemy import text
        from app.core.database import AsyncSessionLocal
        from app.core.redis_client import get_redis as _get_redis

        db_status = "disconnected"
        redis_status = "disconnected"

        try:
            async with AsyncSessionLocal() as session:
                await session.execute(text("SELECT 1"))
            db_status = "connected"
        except Exception as exc:
            logger.warning("health.db_check_failed", error=str(exc))

        try:
            r = await _get_redis()
            await r.ping()
            redis_status = "connected"
        except Exception as exc:
            logger.warning("health.redis_check_failed", error=str(exc))

        return JSONResponse(
            content={
                "status": "healthy",
                "database": db_status,
                "redis": redis_status,
                "version": settings.APP_VERSION,
                "environment": settings.APP_ENV,
            }
        )

    return app


app = create_app()
