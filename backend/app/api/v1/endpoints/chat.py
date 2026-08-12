"""Conversational endpoint backed by the LangChain financial agent."""
from fastapi import APIRouter, Depends

from app.core.dependencies import get_financial_agent
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.ai.agent.agent import FinancialAgent

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(payload: ChatRequest, agent: FinancialAgent = Depends(get_financial_agent)) -> ChatResponse:
    result = await agent.chat(payload.message, history=payload.history)
    return ChatResponse(
        answer=result["answer"],
        citations=result["citations"],
        tool_calls=result["tool_calls"],
        generated_at=result["generated_at"],
    )
