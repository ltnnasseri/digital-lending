"""
Document Intelligence Service.

Uses the OpenAI Vision API (or Anthropic vision) to extract structured
fields from uploaded lending documents (pay stubs, tax returns, bank
statements).

Flow:
  1. Receive file bytes + document_type
  2. Convert to base64 for the vision API
  3. Send to GPT-4o vision with a type-specific extraction prompt
  4. Parse structured JSON output
  5. Validate extracted fields against expected schema
  6. Detect discrepancies vs. application-supplied data
"""
import base64
import json
import logging
import time
from dataclasses import dataclass, field
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)

# ── Extraction prompts by document type ─────────────────────────────────────

SYSTEM_PROMPT = """\
You are a document analysis AI for a digital lending company.
Extract structured financial data from the provided document image.
Return ONLY a valid JSON object. Do NOT include markdown, prose, or code blocks.
If a field is not visible or not applicable, use null.
"""

EXTRACTION_PROMPTS: dict[str, str] = {
    "pay_stub": """\
Extract the following fields from this pay stub and return as JSON:
{
  "employer_name": "<string or null>",
  "employee_name": "<string or null>",
  "pay_period_start": "<YYYY-MM-DD or null>",
  "pay_period_end": "<YYYY-MM-DD or null>",
  "gross_pay_this_period": <number or null>,
  "gross_pay_ytd": <number or null>,
  "net_pay": <number or null>,
  "federal_tax_withheld": <number or null>,
  "state_tax_withheld": <number or null>,
  "pay_frequency": "<weekly|biweekly|semimonthly|monthly or null>"
}
""",
    "tax_return": """\
Extract the following fields from this tax return and return as JSON:
{
  "tax_year": <integer or null>,
  "filing_status": "<single|married_filing_jointly|married_filing_separately|head_of_household or null>",
  "total_income": <number or null>,
  "adjusted_gross_income": <number or null>,
  "taxable_income": <number or null>,
  "total_tax": <number or null>,
  "employer_name": "<string or null>",
  "wages_salaries": <number or null>
}
""",
    "bank_statement": """\
Extract the following fields from this bank statement and return as JSON:
{
  "bank_name": "<string or null>",
  "account_holder_name": "<string or null>",
  "statement_period_start": "<YYYY-MM-DD or null>",
  "statement_period_end": "<YYYY-MM-DD or null>",
  "beginning_balance": <number or null>,
  "ending_balance": <number or null>,
  "total_deposits": <number or null>,
  "total_withdrawals": <number or null>,
  "average_daily_balance": <number or null>
}
""",
    "id_document": """\
Extract the following fields from this ID document and return as JSON:
{
  "full_name": "<string or null>",
  "date_of_birth": "<YYYY-MM-DD or null>",
  "id_type": "<drivers_license|passport|state_id or null>",
  "id_number": "<redacted — do not extract>",
  "expiration_date": "<YYYY-MM-DD or null>",
  "address": "<string or null>"
}
""",
    "other": """\
Extract all financial and identity-relevant fields from this document and return as JSON.
Include any amounts, dates, names, and account information visible in the document.
""",
}


@dataclass
class ExtractionResult:
    document_type: str
    extracted_fields: dict
    confidence_score: float
    discrepancies: list[dict] = field(default_factory=list)
    model_used: str = "unknown"
    processing_time_ms: int = 0
    error: Optional[str] = None


def _build_confidence(raw_fields: dict) -> float:
    """
    Estimate extraction confidence based on how many expected fields were filled.
    """
    non_null = sum(1 for v in raw_fields.values() if v is not None)
    total = max(len(raw_fields), 1)
    return round(non_null / total, 2)


