from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime
from uuid import UUID
from enum import Enum


class IntentType(str, Enum):
    EQUITY_THESIS = "equity_thesis"
    PAIR_TRADE = "pair_trade"
    CATALYST_FORECAST = "catalyst_forecast"
    GENERAL = "general"


class ChatRequest(BaseModel):
    session_id: Optional[UUID] = None
    message: str


class MessageResponse(BaseModel):
    id: UUID
    role: str
    content: str
    intent: Optional[str] = None
    created_at: datetime
    research_output: Optional[Any] = None

    class Config:
        from_attributes = True


class SessionResponse(BaseModel):
    id: UUID
    title: Optional[str] = None
    created_at: datetime
    messages: List[MessageResponse] = []

    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    session_id: UUID
    message: MessageResponse
    research_output: Optional[Any] = None
