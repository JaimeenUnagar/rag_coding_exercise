from collections.abc import AsyncGenerator

import anthropic

from src.config.settings import settings
from src.generation.prompt_builder import SYSTEM_PROMPT

_client: anthropic.AsyncAnthropic | None = None


def get_client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


class LLMGenerator:
    MODEL = "claude-sonnet-4-5-20250929"
    MAX_TOKENS = 1024
    TEMPERATURE = 0.0

    async def generate_stream(
        self, messages: list[dict]
    ) -> AsyncGenerator[str, None]:
        client = get_client()
        async with client.messages.stream(
            model=self.MODEL,
            max_tokens=self.MAX_TOKENS,
            temperature=self.TEMPERATURE,
            system=SYSTEM_PROMPT,
            messages=messages,
        ) as stream:
            async for text in stream.text_stream:
                yield text
