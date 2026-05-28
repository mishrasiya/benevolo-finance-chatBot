"""
Three prompt chains, each returning (narrative: str, structured_data: dict).

Chain design:
  equity_thesis     – step 1: resolve ticker  →  step 2: full thesis JSON  →  step 3: narrative
  pair_trade        – step 1: generate trade JSON                            →  step 2: narrative
  catalyst_forecast – step 1: generate catalysts JSON                        →  step 2: narrative
  general           – single-turn conversational response

Each chain also exposes:
  prepare_<chain>()        – run the structured steps only, return the JSON dict
  stream_<chain>_narrative()  – stream the narrative step as text chunks
  stream_general()         – stream a general conversational response

These are used by the /api/chat/stream SSE endpoint.
"""

import json
import re
from typing import AsyncGenerator
from app.services.claude_client import create_message, stream_message, CHAT_SYSTEM_PROMPT


# ---------- helpers ----------

def _parse_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}", text)
        if m:
            return json.loads(m.group(0))
        raise ValueError(f"Cannot parse JSON from: {text[:300]}")


# ═══════════════════════════════════════════════════════════════
#  EQUITY THESIS
# ═══════════════════════════════════════════════════════════════

async def prepare_equity_thesis(user_query: str, entity: str) -> dict:
    """Steps 1 + 2: resolve ticker then generate structured thesis JSON."""
    step1 = await create_message(
        messages=[
            {
                "role": "user",
                "content": (
                    f"Extract the stock ticker and company name from this query.\n"
                    f"If only a company name is given infer the most likely ticker.\n"
                    f"Query: {user_query}\n\n"
                    f'Return JSON only: {{"ticker":"AAPL","company_name":"Apple Inc.","exchange":"NASDAQ"}}'
                ),
            }
        ],
        max_tokens=200,
    )
    try:
        ticker_info = _parse_json(step1)
    except ValueError:
        ticker_info = {"ticker": entity.upper(), "company_name": entity, "exchange": "Unknown"}

    ticker = ticker_info.get("ticker", entity.upper())
    company = ticker_info.get("company_name", entity)

    step2 = await create_message(
        messages=[
            {
                "role": "user",
                "content": f"""Generate a comprehensive institutional equity thesis for {ticker} ({company}).
Return ONLY this JSON schema (no other text):
{{
  "ticker": "string",
  "company_name": "string",
  "sector": "string",
  "current_price_context": "string",
  "investment_horizon": "string",
  "bull_case": {{
    "summary": "string",
    "key_drivers": ["string"],
    "upside_target": "string",
    "probability": "string"
  }},
  "bear_case": {{
    "summary": "string",
    "key_risks": ["string"],
    "downside_target": "string",
    "probability": "string"
  }},
  "base_case": {{
    "summary": "string",
    "price_target": "string",
    "rationale": "string"
  }},
  "catalysts": ["string"],
  "risks": ["string"],
  "recommendation": "BUY|SELL|HOLD",
  "conviction_level": "HIGH|MEDIUM|LOW"
}}

Original query: {user_query}""",
            }
        ],
        max_tokens=3000,
    )
    return _parse_json(step2)


async def stream_equity_narrative(structured_data: dict) -> AsyncGenerator[str, None]:
    """Step 3: stream the narrative analyst note."""
    async for chunk in stream_message(
        messages=[
            {
                "role": "user",
                "content": (
                    "Write a concise 3-4 paragraph analyst note based on this equity thesis. "
                    "Lead with the recommendation and conviction. Be specific and professional.\n\n"
                    f"Thesis: {json.dumps(structured_data)}"
                ),
            }
        ],
        max_tokens=700,
    ):
        yield chunk


async def generate_equity_thesis(
    user_query: str, entity: str, chat_history: list | None = None
) -> tuple[str, dict]:
    structured_data = await prepare_equity_thesis(user_query, entity)
    narrative = await create_message(
        messages=[
            {
                "role": "user",
                "content": (
                    "Write a concise 3-4 paragraph analyst note based on this equity thesis. "
                    "Lead with the recommendation and conviction. Be specific and professional.\n\n"
                    f"Thesis: {json.dumps(structured_data)}"
                ),
            }
        ],
        max_tokens=700,
    )
    return narrative, structured_data


# ═══════════════════════════════════════════════════════════════
#  PAIR TRADE
# ═══════════════════════════════════════════════════════════════

