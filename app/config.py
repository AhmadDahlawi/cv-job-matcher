"""Application settings loaded from environment variables (.env supported)."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    llm_provider: str
    gemini_api_key: str | None
    gemini_model: str
    anthropic_api_key: str | None
    claude_model: str
    db_path: str
    request_timeout: float


def get_settings() -> Settings:
    return Settings(
        llm_provider=os.getenv("LLM_PROVIDER", "gemini").strip().lower(),
        gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY") or None,
        claude_model=os.getenv("CLAUDE_MODEL", "claude-haiku-5-5"),
        db_path=os.getenv("DB_PATH", "data/matches.db"),
        request_timeout=float(os.getenv("REQUEST_TIMEOUT", "60")),
    )
