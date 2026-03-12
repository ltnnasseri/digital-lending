"""
AI-powered credit risk scoring service.

Architecture:
  1. Build a structured prompt from applicant data (LangChain PromptTemplate)
  2. Call primary LLM (OpenAI GPT-4o) via LangChain LLMChain
  3. Parse structured JSON output with LangChain OutputParser
  4. Fallback to Anthropic Claude if OpenAI fails
  5. Fallback to rules-based engine if all LLMs fail

LangChain imports are lazy (inside function bodies) so the service
degrades gracefully when LangChain is not installed.
"""
import json
import logging
import time
from dataclasses import dataclass
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)

CREDIT_SCORE_SYSTEM_PROMPT = """\
You are an expert credit risk analyst at a digital lending company.
You evaluate loan applications and provide structured risk assessments.

RULES:
- Base your assessment ONLY on the financial data provided.
- Never fabricate information not present in the data.
- Return ONLY a valid JSON object — no markdown, no prose.
- Score range: 0 (highest risk) to 100 (lowest risk).
- risk_level: "low" (score >= 70), "medium" (50–69), "high" (< 50).
- recommendation: "approve" if score >= 65, "review" if 50–64, "decline" if < 50.
"""

CREDIT_SCORE_HUMAN_PROMPT = """\
Evaluate this loan application and return a JSON object with:
{{
  "score": <integer 0-100>,
  "recommendation": "approve" | "review" | "decline",
  "risk_level": "low" | "medium" | "high",
  "decision_explanation": "<2-3 sentence plain-English explanation>",
  "key_risk_factors": ["<factor1>", "<factor2>", "<factor3>"],
  "key_strengths": ["<strength1>", "<strength2>"]
}}

APPLICATION DATA:
- Loan type: {loan_type}
- Requested amount: ${requested_amount:,.0f}
- Loan purpose: {loan_purpose}
- Term: {term_months} months

APPLICANT FINANCIALS:
- Annual income: ${annual_income:,.0f}
- Employment status: {employment_status}
- Employer: {employer_name}
- Years employed: {years_employed}
- Credit score: {credit_score}
- Monthly debt payments: ${monthly_debt_payments:,.0f}
- Housing status: {housing_status}
- Monthly housing payment: ${monthly_housing_payment:,.0f}

CALCULATED RATIOS:
- Debt-to-income ratio (DTI): {dti:.1%}
- Monthly loan payment (est.): ${estimated_payment:,.0f}
- Payment-to-income ratio: {pti:.1%}
"""


@dataclass
class CreditDecisionResult:
    score: int
    recommendation: str
    risk_level: str
    decision_explanation: str
    key_risk_factors: list[str]
    key_strengths: list[str]
    model_used: str
    processing_time_ms: int


def _calculate_ratios(data: dict) -> dict:
    monthly_income = data["annual_income"] / 12
    estimated_monthly_rate = 0.08 / 12  # assume 8% APR
    n = data["term_months"]
    if n > 0 and estimated_monthly_rate > 0:
        estimated_payment = (
            data["requested_amount"]
            * (estimated_monthly_rate * (1 + estimated_monthly_rate) ** n)
            / ((1 + estimated_monthly_rate) ** n - 1)
        )
    else:
        estimated_payment = data["requested_amount"] / max(n, 1)

    total_monthly_debt = data["monthly_debt_payments"] + estimated_payment
    dti = total_monthly_debt / monthly_income if monthly_income > 0 else 1.0
    pti = estimated_payment / monthly_income if monthly_income > 0 else 1.0
    return {
        "dti": dti,
        "estimated_payment": estimated_payment,
        "pti": pti,
    }


def _rules_based_score(data: dict) -> CreditDecisionResult:
    """
    Deterministic fallback when LLM providers are unavailable.
    Uses industry-standard credit heuristics.
    """
    start = time.monotonic()
    score = 50  # base
    risk_factors = []
    strengths = []

    credit_score = data.get("credit_score") or 650
    if credit_score >= 750:
        score += 20
        strengths.append(f"Excellent credit score ({credit_score})")
    elif credit_score >= 700:
        score += 10
        strengths.append(f"Good credit score ({credit_score})")
    elif credit_score < 620:
        score -= 15
        risk_factors.append(f"Low credit score ({credit_score})")

    ratios = _calculate_ratios(data)
    dti = ratios["dti"]
    if dti < 0.36:
        score += 10
        strengths.append(f"Low DTI ratio ({dti:.0%})")
    elif dti > 0.50:
        score -= 15
        risk_factors.append(f"High DTI ratio ({dti:.0%})")
    elif dti > 0.43:
        score -= 8
        risk_factors.append(f"Elevated DTI ratio ({dti:.0%})")

    years_employed = data.get("years_employed") or 0
    if years_employed >= 3:
        score += 10
        strengths.append(f"Stable employment ({years_employed:.0f} years)")
    elif years_employed < 1:
        score -= 10
        risk_factors.append("Less than 1 year at current employer")

    emp_status = data.get("employment_status", "")
    if emp_status == "employed":
        score += 5
    elif emp_status == "unemployed":
        score -= 20
        risk_factors.append("Currently unemployed")

    score = max(0, min(100, score))

    if score >= 65:
        recommendation = "approve"
    elif score >= 50:
        recommendation = "review"
    else:
        recommendation = "decline"

    risk_level = "low" if score >= 70 else ("medium" if score >= 50 else "high")
    explanation = (
        f"Rules-based assessment: score {score}/100. "
        f"Credit score {credit_score}, DTI {dti:.0%}. "
        f"Recommendation: {recommendation}."
    )

    elapsed = int((time.monotonic() - start) * 1000)
    return CreditDecisionResult(
        score=score,
        recommendation=recommendation,
        risk_level=risk_level,
        decision_explanation=explanation,
        key_risk_factors=risk_factors[:3],
        key_strengths=strengths[:3],
        model_used="rules_engine",
        processing_time_ms=elapsed,
    )


