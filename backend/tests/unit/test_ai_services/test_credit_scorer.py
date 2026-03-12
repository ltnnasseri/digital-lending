"""
Unit tests for app.services.ai.credit_scorer.

All LLM calls are mocked — these tests run with no API keys and no network.
"""
import json
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.services.ai.credit_scorer import (
    CreditDecisionResult,
    _calculate_ratios,
    _rules_based_score,
    _parse_llm_response,
    score_application,
)

SAMPLE_APP_DATA = {
    "loan_type": "personal",
    "requested_amount": 25000,
    "loan_purpose": "debt_consolidation",
    "term_months": 36,
    "annual_income": 85000,
    "employment_status": "employed",
    "employer_name": "Acme Corp",
    "years_employed": 4,
    "credit_score": 720,
    "monthly_debt_payments": 800,
    "housing_status": "renting",
    "monthly_housing_payment": 1500,
}


@pytest.mark.unit
class TestCalculateRatios:
    def test_dti_calculated_correctly(self):
        ratios = _calculate_ratios(SAMPLE_APP_DATA)
        assert "dti" in ratios
        assert 0 < ratios["dti"] < 1

    def test_estimated_payment_is_positive(self):
        ratios = _calculate_ratios(SAMPLE_APP_DATA)
        assert ratios["estimated_payment"] > 0

    def test_zero_income_does_not_crash(self):
        data = {**SAMPLE_APP_DATA, "annual_income": 0}
        ratios = _calculate_ratios(data)
        assert ratios["dti"] == 1.0

    def test_zero_term_does_not_crash(self):
        data = {**SAMPLE_APP_DATA, "term_months": 0}
        ratios = _calculate_ratios(data)
        assert ratios["estimated_payment"] >= 0


@pytest.mark.unit
class TestRulesBasedScore:
    def test_high_credit_score_increases_score(self):
        high = {**SAMPLE_APP_DATA, "credit_score": 780}
        low = {**SAMPLE_APP_DATA, "credit_score": 580}
        assert _rules_based_score(high).score > _rules_based_score(low).score

    def test_unemployed_reduces_score(self):
        emp = {**SAMPLE_APP_DATA, "employment_status": "employed"}
        unemp = {**SAMPLE_APP_DATA, "employment_status": "unemployed"}
        assert _rules_based_score(emp).score > _rules_based_score(unemp).score

    def test_score_capped_between_0_and_100(self):
        result = _rules_based_score(SAMPLE_APP_DATA)
        assert 0 <= result.score <= 100

    def test_model_used_is_rules_engine(self):
        result = _rules_based_score(SAMPLE_APP_DATA)
        assert result.model_used == "rules_engine"

    def test_high_score_gives_approve_recommendation(self):
        data = {
            **SAMPLE_APP_DATA,
            "credit_score": 800,
            "employment_status": "employed",
            "years_employed": 10,
            "monthly_debt_payments": 0,
        }
        result = _rules_based_score(data)
        assert result.recommendation in ("approve", "review")

    def test_very_low_score_gives_decline_recommendation(self):
        data = {
            **SAMPLE_APP_DATA,
            "credit_score": 550,
            "employment_status": "unemployed",
            "years_employed": 0,
            "monthly_debt_payments": 5000,
            "annual_income": 20000,
        }
        result = _rules_based_score(data)
        assert result.recommendation in ("decline", "review")

    def test_returns_risk_factors_list(self):
        result = _rules_based_score(SAMPLE_APP_DATA)
        assert isinstance(result.key_risk_factors, list)

    def test_returns_strengths_list(self):
        result = _rules_based_score(SAMPLE_APP_DATA)
        assert isinstance(result.key_strengths, list)

    def test_processing_time_is_non_negative(self):
        result = _rules_based_score(SAMPLE_APP_DATA)
        assert result.processing_time_ms >= 0


@pytest.mark.unit
class TestParseLLMResponse:
    def _make_raw(self, **overrides) -> str:
        data = {
            "score": 72,
            "recommendation": "approve",
            "risk_level": "medium",
            "decision_explanation": "Solid financial profile.",
            "key_risk_factors": ["High DTI"],
            "key_strengths": ["Good credit score"],
        }
        data.update(overrides)
        return json.dumps(data)

    def test_parses_score(self):
        result = _parse_llm_response(self._make_raw(score=85), "gpt-4o", 500)
        assert result.score == 85

    def test_parses_recommendation(self):
        result = _parse_llm_response(self._make_raw(recommendation="decline"), "gpt-4o", 500)
        assert result.recommendation == "decline"

    def test_parses_model_used(self):
        result = _parse_llm_response(self._make_raw(), "claude-3-5-sonnet-20241022", 800)
        assert result.model_used == "claude-3-5-sonnet-20241022"

    def test_parses_elapsed(self):
        result = _parse_llm_response(self._make_raw(), "gpt-4o", 1234)
        assert result.processing_time_ms == 1234

    def test_invalid_json_raises(self):
        with pytest.raises(Exception):
            _parse_llm_response("not json", "gpt-4o", 100)