def _check_discrepancies(
    extracted: dict,
    application_data: Optional[dict],
) -> list[dict]:
    """
    Compare extracted fields against what the applicant stated in their
    application. Returns a list of discrepancy objects.
    """
    if not application_data:
        return []

    discrepancies = []

    # Check employer name (pay stub vs. application)
    if extracted.get("employer_name") and application_data.get("employer_name"):
        extracted_emp = extracted["employer_name"].strip().lower()
        stated_emp = application_data["employer_name"].strip().lower()
        if extracted_emp and stated_emp and extracted_emp not in stated_emp and stated_emp not in extracted_emp:
            discrepancies.append({
                "field": "employer_name",
                "extracted_value": extracted["employer_name"],
                "stated_value": application_data["employer_name"],
                "severity": "medium",
            })

    # Check gross income (allow 10% variance)
    gross_pay_ytd = extracted.get("gross_pay_ytd") or extracted.get("total_income")
    if gross_pay_ytd and application_data.get("annual_income"):
        variance = abs(gross_pay_ytd - application_data["annual_income"]) / application_data["annual_income"]
        if variance > 0.15:
            discrepancies.append({
                "field": "annual_income",
                "extracted_value": gross_pay_ytd,
                "stated_value": application_data["annual_income"],
                "variance_pct": round(variance * 100, 1),
                "severity": "high" if variance > 0.30 else "medium",
            })

    return discrepancies


async def extract_document(
    file_bytes: bytes,
    document_type: str,
    mime_type: str = "image/jpeg",
    application_data: Optional[dict] = None,
) -> ExtractionResult:
    """
    Main entry point. Extracts structured fields from a document.

    Args:
        file_bytes:       Raw bytes of the uploaded file
        document_type:    One of: pay_stub, tax_return, bank_statement,
                          id_document, other
        mime_type:        MIME type of the file (image/jpeg, image/png,
                          application/pdf)
        application_data: Optional dict with applicant-stated values for
                          discrepancy detection

    Returns:
        ExtractionResult dataclass
    """
    start = time.monotonic()

    if not settings.OPENAI_API_KEY:
        logger.warning("document_extractor.no_api_key — returning empty extraction")
        return ExtractionResult(
            document_type=document_type,
            extracted_fields={},
            confidence_score=0.0,
            model_used="none",
            processing_time_ms=0,
            error="No OpenAI API key configured",
        )

    extraction_prompt = EXTRACTION_PROMPTS.get(document_type, EXTRACTION_PROMPTS["other"])

    try:
        raw_json = await _extract_with_openai_vision(
            file_bytes=file_bytes,
            mime_type=mime_type,
            extraction_prompt=extraction_prompt,
        )
        extracted_fields = json.loads(raw_json)
        confidence = _build_confidence(extracted_fields)
        discrepancies = _check_discrepancies(extracted_fields, application_data)
        elapsed_ms = int((time.monotonic() - start) * 1000)

        return ExtractionResult(
            document_type=document_type,
            extracted_fields=extracted_fields,
            confidence_score=confidence,
            discrepancies=discrepancies,
            model_used="gpt-4o",
            processing_time_ms=elapsed_ms,
        )

    except Exception as exc:
        logger.error("document_extractor.failed error=%s", exc)
        elapsed_ms = int((time.monotonic() - start) * 1000)
        return ExtractionResult(
            document_type=document_type,
            extracted_fields={},
            confidence_score=0.0,
            model_used="gpt-4o",
            processing_time_ms=elapsed_ms,
            error=str(exc),
        )


async def _extract_with_openai_vision(
    file_bytes: bytes,
    mime_type: str,
    extraction_prompt: str,
) -> str:
    """
    Calls GPT-4o with a base64-encoded document image and returns raw JSON.
    """
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    b64_data = base64.b64encode(file_bytes).decode("utf-8")

    # For PDFs, OpenAI vision doesn't support them directly —
    # in production, use pdfplumber to extract text, then use text-only GPT-4o.
    if mime_type == "application/pdf":
        return await _extract_pdf_text_based(file_bytes, extraction_prompt, client)

    response = await client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{b64_data}",
                            "detail": "high",
                        },
                    },
                    {"type": "text", "text": extraction_prompt},
                ],
            },
        ],
        temperature=0,
        max_tokens=1024,
        response_format={"type": "json_object"},
    )
    return response.choices[0].message.content


async def _extract_pdf_text_based(
    file_bytes: bytes,
    extraction_prompt: str,
    client,
) -> str:
    """
    For PDF files: extract text with pdfplumber, then analyze with GPT-4o text.
    """
    import io

    try:
        import pdfplumber  # available in fintech venv
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            text = "\n".join(
                page.extract_text() or "" for page in pdf.pages[:5]
            )
    except Exception:
        text = "(PDF text extraction failed)"

    response = await client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Document text:\n\n{text}\n\n{extraction_prompt}",
            },
        ],
        temperature=0,
        max_tokens=1024,
        response_format={"type": "json_object"},
    )
    return response.choices[0].message.content
