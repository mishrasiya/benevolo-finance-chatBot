# Benevolo Finance

An AI-powered financial research chatbot. Type a question about a stock or trade idea, and it routes your query to the right analysis chain — producing both a structured data card and a written analyst note.

## What it does

Every message is classified by Claude into one of four intents:

| Intent | Trigger | Output |
|---|---|---|
| **Equity Thesis** | "What's the bull/bear case for NVDA?" | Bull/bear/base case JSON + analyst note |
| **Pair Trade** | "Long MSFT short GOOGL" | Long/short legs, spread rationale, entry/exit triggers |
| **Catalyst Forecast** | "What catalysts does TSLA have this quarter?" | Upcoming events by type, probability, and expected impact |
| **General** | Macro questions, anything else | Conversational response with rolling chat history |

The research intents run a multi-step chain: one Claude call generates structured JSON, a second streams a narrative summary. The UI renders both — a formatted data card and the prose note — side by side.

## Stack

- **Backend** — Python 3.12, FastAPI, SQLAlchemy async, PostgreSQL 16
- **Frontend** — React 18, Vite, custom dark terminal theme
- **AI** — Anthropic Claude API (`claude-sonnet-4-6` by default), prompt caching enabled
- **Infra** — Docker Compose for Postgres only; backend and frontend run locally

## Quick start

**1. Start PostgreSQL**
```bash
docker-compose up -d
```

**2. Backend**
```bash
cd backend
cp ../.env.example .env   # fill in ANTHROPIC_API_KEY
pip install -r requirements.txt
uvicorn app.main:app --reload
```
API: http://localhost:8000 · Docs: http://localhost:8000/docs

**3. Frontend**
```bash
cd frontend
npm install
npm run dev
```
UI: http://localhost:5173

## Environment variables

| Variable | Default | Notes |
|---|---|---|
| `ANTHROPIC_API_KEY` | — | **Required** |
| `DATABASE_URL` | `postgresql+asyncpg://benevolo:benevolo@localhost:5432/benevolo_finance` | Must use the asyncpg driver |
| `CLAUDE_MODEL` | `claude-sonnet-4-6` | Any Anthropic model ID |

## Project layout

```
backend/app/
  routers/chat.py           POST /api/chat, GET/DELETE /api/sessions, SSE /api/chat/stream
  services/
    intent_classifier.py    4-way intent classification via Claude
    prompt_chains.py        equity_thesis / pair_trade / catalyst_forecast / general chains
    claude_client.py        AsyncAnthropic wrapper with prompt caching
  models/
    db_models.py            ChatSession, Message, ResearchOutput (SQLAlchemy ORM)
    schemas.py              Pydantic request/response schemas

frontend/src/
  components/
    ChatInterface.jsx        Main chat window + SSE stream handler
    SessionSidebar.jsx       Create, load, and delete sessions
    ResearchCard.jsx         Renders structured JSON cards per intent type
    MessageBubble.jsx        Per-message renderer with markdown support
```

## How the chains work

Each research chain is a two-step pipeline:

1. **Structured step** — Claude returns a typed JSON object (thesis, trade, or catalyst data)
2. **Narrative step** — Claude streams a 2–4 paragraph analyst note based on that JSON

The `/api/chat/stream` endpoint uses Server-Sent Events so the narrative streams token-by-token to the UI while the structured card renders immediately from step 1.
