"""
Integration tests for /api/v1/auth endpoints.
Uses mock DB — no live database required.
"""
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import AsyncClient

from app.core.security import hash_password
from app.models.user import User


def _make_scalar_result(value):
    """Helper: create a mock that behaves like scalar_one_or_none()."""
    result = MagicMock()
    result.scalar_one_or_none = MagicMock(return_value=value)
    return result


def _make_user(
    email="test@example.com",
    role="applicant",
    password="Test@1234",
    is_active=True,
) -> User:
    """Build a User instance the proper SQLAlchemy way (via __init__)."""
    user = User(
        email=email,
        full_name="Test User",
        hashed_password=hash_password(password),
        role=role,
        is_active=is_active,
    )
    user.id = uuid.uuid4()
    user.created_at = datetime.now(timezone.utc)
    user.updated_at = datetime.now(timezone.utc)
    return user


def _make_refresh_side_effect(user: User):
    """Make db.refresh populate server-side fields on the passed object."""
    async def _refresh(obj):
        obj.id = uuid.uuid4()
        obj.created_at = datetime.now(timezone.utc)
        obj.updated_at = datetime.now(timezone.utc)
        obj.is_active = True
    return _refresh


@pytest.mark.integration
class TestRegister:
    async def test_register_new_user(self, client: AsyncClient, mock_db: AsyncMock):
        # No existing user with this email
        mock_db.execute.return_value = _make_scalar_result(None)
        # Make db.refresh populate server-side defaults on the user object
        mock_db.refresh.side_effect = _make_refresh_side_effect(None)

        resp = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "newuser@example.com",
                "password": "Valid@1234",
                "full_name": "New User",
                "role": "applicant",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["email"] == "newuser@example.com"
        assert data["role"] == "applicant"
        assert "id" in data
        assert "hashed_password" not in data

    async def test_register_duplicate_email_returns_409(self, client: AsyncClient, mock_db: AsyncMock):
        existing = _make_user(email="dup@example.com")
        mock_db.execute.return_value = _make_scalar_result(existing)

        resp = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "dup@example.com",
                "password": "Valid@1234",
                "full_name": "Dup User",
                "role": "applicant",
            },
        )
        assert resp.status_code == 409

    async def test_register_weak_password_returns_422(self, client: AsyncClient, mock_db: AsyncMock):
        resp = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "weak@example.com",
                "password": "weakpassword",
                "full_name": "Weak User",
                "role": "applicant",
            },
        )
        assert resp.status_code == 422

    async def test_register_invalid_email_returns_422(self, client: AsyncClient):
        resp = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "not-an-email",
                "password": "Valid@1234",
                "full_name": "Bad Email",
                "role": "applicant",
            },
        )
        assert resp.status_code == 422

    async def test_register_invalid_role_returns_422(self, client: AsyncClient):
        resp = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "role@example.com",
                "password": "Valid@1234",
                "full_name": "Bad Role",
                "role": "superadmin",
            },
        )
        assert resp.status_code == 422

    async def test_register_missing_fields_returns_422(self, client: AsyncClient):
        resp = await client.post("/api/v1/auth/register", json={"email": "x@x.com"})
        assert resp.status_code == 422


@pytest.mark.integration
class TestLogin:
    async def test_login_returns_token(self, client: AsyncClient, mock_db: AsyncMock):
        user = _make_user(email="applicant@test.com")
        mock_db.execute.return_value = _make_scalar_result(user)

        resp = await client.post(
            "/api/v1/auth/token",
            data={"username": "applicant@test.com", "password": "Test@1234"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["email"] == "applicant@test.com"

    async def test_login_wrong_password_returns_401(self, client: AsyncClient, mock_db: AsyncMock):
        user = _make_user(email="applicant@test.com")
        mock_db.execute.return_value = _make_scalar_result(user)

        resp = await client.post(
            "/api/v1/auth/token",
            data={"username": "applicant@test.com", "password": "WrongPass@1"},
        )
        assert resp.status_code == 401

    async def test_login_unknown_email_returns_401(self, client: AsyncClient, mock_db: AsyncMock):
        mock_db.execute.return_value = _make_scalar_result(None)

        resp = await client.post(
            "/api/v1/auth/token",
            data={"username": "nobody@example.com", "password": "Test@1234"},
        )
        assert resp.status_code == 401

    async def test_login_inactive_user_returns_403(self, client: AsyncClient, mock_db: AsyncMock):
        user = _make_user(email="inactive@test.com", is_active=False)
        mock_db.execute.return_value = _make_scalar_result(user)

        resp = await client.post(
            "/api/v1/auth/token",
            data={"username": "inactive@test.com", "password": "Test@1234"},
        )
        assert resp.status_code == 403


@pytest.mark.integration
class TestGetMe:
    async def test_get_me_returns_profile(
        self, client: AsyncClient, mock_db: AsyncMock, auth_headers: dict, applicant_user: User
    ):
        mock_db.execute.return_value = _make_scalar_result(applicant_user)
        resp = await client.get("/api/v1/auth/me", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["email"] == "applicant@test.com"

    async def test_get_me_without_token_returns_401(self, client: AsyncClient):
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 401

    async def test_get_me_with_invalid_token_returns_401(self, client: AsyncClient):
        resp = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid.token.here"},
        )
        assert resp.status_code == 401
