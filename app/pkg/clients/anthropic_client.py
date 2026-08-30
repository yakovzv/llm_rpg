from typing import AsyncIterator, Optional, Sequence, Type

from anthropic import AsyncAnthropic
from pydantic import BaseModel

from app.pkg.clients.client import ChatMessage

__all__ = ["AnthropicLLMClient"]

_MAX_TOKENS = 1024


class AnthropicLLMClient:

    def __init__(self, api_key: str):
        self._client = AsyncAnthropic(api_key=api_key or None)

    async def complete(
        self,
        *,
        system: str,
        messages: Sequence[ChatMessage],
        model: str,
        response_model: Optional[Type[BaseModel]] = None,
    ) -> object:
        if response_model is not None:
            resp = await self._client.messages.parse(
                model=model,
                max_tokens=_MAX_TOKENS,
                system=system,
                messages=list(messages),
                output_format=response_model,
            )
            return resp.parsed_output
        resp = await self._client.messages.create(
            model=model,
            max_tokens=_MAX_TOKENS,
            system=system,
            messages=list(messages),
        )
        return next((b.text for b in resp.content if b.type == "text"), "")

    async def stream(
        self,
        *,
        system: str,
        messages: Sequence[ChatMessage],
        model: str,
    ) -> AsyncIterator[str]:
        async with self._client.messages.stream(
            model=model,
            max_tokens=_MAX_TOKENS,
            system=system,
            messages=list(messages),
        ) as stream:
            async for text in stream.text_stream:
                yield text
