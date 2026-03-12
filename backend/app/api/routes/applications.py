import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentUser, OfficerUser
from app.schemas.application import (
    LoanApplicationCreate,
    LoanApplicationListResponse,
    LoanApplicationResponse,
    OfficerDecisionRequest,
)
from app.services.lending.application_service import ApplicationService

router = APIRouter()


@router.post(
    "",
    response_model=LoanApplicationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a new loan application",
)
async def create_application(
    payload: LoanApplicationCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> LoanApplicationResponse:
    service = ApplicationService(db)
    app = await service.create(payload, applicant_id=uuid.UUID(current_user["sub"]))
    return LoanApplicationResponse.model_validate(app)


@router.get(
    "",
    response_model=LoanApplicationListResponse,
    summary="List loan applications",
)
async def list_applications(
    current_user: CurrentUser,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> LoanApplicationListResponse:
    service = ApplicationService(db)
    role = current_user.get("role", "applicant")

    if role in ("officer", "admin"):
        items, total = await service.list_all(status=status_filter, page=page, page_size=page_size)
    else:
        items, total = await service.list_for_user(
            applicant_id=uuid.UUID(current_user["sub"]),
            status=status_filter,
            page=page,
            page_size=page_size,
        )

    return LoanApplicationListResponse(
        items=[LoanApplicationResponse.model_validate(a) for a in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{application_id}",
    response_model=LoanApplicationResponse,
    summary="Get a single loan application by ID",
)
async def get_application(
    application_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> LoanApplicationResponse:
    service = ApplicationService(db)
    app = await service.get_by_id(application_id)

    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")

    role = current_user.get("role", "applicant")
    if role not in ("officer", "admin") and str(app.applicant_id) != current_user["sub"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this application.",
        )

    return LoanApplicationResponse.model_validate(app)


@router.patch(
    "/{application_id}/decision",
    response_model=LoanApplicationResponse,
    summary="Officer: approve or decline a loan application",
)
async def officer_decision(
    application_id: uuid.UUID,
    payload: OfficerDecisionRequest,
    officer: OfficerUser,
    db: AsyncSession = Depends(get_db),
) -> LoanApplicationResponse:
    service = ApplicationService(db)
    app = await service.get_by_id(application_id)

    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")

    if app.status not in ("submitted", "under_review"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Cannot apply a decision to an application with status '{app.status}'.",
        )

    app = await service.apply_officer_decision(
        app, payload, officer_id=uuid.UUID(officer["sub"])
    )
    return LoanApplicationResponse.model_validate(app)
