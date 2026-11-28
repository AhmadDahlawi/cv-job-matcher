"""LLM providers and a factory that picks one based on configuration."""

from app.config import Settings
from app.llm.base import LLMError, LLMProvider
from app.llm.claude import ClaudeProvider
from app.llm.gemini import GeminiProvider
from app.llm.mock import MockProvider

__all__ = ["LLMError", "LLMProvider", "get_provider"]


def get_provider(settings: Settings) -> LLMProvider:
    """Return the provider named by LLM_PROVIDER (gemini, claude, or mock)."""
    provider = settings.llm_provider
    if provider == "gemini":
        return GeminiProvider(settings.gemini_api_key, settings.gemini_model, settings.request_timeout)
    if provider in {"claude", "anthropic"}:
        return ClaudeProvider(settings.anthropic_api_key, settings.claude_model, settings.request_timeout)
    if provider == "mock":
        return MockProvider()
    raise LLMError(f"Unknown LLM_PROVIDER '{provider}'. Use 'gemini', 'claude' or 'mock'.")
