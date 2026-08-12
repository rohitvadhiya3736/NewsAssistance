"""Pydantic schemas for the AI chat / agent endpoint."""
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ChatRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"


class ChatMessage(BaseModel):
    role: ChatRole
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatMessage] = Field(default_factory=list, description="Prior turns for context")
    ticker_hint: str | None = Field(default=None, description="Optional ticker to bias tool selection")


class ToolCallTrace(BaseModel):
    tool: str
    input: dict[str, Any]
    output_summary: str


class Citation(BaseModel):
    label: str
    url: str | None = None
    source_type: str = Field(description="'news' | 'document' | 'stock_data' | 'model'")


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    tool_calls: list[ToolCallTrace] = Field(default_factory=list)
    generated_at: datetime
    disclaimer: str = (
        "This response may include probabilistic model predictions and is for "
        "informational purposes only — it is not financial advice."
    )
