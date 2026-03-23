from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date


class InteractionFields(BaseModel):
    hcp_name: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    interaction_type: Optional[str] = None
    attendees: Optional[List[str]] = Field(default_factory=list)
    topics: Optional[str] = None
    materials: Optional[List[str]] = Field(default_factory=list)
    samples: Optional[List[str]] = Field(default_factory=list)
    sentiment: Optional[str] = None
    outcomes: Optional[str] = None
    followups: Optional[str] = None


class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage] = Field(default_factory=list)
    current_form_state: Optional[InteractionFields] = None
    current_interaction_id: Optional[str] = None


class FollowUpSuggestion(BaseModel):
    action: str
    priority: str  # high | medium | low
    timeframe: str


class ChatResponse(BaseModel):
    tool_used: str
    form_delta: Optional[dict] = None
    assistant_message: str
    suggestions: Optional[List[FollowUpSuggestion]] = None
    interaction_id: Optional[str] = None
    highlighted_fields: Optional[List[str]] = None


class InteractionResponse(BaseModel):
    id: str
    hcp_name: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    interaction_type: Optional[str] = None
    attendees: List[str] = Field(default_factory=list)
    topics: Optional[str] = None
    materials: List[str] = Field(default_factory=list)
    samples: List[str] = Field(default_factory=list)
    sentiment: Optional[str] = None
    outcomes: Optional[str] = None
    followups: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
