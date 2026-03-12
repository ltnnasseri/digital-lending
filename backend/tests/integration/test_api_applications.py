"""
Integration tests for /api/v1/applications endpoints.
"""
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import AsyncClient

from app.models.application import LoanApplication


def _make_scalar_result(value):
    result = MagicMock()
    result.scalar_one_or_none = MagicMock(return_value=value)
    return result


def _make_scalars_result(values: list):
    scalars = MagicMock()
    scalars.all = MagicMock(return_value=values)
    result = MagicMock()
    result.scalars = MagicMock(return_value=scalars)
    result.scalar_one = MagicMock(return_value=len(values))
    return result


def _make_application(applicant_id: uuid.UUID, status="submitted") -> LoanApplication:
    app = LoanApplication(
        applicant_id=applicant_id,
        loan_type="personal",
        requested_amount=15000.0,
        loan_purpose="debt_consolidation",
        term_months=36,
        status=status,
        annual_income=75000.0,
        employment_status="employed",
        employer_name="Acme Corp",
        years_employed=3.0,
        credit_score=710,
        monthly_debt_payments=500.0,
        housing_status="renting",
        monthly_housing_payment=1200.0,
    )
    app.id = uuid.uuid4()
    app.reviewed_by = None
    app.officer_notes = None
    app.created_at = datetime.now(timezone.utc)
    app.updated_at = datetime.now(timezone.utc)
    return app


VALID_PAYLOAD = {
    "loan_type": "personal",
    "requested_amount": 15000,
    "loan_purpose": "debt_consolidation",
    "term_months": 36,
    "applicant": {
        "annual_income": 75000,
        "employment_status": "employed",
        "employer_name": "Acme Corp",
        "years_employed": 3,
        "credit_score": 710,
        "monthly_debt_payments": 500,
        "housing_status": "renting",
        "monthly_housing_payment": 1200,
    },
}


@pytest.mark.integration
class TestCreateApplication:
    async def test_create_application_returns_201(
        self, client: AsyncClient, mock_db: AsyncMock, auth_headers, applicant_user
    ):
        app = _make_application(applicant_user.id)
        mock_db.execute.return_value = _make_scalar_result(None)

        async def _refresh(obj):
            obj.id = uuid.uuid4()
            obj.created_at = datetime.now(timezone.utc)
            obj.updated_at = datetime.now(timezone.utc)
            obj.reviewed_by = None
            obj.officer_notes = None

        mock_db.refresh.side_effect = _refresh

        resp = await client.post(
            "/api/v1/applications", json=VALID_PAYLOAD, headers=auth_headers
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["loan_type"] == "personal"
        assert data["requested_amount"] == 15000
        assert data["status"] == "submitted"

    async def test_create_application_requires_auth(self, client: AsyncClient):
        resp = await client.post("/api/v1/applications", json=VALID_PAYLOAD)
        assert resp.status_code == 401

    async def test_create_application_invalid_loan_type_returns_422(
        self, client: AsyncClient, auth_headers
    ):
        bad = {**VALID_PAYLOAD, "loan_type": "invalid_type"}
        resp = await client.post("/api/v1/applications", json=bad, headers=auth_headers)
        assert resp.status_code == 422

    async def test_create_application_negative_amount_returns_422(
        self, client: AsyncClient, auth_headers
    ):
        bad = {**VALID_PAYLOAD, "requested_amount": -5000}
        resp = await client.post("/api/v1/applications", json=bad, headers=auth_headers)
        assert resp.status_code == 422

    async def test_create_application_invalid_credit_score_returns_422(
        self, client: AsyncClient, auth_headers
    ):
        bad_applicant = {**VALID_PAYLOAD["applicant"], "credit_score": 250}
        bad = {**VALID_PAYLOAD, "applicant": bad_applicant}
        resp = await client.post("/api/v1/applications", json=bad, headers=auth_headers)
        assert resp.status_code == 422


@pytest.mark.integration
class TestGetApplication:
    async def test_get_own_application(
        self, client: AsyncClient, mock_db: AsyncMock, auth_headers, applicant_user
    ):
        app = _make_application(applicant_user.id)
        mock_db.execute.return_value = _make_scalar_result(app)

        resp = await client.get(f"/api/v1/applications/{app.id}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["loan_type"] == "personal"

    async def test_get_nonexistent_application_returns_404(
        self, client: AsyncClient, mock_db: AsyncMock, auth_headers
    ):
        mock_db.execute.return_value = _make_scalar_result(None)
        resp = await client.get(
            f"/api/v1/applications/{uuid.uuid4()}", headers=auth_headers
        )
        assert resp.status_code == 404

    async def test_get_other_users_application_returns_403(
        self, client: AsyncClient, mock_db: AsyncMock, auth_headers
    ):
        other_user_id = uuid.uuid4()
        app = _make_application(other_user_id)
        mock_db.execute.return_value = _make_scalar_result(app)

        resp = await client.get(f"/api/v1/applications/{app.id}", headers=auth_headers)
        assert resp.status_code == 403

    async def test_get_application_requires_auth(self, client: AsyncClient):
        resp = await client.get(f"/api/v1/applications/{uuid.uuid4()}")
        assert resp.status_code == 401


@pytest.mark.integration
class TestOfficerDecision:
    async def test_officer_can_approve_application(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        officer_headers,
        officer_user,
        applicant_user,
    ):
        app = _make_application(applicant_user.id, status="submitted")

        async def _refresh(obj):
            obj.updated_at = datetime.now(timezone.utc)

        mock_db.execute.return_value = _make_scalar_result(app)
        mock_db.refresh.side_effect = _refresh

        resp = await client.patch(
            f"/api/v1/applications/{app.id}/decision",
            json={"decision": "approved", "officer_notes": "Strong profile"},
            headers=officer_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "approved"

    async def test_applicant_cannot_approve_application(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        auth_headers,
        applicant_user,
    ):
        app = _make_application(applicant_user.id)
        mock_db.execute.return_value = _make_scalar_result(app)

        resp = await client.patch(
            f"/api/v1/applications/{app.id}/decision",
            json={"decision": "approved"},
            headers=auth_headers,
        )
        assert resp.status_code == 403

    async def test_cannot_decide_already_approved_application(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        officer_headers,
        applicant_user,
    ):
        app = _make_application(applicant_user.id, status="approved")
        mock_db.execute.return_value = _make_scalar_result(app)

        resp = await client.patch(
            f"/api/v1/applications/{app.id}/decision",
            json={"decision": "declined"},
            headers=officer_headers,
        )
        assert resp.status_code == 422

    async def test_invalid_decision_value_returns_422(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        officer_headers,
        applicant_user,
    ):
        app = _make_application(applicant_user.id)
        mock_db.execute.return_value = _make_scalar_result(app)

        resp = await client.patch(
            f"/api/v1/applications/{app.id}/decision",
            json={"decision": "maybe"},
            headers=officer_headers,
        )
        assert resp.status_code == 422
