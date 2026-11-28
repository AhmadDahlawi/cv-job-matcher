"""Common interface that every LLM provider implements."""

from abc import ABC, abstractmethod

import httpx


class LLMError(Exception):
    """Raised when an LLM provider is misconfigured or returns an unusable response."""


class LLMProvider(ABC):
    """A minimal text-in / text-out interface so the rest of the app is provider-agnostic."""

    name: str = "base"

    @abstractmethod
    def generate(
        self,
        system: str,
        prompt: str,
        *,
        json_mode: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> str:
        """Return the model's text response for a system prompt and a user prompt."""


def raise_for_api_error(response: httpx.Response, provider: str) -> None:
    """Turn HTTP errors from a provider into a readable LLMError."""
    if response.is_success:
        return
    try:
        detail = response.json()
    except ValueError:
        detail = response.text[:500]
    raise LLMError(f"{provider} API error {response.status_code}: {detail}")
