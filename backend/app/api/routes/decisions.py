import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.models.application import CreditDecision, LoanApplication
from app.schemas.decision import CreditDecisionResponse
from app.services.ai.credit_scorer import score_application

router = APIRouter()


@router.post(
    "/{application_id}/score",
    response_model=CreditDecisionResponse,
    summary="Trigger AI credit scoring for a loan application",
)
async def trigger_ai_scoring(
    application_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> CreditDecisionResponse:
    # Fetch application
    result = await db.execute(
        select(LoanApplication).where(LoanApplication.id == application_id)
    )
    app = result.scalar_one_or_none()

    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")

    role = current_user.get("role", "applicant")
    if role not in ("officer", "admin") and str(app.applicant_id) != current_user["sub"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    # Check if decision already exists
    dec_result = await db.execute(
        select(CreditDecision).where(CreditDecision.application_id == application_id)
    )
    existing = dec_result.scalar_one_or_none()
    if existing:
        return _decision_to_response(existing)

    # Build application data dict for the scorer
    application_data = {
        "loan_type": app.loan_type,
        "requested_amount": app.requested_amount,
        "loan_purpose": app.loan_purpose,
        "term_months": app.term_months,
        "annual_income": app.annual_income,
        "employment_status": app.employment_status,
        "employer_name": app.employer_name or "Not provided",
        "years_employed": app.years_employed or 0,
        "credit_score": app.credit_score or 650,
        "monthly_debt_payments": app.monthly_debt_payments,
        "housing_status": app.housing_status or "unknown",
        "monthly_housing_payment": app.monthly_housing_payment,
    }

    scored = await score_application(application_data)

    decision = CreditDecision(
        application_id=application_id,
        ai_score=scored.score,
        recommendation=scored.recommendation,
        risk_level=scored.risk_level,
        decision_explanation=scored.decision_explanation,
        key_risk_factors=json.dumps(scored.key_risk_factors),
        key_strengths=json.dumps(scored.key_strengths),
        model_used=scored.model_used,
        processing_time_ms=scored.processing_time_ms,
    )
    db.add(decision)
    await db.flush()
    await db.refresh(decision)
    return _decision_to_response(decision)


@router.get(
    "/{application_id}",
    response_model=CreditDecisionResponse,
    summary="Get AI credit decision for a loan application",
)
async def get_decision(
    application_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> CreditDecisionResponse:
    result = await db.execute(
        select(CreditDecision).where(CreditDecision.application_id == application_id)
    )
    decision = result.scalar_one_or_none()

    if not decision:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No credit decision found. Run POST /score first.",
        )

    return _decision_to_response(decision)


def _decision_to_response(decision: CreditDecision) -> CreditDecisionResponse:
    risk_factors = []
    strengths = []
    try:
        if decision.key_risk_factors:
            risk_factors = json.loads(decision.key_risk_factors)
        if decision.key_strengths:
            strengths = json.loads(decision.key_strengths)
    except (json.JSONDecodeError, TypeError):
        pass

    return CreditDecisionResponse(
        application_id=decision.application_id,
        ai_score=decision.ai_score,
        recommendation=decision.recommendation,
        risk_level=decision.risk_level,
        decision_explanation=decision.decision_explanation,
        key_risk_factors=risk_factors,
        key_strengths=strengths,
        model_used=decision.model_used,
        processing_time_ms=decision.processing_time_ms,
        created_at=decision.created_at or datetime.now(timezone.utc),
    )
