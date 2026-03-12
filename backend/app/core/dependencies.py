from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


async def get_current_user_payload(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        user_id: str | None = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        return payload
    except JWTError:
        raise credentials_exception


def require_role(*roles: str):
    """Dependency factory that enforces one of the given roles."""

    async def _check(
        payload: Annotated[dict, Depends(get_current_user_payload)],
    ) -> dict:
        role = payload.get("role", "")
        if role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role}' is not authorized for this action.",
            )
        return payload

    return _check


# Convenience role dependencies
require_applicant_or_above = require_role("applicant", "officer", "admin")
require_officer_or_above = require_role("officer", "admin")
require_admin = require_role("admin")

# Typed aliases for cleaner route signatures
CurrentUser = Annotated[dict, Depends(get_current_user_payload)]
OfficerUser = Annotated[dict, Depends(require_officer_or_above)]
AdminUser = Annotated[dict, Depends(require_admin)]
DB = Annotated[AsyncSession, Depends(get_db)]
