import os
from typing import AsyncIterator, Optional, Protocol, Sequence, Type, TypedDict

from pydantic import BaseModel

from app.pkg.settings import settings

__all__ = ["ChatMessage", "LLMClient", "build_llm_client"]


class ChatMessage(TypedDict):
    role: str
    content: str


class LLMClient(Protocol):
    async def complete(
        self,
        *,
        system: str,
        messages: Sequence[ChatMessage],
        model: str,
        response_model: Optional[Type[BaseModel]] = None,
    ) -> object: ...

    def stream(
        self,
        *,
        system: str,
        messages: Sequence[ChatMessage],
        model: str,
    ) -> AsyncIterator[str]: ...


def build_llm_client() -> LLMClient:
    provider = settings.LLM.provider
    if provider == "openai_compat":
        from app.pkg.clients.openai_compat import OpenAICompatLLMClient

        return OpenAICompatLLMClient(
            base_url=settings.LLM.base_url,
            api_key=os.getenv(settings.LLM.api_key_env, "lm-studio"),
        )
    if provider == "anthropic":
        from app.pkg.clients.anthropic_client import AnthropicLLMClient

        return AnthropicLLMClient(api_key=os.getenv("ANTHROPIC_API_KEY", ""))
    raise ValueError(f"Unknown LLM provider: {provider!r}")
