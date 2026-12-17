import html
import re
from abc import ABC, abstractmethod
from typing import Any
import httpx
from app.core.exceptions import AppException
from app.schemas.job import NormalizedJob
from app.services.resume_parser import CANONICAL_SKILLS

HTML_TAG_REGEX = re.compile(r"<[^>]+>")
WHITESPACE_REGEX = re.compile(r"\s+")
INR_SALARY_REGEX = re.compile(
    r"(?:₹|rs\.?|inr)\s*(?P<min>\d+(?:,\d+)*(?:\.\d+)?)\s*(?:-|to|–)\s*(?:₹|rs\.?|inr)?\s*(?P<max>\d+(?:,\d+)*(?:\.\d+)?)\s*(?P<unit>lpa|lakhs?|l|cr|k)?",
    re.IGNORECASE,
)
LPA_SALARY_REGEX = re.compile(
    r"(?P<min>\d+(?:\.\d+)?)\s*(?:-|to|–)\s*(?P<max>\d+(?:\.\d+)?)\s*(?P<unit>lpa|lakhs?|l\b)",
    re.IGNORECASE,
)
USD_SALARY_REGEX = re.compile(
    r"\$(?P<min>\d{2,3}(?:,\d{3})+|\d{2,3}k)\s*(?:-|to|–)\s*\$(?P<max>\d{2,3}(?:,\d{3})+|\d{2,3}k)",
    re.IGNORECASE,
)


class BaseJobSource(ABC):
    """
    Abstract base interface for all external job sources, ATS feeds, and direct API adapters.
    """

    source_name: str = "base"
    source_type: str = "api"
    base_url: str = ""

    DEFAULT_HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
    }

    def __init__(self, timeout_seconds: float = 8.0) -> None:
        self.timeout_seconds = timeout_seconds

    @abstractmethod
    async def fetch_jobs(self, board_token: str) -> list[dict[str, Any]]:
        """
        Fetches raw job listing payloads from the target provider.
        """
        pass

    @abstractmethod
    def normalize_job(self, raw_job: dict[str, Any], company: str | None = None) -> NormalizedJob:
        """
        Transforms a provider-specific raw dictionary into a canonical NormalizedJob schema.
        """
        pass

    async def fetch_and_normalize(self, query: str = "") -> list[NormalizedJob]:
        """
        Fetches raw job listing payloads and normalizes them into canonical schemas.
        """
        try:
            raw_jobs = await self.fetch_jobs(query)
            return [self.normalize_job(j) for j in raw_jobs]
        except Exception:
            return []

    def clean_html(self, html_text: str | None) -> str:
        """
        Strips HTML tags, decodes HTML entities, and collapses redundant whitespace.
        """
        if not html_text:
            return ""
        # 1. Unescape HTML entities
        unescaped = html.unescape(html_text)
        # 2. Strip tags
        stripped = HTML_TAG_REGEX.sub(" ", unescaped)
        # 3. Clean whitespace
        cleaned = WHITESPACE_REGEX.sub(" ", stripped).strip()
        return cleaned

    def extract_skills_from_text(self, text: str) -> list[str]:
        """
        Extracts recognized technical skills using word boundary matching against canonical taxonomy.
        """
        found_skills: set[str] = set()
        for term, canonical in CANONICAL_SKILLS.items():
            pattern = rf"\b{re.escape(term)}\b"
            if re.search(pattern, text, re.IGNORECASE):
                found_skills.add(canonical)
        return sorted(list(found_skills))

    def detect_remote(self, location_str: str | None, title: str, description: str) -> bool:
        """
        Heuristically determines whether a role is remote-friendly.
        """
        combined = f"{location_str or ''} {title} {description[:300]}".lower()
        return any(
            kw in combined
            for kw in ["remote", "work from home", "anywhere", "telecommute", "distributed", "pan india"]
        )

    def extract_salary_range(
        self, text: str
    ) -> tuple[float | None, float | None, str]:
        """
        Attempts to extract annual salary bounds in INR (₹ LPA / Lakhs) or USD.
        """
        # 1. Try Indian LPA format (e.g. 18 - 32 LPA, ₹15 - ₹28 Lakhs)
        inr_match = INR_SALARY_REGEX.search(text) or LPA_SALARY_REGEX.search(text)
        if inr_match:
            try:
                min_str = inr_match.group("min").replace(",", "")
                max_str = inr_match.group("max").replace(",", "")
                min_val = float(min_str)
                max_val = float(max_str)
                unit = (inr_match.groupdict().get("unit") or "lpa").lower()
                if unit in ["lpa", "lakhs", "l"] or min_val < 100:
                    min_val *= 100000.0
                    max_val *= 100000.0
                elif unit == "cr":
                    min_val *= 10000000.0
                    max_val *= 10000000.0
                return min_val, max_val, "INR"
            except Exception:
                pass

        # 2. Try USD format
        usd_match = USD_SALARY_REGEX.search(text)
        if usd_match:
            def parse_salary_val(val_str: str) -> float:
                clean = val_str.lower().replace(",", "").replace("$", "")
                if clean.endswith("k"):
                    return float(clean[:-1]) * 1000.0
                return float(clean)

            try:
                min_val = parse_salary_val(usd_match.group("min"))
                max_val = parse_salary_val(usd_match.group("max"))
                return min_val, max_val, "USD"
            except (ValueError, TypeError):
                pass

        return None, None, "INR"
