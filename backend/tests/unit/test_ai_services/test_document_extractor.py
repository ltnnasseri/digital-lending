"""
Unit tests for app.services.ai.document_extractor.
All OpenAI API calls are mocked.
"""
import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.services.ai.document_extractor import (
    ExtractionResult,
    _build_confidence,
    _check_discrepancies,
    extract_document,
    EXTRACTION_PROMPTS,
)


@pytest.mark.unit
class TestBuildConfidence:
    def test_all_fields_filled_returns_1(self):
        fields = {"employer_name": "Acme", "gross_pay": 5000}
        assert _build_confidence(fields) == 1.0

    def test_half_fields_filled_returns_half(self):
        fields = {"employer_name": "Acme", "gross_pay": None}
        assert _build_confidence(fields) == 0.5

    def test_all_null_returns_zero(self):
        fields = {"a": None, "b": None}
        assert _build_confidence(fields) == 0.0

    def test_empty_dict_does_not_crash(self):
        assert _build_confidence({}) == 0.0


@pytest.mark.unit
class TestCheckDiscrepancies:
    def test_no_discrepancy_when_employer_matches(self):
        extracted = {"employer_name": "Acme Corp"}
        app_data = {"employer_name": "Acme Corp"}
        result = _check_discrepancies(extracted, app_data)
        assert result == []

    def test_employer_discrepancy_detected(self):
        extracted = {"employer_name": "Different Company"}
        app_data = {"employer_name": "Acme Corp", "annual_income": 80000}
        result = _check_discrepancies(extracted, app_data)
        assert any(d["field"] == "employer_name" for d in result)

    def test_income_within_tolerance_no_discrepancy(self):
        extracted = {"gross_pay_ytd": 82000}  # within 15% of 80000
        app_data = {"annual_income": 80000}
        result = _check_discrepancies(extracted, app_data)
        income_discrepancies = [d for d in result if d["field"] == "annual_income"]
        assert income_discrepancies == []

    def test_income_outside_tolerance_detected(self):
        extracted = {"gross_pay_ytd": 55000}  # ~31% below 80000
        app_data = {"annual_income": 80000}
        result = _check_discrepancies(extracted, app_data)
        assert any(d["field"] == "annual_income" for d in result)

    def test_no_application_data_returns_empty(self):
        extracted = {"employer_name": "Acme"}
        result = _check_discrepancies(extracted, None)
        assert result == []


@pytest.mark.unit
class TestExtractionPrompts:
    def test_all_document_types_have_prompts(self):
        for doc_type in ["pay_stub", "tax_return", "bank_statement", "id_document", "other"]:
            assert doc_type in EXTRACTION_PROMPTS
            assert len(EXTRACTION_PROMPTS[doc_type]) > 20

    def test_pay_stub_prompt_mentions_employer(self):
        assert "employer" in EXTRACTION_PROMPTS["pay_stub"].lower()

    def test_bank_statement_prompt_mentions_balance(self):
        assert "balance" in EXTRACTION_PROMPTS["bank_statement"].lower()


@pytest.mark.unit
@pytest.mark.ai
class TestExtractDocument:
    async def test_returns_empty_when_no_api_key(self):
        with patch("app.services.ai.document_extractor.settings") as mock_settings:
            mock_settings.OPENAI_API_KEY = ""
            result = await extract_document(
                file_bytes=b"fake",
                document_type="pay_stub",
            )
        assert result.error is not None
        assert result.confidence_score == 0.0
        assert result.model_used == "none"

    async def test_successful_extraction_returns_fields(self):
        mock_response_json = json.dumps({
            "employer_name": "Acme Corp",
            "gross_pay_this_period": 3500,
            "gross_pay_ytd": 42000,
            "net_pay": 2800,
            "pay_frequency": "semimonthly",
            "pay_period_start": "2024-01-01",
            "pay_period_end": "2024-01-15",
            "federal_tax_withheld": 420,
            "state_tax_withheld": 175,
            "employee_name": "John Doe",
        })

        with patch("app.services.ai.document_extractor.settings") as mock_settings:
            mock_settings.OPENAI_API_KEY = "sk-test"

            with patch(
                "app.services.ai.document_extractor._extract_with_openai_vision",
                new_callable=AsyncMock,
                return_value=mock_response_json,
            ):
                result = await extract_document(
                    file_bytes=b"fake-image-bytes",
                    document_type="pay_stub",
                    mime_type="image/jpeg",
                )

        assert result.extracted_fields["employer_name"] == "Acme Corp"
        assert result.confidence_score > 0
        assert result.model_used == "gpt-4o"
        assert result.error is None

    async def test_extraction_with_discrepancy_detection(self):
        mock_response_json = json.dumps({
            "employer_name": "Different Company",
            "gross_pay_ytd": 30000,
        })

        application_data = {
            "employer_name": "Acme Corp",
            "annual_income": 85000,
        }

        with patch("app.services.ai.document_extractor.settings") as mock_settings:
            mock_settings.OPENAI_API_KEY = "sk-test"

            with patch(
                "app.services.ai.document_extractor._extract_with_openai_vision",
                new_callable=AsyncMock,
                return_value=mock_response_json,
            ):
                result = await extract_document(
                    file_bytes=b"fake",
                    document_type="pay_stub",
                    mime_type="image/jpeg",
                    application_data=application_data,
                )

        assert len(result.discrepancies) > 0

    async def test_api_error_returns_error_result(self):
        with patch("app.services.ai.document_extractor.settings") as mock_settings:
            mock_settings.OPENAI_API_KEY = "sk-test"

            with patch(
                "app.services.ai.document_extractor._extract_with_openai_vision",
                new_callable=AsyncMock,
                side_effect=Exception("API timeout"),
            ):
                result = await extract_document(
                    file_bytes=b"fake",
                    document_type="pay_stub",
                )

        assert result.error == "API timeout"
        assert result.confidence_score == 0.0
