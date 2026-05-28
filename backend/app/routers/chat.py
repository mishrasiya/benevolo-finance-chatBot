import json as _json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.database import get_db
from app.models.db_models import ChatSession, Message, ResearchOutput
from app.models.schemas import ChatRequest, ChatResponse, MessageResponse, SessionResponse
from app.services.intent_classifier import classify_intent
from app.services.prompt_chains import (
    generate_equity_thesis,
    generate_pair_trade,
    generate_catalyst_forecast,
    generate_general_response,
    prepare_equity_thesis,
    stream_equity_narrative,
    prepare_pair_trade,
    stream_pair_narrative,
    prepare_catalyst_forecast,
    stream_catalyst_narrative,
    stream_general,
)

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, db: AsyncSession = Depends(get_db)):
    # Resolve or create session
    if request.session_id:
        result = await db.execute(select(ChatSession).where(ChatSession.id == request.session_id))
        session = result.scalar_one_or_none()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
    else:
        title = request.message[:60] + ("…" if len(request.message) > 60 else "")
        session = ChatSession(title=title)
        db.add(session)
        await db.flush()

    # Persist user message
    user_msg = Message(session_id=session.id, role="user", content=request.message)
    db.add(user_msg)
    await db.flush()

    # Build recent history for context (exclude the message just saved)
    history_result = await db.execute(
        select(Message)
        .where(Message.session_id == session.id, Message.id != user_msg.id)
        .order_by(Message.created_at)
        .limit(20)
    )
    history = [{"role": m.role, "content": m.content} for m in history_result.scalars().all()]

    # Classify intent
    intent_data = await classify_intent(request.message)
    intent: str = intent_data.get("intent", "general")
    entity: str = intent_data.get("extracted_entity", "")

    # Route to the appropriate prompt chain
    structured_data = None
    output_type: str | None = None

    if intent == "equity_thesis":
        narrative, structured_data = await generate_equity_thesis(request.message, entity, history)
        output_type = "equity_thesis"
    elif intent == "pair_trade":
        narrative, structured_data = await generate_pair_trade(request.message, entity, history)
        output_type = "pair_trade"
    elif intent == "catalyst_forecast":
        narrative, structured_data = await generate_catalyst_forecast(request.message, entity, history)
        output_type = "catalyst_forecast"
    else:
        narrative = await generate_general_response(request.message, history)

    # Persist assistant message
    assistant_msg = Message(
        session_id=session.id,
        role="assistant",
        content=narrative,
        intent=intent,
    )
    db.add(assistant_msg)
    await db.flush()

    # Persist structured output if produced
    if structured_data and output_type:
        research = ResearchOutput(
            session_id=session.id,
            message_id=assistant_msg.id,
            output_type=output_type,
            structured_data=structured_data,
        )
        db.add(research)
        await db.flush()

    await db.commit()

    return ChatResponse(
        session_id=session.id,
        message=MessageResponse(
            id=assistant_msg.id,
            role=assistant_msg.role,
            content=assistant_msg.content,
            intent=assistant_msg.intent,
            created_at=assistant_msg.created_at,
        ),
        research_output=structured_data,
    )


