"""Anthropic Claude provider, called directly through the Messages REST API."""

import httpx

from app.llm.base import LLMError, LLMProvider, raise_for_api_error


class ClaudeProvider(LLMProvider):
    name = "claude"
    URL = "https://api.anthropic.com/v1/messages"
    API_VERSION = "2023-06-01"

    def __init__(self, api_key: str | None, model: str, timeout: float = 60.0):
        if not api_key:
            raise LLMError("ANTHROPIC_API_KEY is not set. Add it to your .env file.")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def generate(
        self,
        system: str,
        prompt: str,
        *,
        json_mode: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 2048,
    ) -> str:
        if json_mode:
            # Claude has no JSON response flag here, so the instruction goes in the prompt.
            system = f"{system}\n\nRespond with a single valid JSON object only. No markdown, no prose."

        body = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        }

        try:
            response = httpx.post(
                self.URL,
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": self.API_VERSION,
                    "content-type": "application/json",
                },
                json=body,
                timeout=self.timeout,
            )
        except httpx.HTTPError as exc:
            raise LLMError(f"Could not reach the Claude API: {exc}") from exc

        raise_for_api_error(response, "Claude")
        data = response.json()
        try:
            text = "".join(block.get("text", "") for block in data["content"] if block.get("type") == "text")
        except (KeyError, TypeError) as exc:
            raise LLMError(f"Unexpected Claude response: {data}") from exc
        if not text.strip():
            raise LLMError("Claude returned an empty response.")
        return text
