"""
Shared pytest fixtures.

Strategy: DB sessions are fully mocked (AsyncMock) so tests run without a
live database or aiosqlite.  Unit tests mock everything below the route layer.
Integration tests exercise the full HTTP stack with mocked DB/Redis.
"""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.database import get_db
from app.core.redis_client import get_redis
from app.core.security import create_access_token, hash_password
from app.main import create_app
from app.models.user import User


# ─── Settings override ───────────────────────────────────────────────────────
@pytest.fixture(scope="session")
def test_settings() -> Settings:
    return Settings(
        APP_ENV="testing",
        SECRET_KEY="test-secret-key-for-pytest-only",
        DATABASE_URL="postgresql+asyncpg://test:test@localhost/test",
        REDIS_URL="redis://localhost:6379/1",
        OPENAI_API_KEY="sk-test-key",
    )


# ─── Mock database session ───────────────────────────────────────────────────
@pytest.fixture
def mock_db() -> AsyncMock:
    """
    Returns an AsyncMock that mimics SQLAlchemy AsyncSession.
    Configure .execute.return_value inside individual tests to control query
    results.
    """
    session = AsyncMock()
    session.execute = AsyncMock()
    session.flush = AsyncMock()
    session.refresh = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    session.add = MagicMock()
    return session


# ─── Mock Redis ──────────────────────────────────────────────────────────────
@pytest.fixture
def mock_redis() -> AsyncMock:
    redis = AsyncMock()
    redis.ping = AsyncMock(return_value=True)
    redis.get = AsyncMock(return_value=None)
    redis.set = AsyncMock(return_value=True)
    redis.setex = AsyncMock(return_value=True)
    redis.delete = AsyncMock(return_value=1)
    redis.exists = AsyncMock(return_value=0)
    redis.lrange = AsyncMock(return_value=[])
    redis.rpush = AsyncMock(return_value=1)
    redis.expire = AsyncMock(return_value=True)
    return redis


# ─── Pre-built user objects (no DB required) ────────────────────────────────
def _build_user(
    uid: str,
    email: str,
    full_name: str,
    role: str,
    password: str = "Test@1234",
    is_active: bool = True,
) -> User:
    """Create a SQLAlchemy User instance without a live session."""
    from datetime import datetime, timezone
    user = User(
        email=email,
        full_name=full_name,
        hashed_password=hash_password(password),
        role=role,
        is_active=is_active,
    )
    # Override PK with deterministic value for predictable tests
    user.id = uuid.UUID(uid)
    user.created_at = datetime.now(timezone.utc)
    user.updated_at = datetime.now(timezone.utc)
    return user


@pytest.fixture
def applicant_user() -> User:
    return _build_user(
        uid="aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
        email="applicant@test.com",
        full_name="Test Applicant",
        role="applicant",
    )


@pytest.fixture
def officer_user() -> User:
    return _build_user(
        uid="bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
        email="officer@test.com",
        full_name="Test Officer",
        role="officer",
    )


@pytest.fixture
def admin_user() -> User:
    return _build_user(
        uid="cccccccc-cccc-cccc-cccc-cccccccccccc",
        email="admin@test.com",
        full_name="Test Admin",
        role="admin",
    )


# ─── JWT tokens ──────────────────────────────────────────────────────────────
@pytest.fixture
def applicant_token(applicant_user: User) -> str:
    return create_access_token(subject=str(applicant_user.id), role="applicant")


@pytest.fixture
def officer_token(officer_user: User) -> str:
    return create_access_token(subject=str(officer_user.id), role="officer")


@pytest.fixture
def auth_headers(applicant_token: str) -> dict:
    return {"Authorization": f"Bearer {applicant_token}"}


@pytest.fixture
def officer_headers(officer_token: str) -> dict:
    return {"Authorization": f"Bearer {officer_token}"}


# ─── FastAPI test app with overridden dependencies ───────────────────────────
@pytest.fixture
def app(mock_db: AsyncMock, mock_redis: AsyncMock) -> FastAPI:
    """
    Returns the FastAPI app with DB and Redis fully mocked.
    Routes that need specific DB results should further configure mock_db
    inside their test bodies.
    """
    _app = create_app()

    async def _override_db():
        yield mock_db

    async def _override_redis():
        return mock_redis

    _app.dependency_overrides[get_db] = _override_db
    _app.dependency_overrides[get_redis] = _override_redis
    return _app


@pytest_asyncio.fixture
async def client(app: FastAPI) -> AsyncClient:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as c:
        yield c
