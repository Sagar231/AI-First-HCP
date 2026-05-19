"""Pydantic request/response schemas."""
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


# ---------- Form state ----------

class InteractionForm(BaseModel):
    """Mirrors the React/Redux form state. All fields optional so partial patches are valid."""

    hcp_name: Optional[str] = None
    interaction_type: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    attendees: Optional[list[str]] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[list[str]] = None
    samples_distributed: Optional[list[str]] = None
    sentiment: Optional[Literal["Positive", "Neutral", "Negative"]] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    ai_suggested_follow_ups: Optional[list[str]] = None


# ---------- Chat ----------

class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system", "tool"]
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    current_form_state: InteractionForm = Field(default_factory=InteractionForm)


class ToolCallRecord(BaseModel):
    name: str
    args: dict[str, Any]
    result: Any


class ChatResponse(BaseModel):
    assistant_message: str
    form_patch: dict[str, Any] = Field(default_factory=dict)
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)


# ---------- Interactions CRUD ----------

class InteractionCreate(InteractionForm):
    pass


class InteractionOut(InteractionForm):
    id: int

    class Config:
        from_attributes = True


# ---------- HCP / Material ----------

class HCPOut(BaseModel):
    id: int
    name: str
    specialty: Optional[str] = None
    institution: Optional[str] = None

    class Config:
        from_attributes = True


class MaterialOut(BaseModel):
    id: int
    name: str
    kind: str
    product: Optional[str] = None

    class Config:
        from_attributes = True