@router.get("/sessions", response_model=list[SessionResponse])
async def list_sessions(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ChatSession).order_by(desc(ChatSession.updated_at)).limit(30)
    )
    sessions = result.scalars().all()
    return [SessionResponse(id=s.id, title=s.title, created_at=s.created_at) for s in sessions]


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ChatSession).where(ChatSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    msgs_result = await db.execute(
        select(Message).where(Message.session_id == session_id).order_by(Message.created_at)
    )
    messages = msgs_result.scalars().all()

    msg_list = []
    for msg in messages:
        ro_result = await db.execute(
            select(ResearchOutput).where(ResearchOutput.message_id == msg.id)
        )
        ro = ro_result.scalar_one_or_none()
        msg_list.append(
            MessageResponse(
                id=msg.id,
                role=msg.role,
                content=msg.content,
                intent=msg.intent,
                created_at=msg.created_at,
                research_output=ro.structured_data if ro else None,
            )
        )

    return SessionResponse(id=session.id, title=session.title, created_at=session.created_at, messages=msg_list)


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ChatSession).where(ChatSession.id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    await db.delete(session)
    await db.commit()
    return {"message": "Session deleted"}


# ── SSE streaming endpoint ──────────────────────────────────────────────────
# Event types:
#   {"type": "structured", "data": {...}, "output_type": "equity_thesis|..."}
#   {"type": "token",      "content": "..."}
#   {"type": "done",       "session_id": "...", "message_id": "...", "intent": "..."}
#   {"type": "error",      "message": "..."}

@router.post("/chat/stream")
async def chat_stream(request: ChatRequest, db: AsyncSession = Depends(get_db)):
    async def generate():
        try:
            # Resolve or create session
            if request.session_id:
                result = await db.execute(
                    select(ChatSession).where(ChatSession.id == request.session_id)
                )
                session = result.scalar_one_or_none()
                if not session:
                    yield f"data: {_json.dumps({'type': 'error', 'message': 'Session not found'})}\n\n"
                    return
            else:
                title = request.message[:60] + ("…" if len(request.message) > 60 else "")
                session = ChatSession(title=title)
                db.add(session)
                await db.flush()

            # Persist user message
            user_msg = Message(session_id=session.id, role="user", content=request.message)
            db.add(user_msg)
            await db.flush()

            # Rolling history
            history_result = await db.execute(
                select(Message)
                .where(Message.session_id == session.id, Message.id != user_msg.id)
                .order_by(Message.created_at)
                .limit(20)
            )
            history = [
                {"role": m.role, "content": m.content}
                for m in history_result.scalars().all()
            ]

            # Classify intent
            intent_data = await classify_intent(request.message)
            intent: str = intent_data.get("intent", "general")
            entity: str = intent_data.get("extracted_entity", "")

            # Run structured steps and pick the narrative stream generator
            structured_data = None
            output_type: str | None = None

            if intent == "equity_thesis":
                structured_data = await prepare_equity_thesis(request.message, entity)
                output_type = "equity_thesis"
                yield f"data: {_json.dumps({'type': 'structured', 'data': structured_data, 'output_type': output_type})}\n\n"
                stream_gen = stream_equity_narrative(structured_data)

            elif intent == "pair_trade":
                structured_data = await prepare_pair_trade(request.message, entity)
                output_type = "pair_trade"
                yield f"data: {_json.dumps({'type': 'structured', 'data': structured_data, 'output_type': output_type})}\n\n"
                stream_gen = stream_pair_narrative(structured_data)

            elif intent == "catalyst_forecast":
                structured_data = await prepare_catalyst_forecast(request.message, entity)
                output_type = "catalyst_forecast"
                yield f"data: {_json.dumps({'type': 'structured', 'data': structured_data, 'output_type': output_type})}\n\n"
                stream_gen = stream_catalyst_narrative(structured_data)

            else:
                stream_gen = stream_general(request.message, history)

            # Stream the narrative tokens
            full_narrative = ""
            async for chunk in stream_gen:
                full_narrative += chunk
                yield f"data: {_json.dumps({'type': 'token', 'content': chunk})}\n\n"

            # Persist assistant message + optional research output
            assistant_msg = Message(
                session_id=session.id,
                role="assistant",
                content=full_narrative,
                intent=intent,
            )
            db.add(assistant_msg)
            await db.flush()

            if structured_data and output_type:
                research = ResearchOutput(
                    session_id=session.id,
                    message_id=assistant_msg.id,
                    output_type=output_type,
                    structured_data=structured_data,
                )
                db.add(research)
                await db.flush()

            await db.commit()

            yield f"data: {_json.dumps({'type': 'done', 'session_id': str(session.id), 'message_id': str(assistant_msg.id), 'intent': intent})}\n\n"

        except Exception as exc:
            yield f"data: {_json.dumps({'type': 'error', 'message': str(exc)})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