@pytest.mark.unit
@pytest.mark.ai
class TestScoreApplication:
    async def test_falls_back_to_rules_when_no_api_keys(self):
        """When no API keys are configured, rules engine is used."""
        with patch("app.services.ai.credit_scorer.settings") as mock_settings:
            mock_settings.OPENAI_API_KEY = ""
            mock_settings.ANTHROPIC_API_KEY = ""
            result = await score_application(SAMPLE_APP_DATA)
        assert result.model_used == "rules_engine"
        assert isinstance(result, CreditDecisionResult)

    async def test_uses_openai_when_key_configured(self):
        """When OpenAI key is set, the OpenAI path is attempted."""
        mock_llm_json = json.dumps({
            "score": 75,
            "recommendation": "approve",
            "risk_level": "medium",
            "decision_explanation": "Strong applicant.",
            "key_risk_factors": ["Moderate DTI"],
            "key_strengths": ["Good credit", "Stable employment"],
        })

        with patch("app.services.ai.credit_scorer.settings") as mock_settings:
            mock_settings.OPENAI_API_KEY = "sk-test"
            mock_settings.ANTHROPIC_API_KEY = ""
            mock_settings.PRIMARY_LLM_MODEL = "gpt-4o"
            mock_settings.FALLBACK_LLM_MODEL = "claude-3-5-sonnet-20241022"

            with patch(
                "app.services.ai.credit_scorer._score_with_langchain_openai",
                new_callable=AsyncMock,
                return_value=CreditDecisionResult(
                    score=75,
                    recommendation="approve",
                    risk_level="medium",
                    decision_explanation="Strong applicant.",
                    key_risk_factors=["Moderate DTI"],
                    key_strengths=["Good credit"],
                    model_used="gpt-4o",
                    processing_time_ms=800,
                ),
            ) as mock_openai:
                result = await score_application(SAMPLE_APP_DATA)

        assert result.model_used == "gpt-4o"
        assert result.score == 75
        mock_openai.assert_awaited_once()

    async def test_falls_back_to_anthropic_when_openai_fails(self):
        """If OpenAI raises, Anthropic is tried next."""
        anthropic_result = CreditDecisionResult(
            score=68,
            recommendation="review",
            risk_level="medium",
            decision_explanation="Acceptable profile.",
            key_risk_factors=["Moderate DTI"],
            key_strengths=["Stable employment"],
            model_used="claude-3-5-sonnet-20241022",
            processing_time_ms=1200,
        )

        with patch("app.services.ai.credit_scorer.settings") as mock_settings:
            mock_settings.OPENAI_API_KEY = "sk-test"
            mock_settings.ANTHROPIC_API_KEY = "sk-ant-test"
            mock_settings.PRIMARY_LLM_MODEL = "gpt-4o"
            mock_settings.FALLBACK_LLM_MODEL = "claude-3-5-sonnet-20241022"

            with patch(
                "app.services.ai.credit_scorer._score_with_langchain_openai",
                new_callable=AsyncMock,
                side_effect=Exception("OpenAI unavailable"),
            ):
                with patch(
                    "app.services.ai.credit_scorer._score_with_anthropic",
                    new_callable=AsyncMock,
                    return_value=anthropic_result,
                ):
                    result = await score_application(SAMPLE_APP_DATA)

        assert result.model_used == "claude-3-5-sonnet-20241022"

    async def test_falls_back_to_rules_when_all_llms_fail(self):
        """If both LLM providers fail, rules engine is the last resort."""
        with patch("app.services.ai.credit_scorer.settings") as mock_settings:
            mock_settings.OPENAI_API_KEY = "sk-test"
            mock_settings.ANTHROPIC_API_KEY = "sk-ant-test"
            mock_settings.PRIMARY_LLM_MODEL = "gpt-4o"
            mock_settings.FALLBACK_LLM_MODEL = "claude-3-5-sonnet-20241022"

            with patch(
                "app.services.ai.credit_scorer._score_with_langchain_openai",
                new_callable=AsyncMock,
                side_effect=Exception("OpenAI down"),
            ):
                with patch(
                    "app.services.ai.credit_scorer._score_with_anthropic",
                    new_callable=AsyncMock,
                    side_effect=Exception("Anthropic down"),
                ):
                    result = await score_application(SAMPLE_APP_DATA)

        assert result.model_used == "rules_engine"
