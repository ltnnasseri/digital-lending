"""
Integration tests for /api/v1/documents endpoints.
"""
import io
import json
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient

from app.models.application import Document, LoanApplication
from app.services.ai.document_extractor import ExtractionResult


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
        term_months=36,
        status="submitted",
        annual_income=80000,
        employment_status="employed",
        monthly_debt_payments=500,
        monthly_housing_payment=1500,
    )
    app.id = uuid.uuid4()
    app.created_at = datetime.now(timezone.utc)
    app.updated_at = datetime.now(timezone.utc)
    return app


def _make_document(app_id: uuid.UUID, status="processing") -> Document:
    doc = Document(
        application_id=app_id,
        document_type="pay_stub",
        filename="paystub.pdf",
        file_path="uploads/test.pdf",
        status=status,
    )
    doc.id = uuid.uuid4()
    doc.confidence_score = None
    doc.extracted_fields = None
    doc.discrepancies = None
    doc.created_at = datetime.now(timezone.utc)
    return doc


MOCK_EXTRACTION = ExtractionResult(
    document_type="pay_stub",
    extracted_fields={"employer_name": "Acme Corp", "gross_pay_ytd": 42000},
    confidence_score=0.9,
    discrepancies=[],
    model_used="gpt-4o",
    processing_time_ms=1100,
)


@pytest.mark.integration
class TestDocumentUpload:
    async def test_upload_returns_202(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        auth_headers,
        applicant_user,
    ):
        app = _make_application(applicant_user.id)
        doc = _make_document(app.id)

        mock_db.execute.return_value = _make_scalar_result(app)

        async def _refresh(obj):
            obj.id = uuid.uuid4()
            obj.created_at = datetime.now(timezone.utc)
            obj.confidence_score = None
            obj.extracted_fields = None
            obj.discrepancies = None

        mock_db.refresh.side_effect = _refresh

        # Create a minimal valid PDF-like bytes
        fake_pdf = b"%PDF-1.4 fake content"

        async def _noop(*args, **kwargs):
            pass

        with patch("app.api.routes.documents.Path.write_bytes"):
            with patch("app.api.routes.documents._run_extraction", side_effect=_noop):
                resp = await client.post(
                    "/api/v1/documents/upload",
                    headers=auth_headers,
                    files={"file": ("paystub.pdf", fake_pdf, "application/pdf")},
                    data={
                        "application_id": str(app.id),
                        "document_type": "pay_stub",
                    },
                )

        assert resp.status_code == 202
        data = resp.json()
        assert data["document_type"] == "pay_stub"
        assert data["status"] == "processing"

    async def test_upload_unsupported_mime_returns_415(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        auth_headers,
        applicant_user,
    ):
        app = _make_application(applicant_user.id)
        mock_db.execute.return_value = _make_scalar_result(app)

        resp = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files={"file": ("doc.txt", b"text content", "text/plain")},
            data={
                "application_id": str(app.id),
                "document_type": "pay_stub",
            },
        )
        assert resp.status_code == 415

    async def test_upload_invalid_document_type_returns_422(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        auth_headers,
        applicant_user,
    ):
        app = _make_application(applicant_user.id)
        mock_db.execute.return_value = _make_scalar_result(app)

        resp = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files={"file": ("doc.pdf", b"%PDF", "application/pdf")},
            data={
                "application_id": str(app.id),
                "document_type": "invalid_type",
            },
        )
        assert resp.status_code == 422

    async def test_upload_requires_auth(self, client: AsyncClient):
        resp = await client.post(
            "/api/v1/documents/upload",
            files={"file": ("doc.pdf", b"%PDF", "application/pdf")},
            data={"application_id": str(uuid.uuid4()), "document_type": "pay_stub"},
        )
        assert resp.status_code == 401

    async def test_upload_nonexistent_application_returns_404(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        auth_headers,
    ):
        mock_db.execute.return_value = _make_scalar_result(None)

        resp = await client.post(
            "/api/v1/documents/upload",
            headers=auth_headers,
            files={"file": ("doc.pdf", b"%PDF", "application/pdf")},
            data={
                "application_id": str(uuid.uuid4()),
                "document_type": "pay_stub",
            },
        )
        assert resp.status_code == 404


@pytest.mark.integration
class TestGetDocument:
    async def test_get_extracted_document(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        auth_headers,
        applicant_user,
    ):
        app = _make_application(applicant_user.id)
        doc = _make_document(app.id, status="extracted")
        doc.extracted_fields = json.dumps({"employer_name": "Acme Corp"})
        doc.confidence_score = 0.9
        doc.discrepancies = json.dumps([])

        mock_db.execute.side_effect = [
            _make_scalar_result(doc),
            _make_scalar_result(app),
        ]

        resp = await client.get(f"/api/v1/documents/{doc.id}", headers=auth_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "extracted"
        assert data["extracted_fields"]["employer_name"] == "Acme Corp"

    async def test_get_missing_document_returns_404(
        self,
        client: AsyncClient,
        mock_db: AsyncMock,
        auth_headers,
    ):
        mock_db.execute.return_value = _make_scalar_result(None)
        resp = await client.get(f"/api/v1/documents/{uuid.uuid4()}", headers=auth_headers)
        assert resp.status_code == 404
