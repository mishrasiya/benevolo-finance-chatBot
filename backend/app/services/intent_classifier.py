import json
from app.services.claude_client import create_message

INTENT_SYSTEM = """\
You are an intent classifier for a financial research platform.
Classify the user query into exactly one intent:
  - equity_thesis   : user wants analysis, investment thesis, or recommendation for a specific stock/company
  - pair_trade      : user wants a long/short pair trade or relative-value trade idea
  - catalyst_forecast : user wants upcoming catalysts, events, or news-flow analysis for a ticker
  - general         : general financial question, macro discussion, or anything else

Return ONLY valid JSON, no extra text:
{"intent": "<intent>", "extracted_entity": "<ticker or topic, empty string if none>", "confidence": <0.0-1.0>}"""


async def classify_intent(user_message: str) -> dict:
    raw = await create_message(
        messages=[{"role": "user", "content": user_message}],
        system=INTENT_SYSTEM,
        max_tokens=150,
    )
    try:
        text = raw.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        return {"intent": "general", "extracted_entity": "", "confidence": 0.5}
