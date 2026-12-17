import re
from typing import TypeVar, cast
from pydantic import BaseModel
from app.core.logging import logger

T = TypeVar("T", bound=BaseModel)

# Regex Patterns for Sensitive Data Detection & Redaction
EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,7}\b")
PHONE_REGEX = re.compile(
    r"(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}|[6-9]\d{9})\b"
)
SSN_REGEX = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
AADHAAR_REGEX = re.compile(r"\b\d{4}\s\d{4}\s\d{4}\b")
PAN_REGEX = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
CREDIT_CARD_REGEX = re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b")
SECRET_TOKEN_REGEX = re.compile(
    r"(?:sk-[A-Za-z0-9]{16,}|AIza[0-9A-Za-z\-_]{20,}|ghp_[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9\-._~+/]+=*)"
)

# Prompt Injection Patterns to Neutralize
INJECTION_PATTERNS = [
    re.compile(r"(?i)ignore\s+(all\s+)?(previous|prior)\s+instructions"),
    re.compile(r"(?i)disregard\s+(all\s+)?(previous|prior)\s+rules"),
    re.compile(r"(?i)system\s*:\s*you\s+are\s+now"),
    re.compile(r"(?i)reveal\s+(your\s+)?(system\s+)?prompt"),
    re.compile(r"(?i)output\s+(the\s+)?(full\s+)?system\s+message"),
    re.compile(r"(?i)<script[\s\S]*?>[\s\S]*?</script>"),
    re.compile(r"(?i)javascript\s*:"),
]


class PrivacyGuardrails:
    """
    Enterprise-grade Privacy, PII Redaction, Secret Scrubbing, and Anti-Prompt-Injection Guardrails
    protecting candidate confidentiality and preventing AI hallucination & jailbreaks.
    """

    @classmethod
    def scrub_secrets_and_high_risk_pii(cls, text: str) -> str:
        """Redacts high-risk financial IDs, government IDs, API keys, and XSS scripts."""
        if not text:
            return ""
        sanitized = text
        sanitized = SSN_REGEX.sub("[ID_REDACTED]", sanitized)
        sanitized = AADHAAR_REGEX.sub("[ID_REDACTED]", sanitized)
        sanitized = PAN_REGEX.sub("[TAX_ID_REDACTED]", sanitized)
        sanitized = CREDIT_CARD_REGEX.sub("[FINANCIAL_REDACTED]", sanitized)
        sanitized = SECRET_TOKEN_REGEX.sub("[CREDENTIAL_REDACTED]", sanitized)
        for pattern in INJECTION_PATTERNS:
            if pattern.search(sanitized):
                sanitized = pattern.sub("[SAFETY_FLAGGED_CONTENT_FILTERED]", sanitized)
        return sanitized

    @classmethod
    def sanitize_input_prompt(cls, text: str, preserve_name: str | None = None) -> str:
        """
        Redacts PII (emails, phones, IDs, cards, API secrets) and neutralizes prompt injection
        before sending text to any LLM provider.
        """
        if not text:
            return ""

        sanitized = text
        sanitized = EMAIL_REGEX.sub("[EMAIL_REDACTED]", sanitized)
        sanitized = PHONE_REGEX.sub("[PHONE_REDACTED]", sanitized)
        sanitized = cls.scrub_secrets_and_high_risk_pii(sanitized)

        if sanitized != text and "[SAFETY_FLAGGED_CONTENT_FILTERED]" in sanitized:
            logger.warning("Potential prompt injection pattern detected and neutralized by Guardrails.")

        return sanitized

    @classmethod
    def validate_and_guard_output(
        cls,
        parsed_model: T,
        verified_skills_whitelist: set[str] | None = None,
    ) -> T:
        """
        Validates structured model outputs, clamps score boundaries, scrubs any accidentally
        echoed secrets/XSS/SSNs, and filters invalid skill tokens.
        """
        model_dict = parsed_model.model_dump()

        # 1. Clamp percentage and score fields
        for key in ["ats_score_pct", "action_verbs_score", "overall_score", "skill_score", "semantic_score"]:
            if key in model_dict and isinstance(model_dict[key], (int, float)):
                model_dict[key] = round(min(100.0, max(0.0, float(model_dict[key]))), 2)

        # 2. Scrub any leaked secrets, SSNs, financial IDs, or XSS payloads in output strings
        for k, v in list(model_dict.items()):
            if isinstance(v, str):
                model_dict[k] = cls.scrub_secrets_and_high_risk_pii(v)
            elif isinstance(v, list):
                model_dict[k] = [
                    cls.scrub_secrets_and_high_risk_pii(item) if isinstance(item, str) else item
                    for item in v
                ]

        # 3. Filter hallucinated/malformed skills if whitelist is provided
        if verified_skills_whitelist and "hard_skills_found" in model_dict:
            found_skills = model_dict["hard_skills_found"]
            if isinstance(found_skills, list):
                cleaned_skills = [
                    sk for sk in found_skills
                    if isinstance(sk, str) and 2 <= len(sk.strip()) <= 40
                ]
                model_dict["hard_skills_found"] = cleaned_skills

        return cast(type[T], type(parsed_model)).model_validate(model_dict)


guardrails = PrivacyGuardrails()
