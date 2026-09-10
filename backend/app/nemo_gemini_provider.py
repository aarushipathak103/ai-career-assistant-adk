"""Custom NeMo Guardrails LLM provider that wraps the project's existing
google-genai SDK, so NeMo can call Gemini without adding a new dependency
(NeMo 0.24.0 has no built-in Gemini provider in its default framework).

Implements the ``nemoguardrails.types.LLMModel`` protocol and is registered
under the provider name ``gemini_native`` for use in a rails config as:

    models:
      - type: main
        engine: gemini_native
        model: gemini-2.5-flash-lite
"""

from __future__ import annotations

import os
from typing import Any, AsyncIterator, List, Optional, Union

from google import genai
from nemoguardrails.llm.frameworks import get_default_framework, get_framework
from nemoguardrails.types import ChatMessage, LLMResponse, LLMResponseChunk, Role

PROVIDER_NAME = "gemini_native"

_ROLE_TO_GENAI = {
    Role.USER: "user",
    Role.ASSISTANT: "model",
    Role.SYSTEM: "user",  # genai has no distinct system turn in simple content lists
    Role.TOOL: "user",
}


def _prompt_to_text(prompt: Union[str, List[ChatMessage]]) -> str:
    """Flatten a NeMo prompt (plain string or ChatMessage list) into text.

    Self-check tasks render a single rendered prompt string via Jinja2, so
    the string case is what this project's use actually exercises today;
    the ChatMessage branch is kept for protocol completeness.
    """
    if isinstance(prompt, str):
        return prompt
    parts = []
    for message in prompt:
        if message.content:
            parts.append(str(message.content))
    return "\n".join(parts)


class GeminiNativeModel:
    """Minimal LLMModel adapter around google.genai.Client for NeMo Guardrails."""

    def __init__(self, model: str, **kwargs: Any) -> None:
        self._model_name = model
        api_key = kwargs.get("api_key") or os.environ.get("GOOGLE_API_KEY")
        self._client = genai.Client(api_key=api_key) if api_key else genai.Client()

    async def generate_async(
        self,
        prompt: Union[str, List[ChatMessage]],
        *,
        stop: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        contents = _prompt_to_text(prompt)
        response = await self._client.aio.models.generate_content(
            model=self._model_name,
            contents=contents,
        )
        return LLMResponse(content=response.text or "", model=self._model_name)

    async def stream_async(
        self,
        prompt: Union[str, List[ChatMessage]],
        *,
        stop: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> AsyncIterator[LLMResponseChunk]:
        response = await self.generate_async(prompt, stop=stop, **kwargs)
        yield LLMResponseChunk(delta_content=response.content, model=self._model_name)

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def provider_name(self) -> Optional[str]:
        return PROVIDER_NAME

    @property
    def provider_url(self) -> Optional[str]:
        return None


def register_gemini_provider() -> None:
    """Register the gemini_native provider with NeMo's active LLM framework.

    Safe to call multiple times (re-registration just overwrites the same
    entry in the framework's provider dict).
    """
    framework = get_framework(get_default_framework())
    framework.register_provider(PROVIDER_NAME, GeminiNativeModel)
