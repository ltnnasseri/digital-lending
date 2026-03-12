"""
Business logic for loan applications.
Keeps route handlers thin by centralizing DB operations here.
"""
import uuid
from typing import Optional

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.application import LoanApplication
from app.schemas.application import LoanApplicationCreate, OfficerDecisionRequest


class ApplicationService:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def create(
        self,
        payload: LoanApplicationCreate,
        applicant_id: uuid.UUID,
    ) -> LoanApplication:
        app = LoanApplication(
            applicant_id=applicant_id,
            loan_type=payload.loan_type,
            requested_amount=payload.requested_amount,
            loan_purpose=payload.loan_purpose,
            term_months=payload.term_months,
            status="submitted",
            annual_income=payload.applicant.annual_income,
            employment_status=payload.applicant.employment_status,
            employer_name=payload.applicant.employer_name,
            years_employed=payload.applicant.years_employed,
            credit_score=payload.applicant.credit_score,
            monthly_debt_payments=payload.applicant.monthly_debt_payments,
            housing_status=payload.applicant.housing_status,
            monthly_housing_payment=payload.applicant.monthly_housing_payment,
        )
        self._db.add(app)
        await self._db.flush()
        await self._db.refresh(app)
        return app

    async def get_by_id(self, app_id: uuid.UUID) -> Optional[LoanApplication]:
        result = await self._db.execute(
            select(LoanApplication).where(LoanApplication.id == app_id)
        )
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        applicant_id: uuid.UUID,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[LoanApplication], int]:
        query = select(LoanApplication).where(LoanApplication.applicant_id == applicant_id)
        if status:
            query = query.where(LoanApplication.status == status)

        count_result = await self._db.execute(
            select(func.count()).select_from(query.subquery())
        )
        total = count_result.scalar_one()

        offset = (page - 1) * page_size
        result = await self._db.execute(
            query.order_by(LoanApplication.created_at.desc()).offset(offset).limit(page_size)
        )
        return list(result.scalars().all()), total

    async def list_all(
        self,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[LoanApplication], int]:
        """Officer view — all applications."""
        query = select(LoanApplication)
        if status:
            query = query.where(LoanApplication.status == status)

        count_result = await self._db.execute(
            select(func.count()).select_from(query.subquery())
        )
        total = count_result.scalar_one()

        offset = (page - 1) * page_size
        result = await self._db.execute(
            query.order_by(LoanApplication.created_at.desc()).offset(offset).limit(page_size)
        )
        return list(result.scalars().all()), total

    async def apply_officer_decision(
        self,
        app: LoanApplication,
        decision: OfficerDecisionRequest,
        officer_id: uuid.UUID,
    ) -> LoanApplication:
        app.status = decision.decision
        app.reviewed_by = officer_id
        app.officer_notes = decision.officer_notes
        await self._db.flush()
        await self._db.refresh(app)
        return app
