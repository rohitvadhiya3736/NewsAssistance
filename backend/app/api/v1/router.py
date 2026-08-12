"""Aggregates all v1 endpoint routers into a single APIRouter."""
from fastapi import APIRouter

from app.api.v1.endpoints import chat, documents, health, news, predictions, sentiment, stocks

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(news.router)
api_router.include_router(stocks.router)
api_router.include_router(sentiment.router)
api_router.include_router(predictions.router)
api_router.include_router(chat.router)
api_router.include_router(documents.router)