async def prepare_pair_trade(user_query: str, entity: str) -> dict:
    """Step 1: generate structured pair trade JSON."""
    step1 = await create_message(
        messages=[
            {
                "role": "user",
                "content": f"""Generate a well-reasoned long/short pair trade for: {user_query}
Return ONLY this JSON schema:
{{
  "theme": "string",
  "long_leg": {{
    "ticker": "string",
    "name": "string",
    "rationale": "string",
    "entry_price_context": "string"
  }},
  "short_leg": {{
    "ticker": "string",
    "name": "string",
    "rationale": "string",
    "entry_price_context": "string"
  }},
  "spread_rationale": "string",
  "historical_correlation": "string",
  "entry_triggers": ["string"],
  "exit_triggers": ["string"],
  "risk_factors": ["string"],
  "expected_duration": "string"
}}""",
            }
        ],
        max_tokens=2500,
    )
    return _parse_json(step1)


async def stream_pair_narrative(structured_data: dict) -> AsyncGenerator[str, None]:
    """Step 2: stream the pair trade pitch."""
    async for chunk in stream_message(
        messages=[
            {
                "role": "user",
                "content": (
                    "Write a concise 2-3 paragraph pair trade pitch. "
                    "Name the long and short legs, explain the spread thesis, and flag key risks.\n\n"
                    f"Trade: {json.dumps(structured_data)}"
                ),
            }
        ],
        max_tokens=600,
    ):
        yield chunk


async def generate_pair_trade(
    user_query: str, entity: str, chat_history: list | None = None
) -> tuple[str, dict]:
    structured_data = await prepare_pair_trade(user_query, entity)
    narrative = await create_message(
        messages=[
            {
                "role": "user",
                "content": (
                    "Write a concise 2-3 paragraph pair trade pitch. "
                    "Name the long and short legs, explain the spread thesis, and flag key risks.\n\n"
                    f"Trade: {json.dumps(structured_data)}"
                ),
            }
        ],
        max_tokens=600,
    )
    return narrative, structured_data


# ═══════════════════════════════════════════════════════════════
#  CATALYST FORECAST
# ═══════════════════════════════════════════════════════════════

async def prepare_catalyst_forecast(user_query: str, entity: str) -> dict:
    """Step 1: generate structured catalyst JSON."""
    step1 = await create_message(
        messages=[
            {
                "role": "user",
                "content": f"""Identify and analyse upcoming catalysts for: {user_query}
Return ONLY this JSON schema:
{{
  "ticker": "string",
  "company_name": "string",
  "catalysts": [
    {{
      "name": "string",
      "date_estimate": "string",
      "type": "EARNINGS|FDA_APPROVAL|PRODUCT_LAUNCH|MACRO|REGULATORY|M_AND_A|OTHER",
      "probability": "string",
      "expected_impact": "HIGHLY_POSITIVE|POSITIVE|NEUTRAL|NEGATIVE|HIGHLY_NEGATIVE",
      "details": "string"
    }}
  ],
  "sentiment": "BULLISH|BEARISH|NEUTRAL",
  "time_horizon": "string",
  "key_risks": ["string"]
}}

Query: {user_query}""",
            }
        ],
        max_tokens=2500,
    )
    return _parse_json(step1)


async def stream_catalyst_narrative(structured_data: dict) -> AsyncGenerator[str, None]:
    """Step 2: stream the catalyst preview."""
    async for chunk in stream_message(
        messages=[
            {
                "role": "user",
                "content": (
                    "Write a concise 2-3 paragraph catalyst preview. Highlight the highest-impact "
                    "events and summarise overall sentiment.\n\n"
                    f"Data: {json.dumps(structured_data)}"
                ),
            }
        ],
        max_tokens=600,
    ):
        yield chunk


async def generate_catalyst_forecast(
    user_query: str, entity: str, chat_history: list | None = None
) -> tuple[str, dict]:
    structured_data = await prepare_catalyst_forecast(user_query, entity)
    narrative = await create_message(
        messages=[
            {
                "role": "user",
                "content": (
                    "Write a concise 2-3 paragraph catalyst preview. Highlight the highest-impact "
                    "events and summarise overall sentiment.\n\n"
                    f"Data: {json.dumps(structured_data)}"
                ),
            }
        ],
        max_tokens=600,
    )
    return narrative, structured_data


# ═══════════════════════════════════════════════════════════════
#  GENERAL
# ═══════════════════════════════════════════════════════════════

async def stream_general(
    user_query: str, chat_history: list | None = None
) -> AsyncGenerator[str, None]:
    """Stream a general conversational response with rolling history."""
    messages: list = []
    if chat_history:
        for m in chat_history[-8:]:
            messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": user_query})
    async for chunk in stream_message(messages, system=CHAT_SYSTEM_PROMPT, max_tokens=1000):
        yield chunk


async def generate_general_response(
    user_query: str, chat_history: list | None = None
) -> str:
    messages: list = []
    if chat_history:
        for m in chat_history[-8:]:
            messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": user_query})
    return await create_message(messages, system=CHAT_SYSTEM_PROMPT, max_tokens=1000)