def _parse_llm_response(raw: str, model_name: str, elapsed_ms: int) -> CreditDecisionResult:
    data = json.loads(raw)
    return CreditDecisionResult(
        score=int(data["score"]),
        recommendation=data["recommendation"],
        risk_level=data["risk_level"],
        decision_explanation=data["decision_explanation"],
        key_risk_factors=data.get("key_risk_factors", []),
        key_strengths=data.get("key_strengths", []),
        model_used=model_name,
        processing_time_ms=elapsed_ms,
    )


async def score_application(application_data: dict) -> CreditDecisionResult:
    """
    Main entry point. Tries LangChain → OpenAI, then Anthropic, then rules.

    application_data keys:
        loan_type, requested_amount, loan_purpose, term_months,
        annual_income, employment_status, employer_name, years_employed,
        credit_score, monthly_debt_payments, housing_status,
        monthly_housing_payment
    """
    start = time.monotonic()
    ratios = _calculate_ratios(application_data)
    prompt_data = {**application_data, **ratios}

    # ── Try LangChain with OpenAI ──────────────────────────────────────────
    if settings.OPENAI_API_KEY:
        try:
            result = await _score_with_langchain_openai(prompt_data, start)
            if result:
                return result
        except Exception as exc:
            logger.warning("credit_scorer.openai_failed error=%s", exc)

    # ── Try LangChain with Anthropic ──────────────────────────────────────
    if settings.ANTHROPIC_API_KEY:
        try:
            result = await _score_with_anthropic(prompt_data, start)
            if result:
                return result
        except Exception as exc:
            logger.warning("credit_scorer.anthropic_failed error=%s", exc)

    # ── Rules-based fallback ──────────────────────────────────────────────
    logger.info("credit_scorer.using_rules_fallback")
    return _rules_based_score(application_data)


async def _score_with_langchain_openai(
    prompt_data: dict, start: float
) -> Optional[CreditDecisionResult]:
    """
    Uses LangChain LCEL pipe: PromptTemplate | ChatOpenAI | StrOutputParser
    with structured JSON output.
    """
    try:
        from langchain_openai import ChatOpenAI
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_core.output_parsers import StrOutputParser
    except ImportError:
        logger.info("langchain not installed; skipping LangChain OpenAI path")
        return await _score_with_openai_direct(prompt_data, start)

    prompt = ChatPromptTemplate.from_messages([
        ("system", CREDIT_SCORE_SYSTEM_PROMPT),
        ("human", CREDIT_SCORE_HUMAN_PROMPT),
    ])

    llm = ChatOpenAI(
        model=settings.PRIMARY_LLM_MODEL,
        api_key=settings.OPENAI_API_KEY,
        temperature=0,
        max_tokens=512,
    )

    chain = prompt | llm | StrOutputParser()
    raw = await chain.ainvoke(prompt_data)
    elapsed_ms = int((time.monotonic() - start) * 1000)
    return _parse_llm_response(raw, settings.PRIMARY_LLM_MODEL, elapsed_ms)


async def _score_with_openai_direct(
    prompt_data: dict, start: float
) -> Optional[CreditDecisionResult]:
    """Direct OpenAI SDK path when LangChain is not installed."""
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    human_msg = CREDIT_SCORE_HUMAN_PROMPT.format(**prompt_data)

    response = await client.chat.completions.create(
        model=settings.PRIMARY_LLM_MODEL,
        messages=[
            {"role": "system", "content": CREDIT_SCORE_SYSTEM_PROMPT},
            {"role": "user", "content": human_msg},
        ],
        temperature=0,
        max_tokens=512,
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content
    elapsed_ms = int((time.monotonic() - start) * 1000)
    return _parse_llm_response(raw, settings.PRIMARY_LLM_MODEL, elapsed_ms)


async def _score_with_anthropic(
    prompt_data: dict, start: float
) -> Optional[CreditDecisionResult]:
    """Anthropic fallback using either LangChain or direct Anthropic SDK."""
    try:
        from langchain_anthropic import ChatAnthropic
        from langchain_core.prompts import ChatPromptTemplate
        from langchain_core.output_parsers import StrOutputParser

        prompt = ChatPromptTemplate.from_messages([
            ("system", CREDIT_SCORE_SYSTEM_PROMPT),
            ("human", CREDIT_SCORE_HUMAN_PROMPT),
        ])
        llm = ChatAnthropic(
            model=settings.FALLBACK_LLM_MODEL,
            api_key=settings.ANTHROPIC_API_KEY,
            temperature=0,
            max_tokens=512,
        )
        chain = prompt | llm | StrOutputParser()
        raw = await chain.ainvoke(prompt_data)
    except ImportError:
        from anthropic import AsyncAnthropic

        ac = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        human_msg = CREDIT_SCORE_HUMAN_PROMPT.format(**prompt_data)
        response = await ac.messages.create(
            model=settings.FALLBACK_LLM_MODEL,
            max_tokens=512,
            system=CREDIT_SCORE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": human_msg}],
        )
        raw = response.content[0].text

    elapsed_ms = int((time.monotonic() - start) * 1000)
    return _parse_llm_response(raw, settings.FALLBACK_LLM_MODEL, elapsed_ms)
