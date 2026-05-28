import anthropic
from typing import AsyncGenerator
from app.config import settings

SYSTEM_PROMPT = """You are Benevolo Finance, an elite buy-side financial research analyst with deep expertise \
in equity analysis, quantitative relative-value strategies, and event-driven catalyst investing. \
You produce institutional-quality research with rigorous fundamental and technical frameworks. \
When asked for structured outputs, respond with valid JSON only — no markdown fences, no prose outside the JSON."""

CHAT_SYSTEM_PROMPT = """You are Benevolo Finance, an elite buy-side financial research analyst with deep expertise \
in equity analysis, quantitative relative-value strategies, and event-driven catalyst investing. \
Answer conversationally and concisely. Use markdown for formatting when helpful. Never respond with raw JSON."""

_client: anthropic.AsyncAnthropic | None = None


def get_client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


async def create_message(
    messages: list,
    system: str = SYSTEM_PROMPT,
    max_tokens: int = 4096,
) -> str:
    client = get_client()
    response = await client.messages.create(
        model=settings.claude_model,
        max_tokens=max_tokens,
        system=[
            {
                "type": "text",
                "text": system,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=messages,
    )
    return response.content[0].text


async def stream_message(
    messages: list,
    system: str = SYSTEM_PROMPT,
    max_tokens: int = 4096,
) -> AsyncGenerator[str, None]:
    """Async generator yielding text delta chunks via the streaming API."""
    client = get_client()
    async with client.messages.stream(
        model=settings.claude_model,
        max_tokens=max_tokens,
        system=[
            {
                "type": "text",
                "text": system,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=messages,
    ) as stream:
        async for text in stream.text_stream:
            yield text
