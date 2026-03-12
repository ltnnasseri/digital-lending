"""
Integration tests for /api/v1/decisions endpoints.
LLM calls are fully mocked.
"""
import json
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient

from app.models.application import CreditDecision, LoanApplication
from app.services.ai.credit_scorer import CreditDecisionResult


def _make_scalar_result(value):
    r = MagicMock()
    r.scalar_one_or_none = MagicMock(return_value=value)
    return r


def _make_application(applicant_id: uuid.UUID) -> LoanApplication:
    app = LoanApplication(
        applicant_id=applicant_id,
        loan_type="personal",
        requested_amount=20000,
        loan_purpose="home_improvement",
        term_months=48,
        status="submitted",
        annual_income=90000,
        employment_status="employed",
        employer_name="Tech Co",
        years_employed=5.0,
        credit_score=740,
        monthly_debt_payments=600,
        housing_status="renting",
        monthly_housing_payment=1800,
    )
    app.id = uuid.uuid4()
    app.reviewed_by = None
    app.officer_notes = None
    app.created_at = datetime.now(timezone.utc)
    app.updated_at = datetime.now(timezone.utc)
    return app


def _make_decision(app_id: uuid.UUID) -> CreditDecision:
    d = CreditDecision(
        application_id=app_id,
        ai_score=74,
        recommendation="approve",
        risk_level="medium",
        decision_explanation="Solid profile.",
        key_risk_factors=json.dumps(["Moderate housing costs"]),
        key_strengths=json.dumps(["Good credit score", "Stable employment"]),
        model_used="gpt-4o",
        processing_time_ms=900,
    )
    d.id = uuid.uuid4()
    d.created_at = datetime.now(timezone.utc)
    return d


MOCK_SCORE_RESULT = CreditDecisionResult(
    score=74,
    recommendation="approve",
    risk_level="medium",
    decision_explanation="Solid financial profile with good credit.",
    key_risk_factors=["Moderate housing costs"],
    key_strengths=["Good credit score", "Stable employment"],
    model_used="rules_engine",
    processing_time_ms=5,
)


@pytest.mark.integration
class TestTriggerScoring:
    async def test_score_returns_200_with_decision(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        auth_headers,
        applicant_user,
    ):
        app = _make_application(applicant_user.id)
        # First execute call: get the application
        # Second execute call: check for existing decision (None)
        mock_db.execute.side_effect = [
            _make_scalar_result(app),
            _make_scalar_result(None),  # no existing decision
        ]

        async def _refresh(obj):
            obj.id = uuid.uuid4()
            obj.created_at = datetime.now(timezone.utc)

        mock_db.refresh.side_effect = _refresh

        with patch(
            "app.api.routes.decisions.score_application",
            new_callable=AsyncMock,
            return_value=MOCK_SCORE_RESULT,
        ):
            resp = await client.post(
                f"/api/v1/decisions/{app.id}/score",
                headers=auth_headers,
            )

        assert resp.status_code == 200
        data = resp.json()
        assert data["ai_score"] == 74
        assert data["recommendation"] == "approve"
        assert "decision_explanation" in data
        assert isinstance(data["key_risk_factors"], list)
        assert isinstance(data["key_strengths"], list)

    async def test_score_returns_existing_decision(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        auth_headers,
        applicant_user,
    ):
        app = _make_application(applicant_user.id)
        existing_decision = _make_decision(app.id)

        mock_db.execute.side_effect = [
            _make_scalar_result(app),
            _make_scalar_result(existing_decision),  # decision already exists
        ]

        resp = await client.post(
            f"/api/v1/decisions/{app.id}/score",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["model_used"] == "gpt-4o"

    async def test_score_nonexistent_application_returns_404(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        auth_headers,
    ):
        mock_db.execute.return_value = _make_scalar_result(None)
        resp = await client.post(
            f"/api/v1/decisions/{uuid.uuid4()}/score",
            headers=auth_headers,
        )
        assert resp.status_code == 404

    async def test_score_other_users_application_returns_403(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        auth_headers,
    ):
        app = _make_application(uuid.uuid4())  # different applicant
        mock_db.execute.return_value = _make_scalar_result(app)

        resp = await client.post(
            f"/api/v1/decisions/{app.id}/score",
            headers=auth_headers,
        )
        assert resp.status_code == 403

    async def test_score_requires_auth(self, client: AsyncClient):
        resp = await client.post(f"/api/v1/decisions/{uuid.uuid4()}/score")
        assert resp.status_code == 401


@pytest.mark.integration
class TestGetDecision:
    async def test_get_existing_decision(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        auth_headers,
        applicant_user,
    ):
        decision = _make_decision(uuid.uuid4())
        mock_db.execute.return_value = _make_scalar_result(decision)

        resp = await client.get(
            f"/api/v1/decisions/{decision.application_id}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["ai_score"] == 74

    async def test_get_missing_decision_returns_404(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        auth_headers,
    ):
        mock_db.execute.return_value = _make_scalar_result(None)
        resp = await client.get(
            f"/api/v1/decisions/{uuid.uuid4()}",
            headers=auth_headers,
        )
        assert resp.status_code == 404
