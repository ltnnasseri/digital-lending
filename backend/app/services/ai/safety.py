"""
AI Safety Layer.

Wraps all user inputs before they reach LLMs and all LLM outputs
before they reach users. Prevents prompt injection and PII leakage.
"""
import logging
from dataclasses import dataclass
from typing import Optional

from app.services.ai.prompt_templates import (
    detect_injection,
    redact_pii,
    sanitize_input,
    scan_output_for_pii,
)

logger = logging.getLogger(__name__)


@dataclass
class SafetyCheckResult:
    is_safe: bool
    sanitized_text: str
    rejection_reason: Optional[str] = None
    injection_pattern: Optional[str] = None


def check_input(text: str, max_length: int = 2000) -> SafetyCheckResult:
    """
    Full input safety pipeline:
    1. Length check
    2. HTML sanitization
    3. Injection pattern detection

    Returns SafetyCheckResult with is_safe=False if any check fails.
    """
    if len(text) > max_length:
        return SafetyCheckResult(
            is_safe=False,
            sanitized_text=text[:max_length],
            rejection_reason=f"Message exceeds {max_length} character limit.",
        )

    sanitized = sanitize_input(text)

    is_injection, pattern = detect_injection(sanitized)
    if is_injection:
        logger.warning("safety.injection_detected pattern=%s", pattern)
        return SafetyCheckResult(
            is_safe=False,
            sanitized_text=sanitized,
            rejection_reason="Your message contains content that cannot be processed by the lending assistant.",
            injection_pattern=pattern,
        )

    return SafetyCheckResult(is_safe=True, sanitized_text=sanitized)


def check_output(text: str) -> str:
    """
    Scan LLM output for PII and redact if found.
    Returns the (possibly redacted) text.
    """
    has_pii, patterns = scan_output_for_pii(text)
    if has_pii:
        logger.warning("safety.pii_in_output patterns=%s", patterns)
        return redact_pii(text)
    return text
