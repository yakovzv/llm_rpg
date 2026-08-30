from typing import AsyncIterator, Optional, Sequence, Type

from openai import AsyncOpenAI
from pydantic import BaseModel

from app.pkg.clients.client import ChatMessage

__all__ = ["OpenAICompatLLMClient"]

_MAX_TOKENS = 2048


def _text(message) -> str:
    # reasoning models may leave content empty and put the answer in reasoning_content
    return (message.content or getattr(message, "reasoning_content", None) or "").strip()


class OpenAICompatLLMClient:
    def __init__(self, base_url: str, api_key: str):
        self._client = AsyncOpenAI(
            base_url=base_url,
            api_key=api_key or "lm-studio",
            timeout=120.0,
            max_retries=1,
        )

    async def complete(
        self,
        *,
        system: str,
        messages: Sequence[ChatMessage],
        model: str,
        response_model: Optional[Type[BaseModel]] = None,
    ) -> object:
        payload = [{"role": "system", "content": system}, *messages]
        kwargs: dict = {"model": model, "messages": payload, "max_tokens": _MAX_TOKENS}
        if response_model is not None:
            kwargs["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": response_model.__name__,
                    "schema": response_model.model_json_schema(),
                },
            }
        resp = await self._client.chat.completions.create(**kwargs)
        content = _text(resp.choices[0].message)
        if response_model is None:
            return content
        try:
            return response_model.model_validate_json(content)
        except Exception:
            repair = [
                *payload,
                {"role": "assistant", "content": content},
                {"role": "user", "content": "Верни ТОЛЬКО валидный JSON по схеме, без пояснений."},
            ]
            resp2 = await self._client.chat.completions.create(
                model=model,
                messages=repair,
                max_tokens=_MAX_TOKENS,
                response_format=kwargs["response_format"],
            )
            return response_model.model_validate_json(_text(resp2.choices[0].message))

    async def stream(
        self,
        *,
        system: str,
        messages: Sequence[ChatMessage],
        model: str,
    ) -> AsyncIterator[str]:
        payload = [{"role": "system", "content": system}, *messages]
        stream = await self._client.chat.completions.create(
            model=model, messages=payload, max_tokens=_MAX_TOKENS, stream=True
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta
            piece = delta.content or getattr(delta, "reasoning_content", None)
            if piece:
                yield piece
