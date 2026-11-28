"""Core logic: call the LLM, parse its JSON and validate it."""

import json
import re

from pydantic import ValidationError

from app import prompts
from app.llm import LLMError, LLMProvider
from app.schemas import CoverLetterRequest, MatchResult

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def parse_json_object(text: str) -> dict:
    """Extract a JSON object from model output, tolerating markdown fences or extra text."""
    cleaned = _FENCE.sub("", text.strip())
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object found in the response")
    return json.loads(cleaned[start : end + 1])


def analyze_match(provider: LLMProvider, cv_text: str, job_text: str, max_repairs: int = 1) -> MatchResult:
    """Ask the LLM to compare a CV with a job. If the JSON is invalid, ask it to fix it."""
    raw = provider.generate(
        prompts.MATCH_SYSTEM,
        prompts.build_match_prompt(cv_text, job_text),
        json_mode=True,
        temperature=0.1,
    )
    for attempt in range(max_repairs + 1):
        try:
            return MatchResult.model_validate(parse_json_object(raw))
        except (ValueError, ValidationError) as exc:
            if attempt == max_repairs:
                raise LLMError(f"The model did not return valid JSON: {exc}") from exc
            raw = provider.generate(
                prompts.MATCH_SYSTEM,
                prompts.build_repair_prompt(raw, str(exc)),
                json_mode=True,
                temperature=0.0,
            )
    raise AssertionError("unreachable")


def write_cover_letter(provider: LLMProvider, request: CoverLetterRequest) -> str:
    prompt = prompts.build_cover_letter_prompt(
        request.cv_text,
        request.job_text,
        language=request.language,
        tone=request.tone,
        job_title=request.job_title,
        company=request.company,
    )
    return provider.generate(prompts.COVER_LETTER_SYSTEM, prompt, temperature=0.7).strip()
