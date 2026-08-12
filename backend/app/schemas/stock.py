"""Pydantic schemas for stock quotes, OHLCV bars, technical indicators, fundamentals."""
from datetime import date as date_type
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict


class StockProvider(str, Enum):
    YAHOO = "yahoo"
    ALPHAVANTAGE = "alphavantage"
    FINNHUB = "finnhub"
    TWELVEDATA = "twelvedata"
    POLYGON = "polygon"


class NormalizedQuote(BaseModel):
    model_config = ConfigDict(use_enum_values=True)

    ticker: str
    price: float
    open: float | None = None
    high: float | None = None
    low: float | None = None
    previous_close: float | None = None
    change: float | None = None
    change_percent: float | None = None
    volume: int | None = None
    provider: StockProvider
    fetched_at: datetime


class OHLCVBar(BaseModel):
    trade_date: date_type
    open: float
    high: float
    low: float
    close: float
    volume: int


class OHLCVSeries(BaseModel):
    ticker: str
    provider: StockProvider
    bars: list[OHLCVBar]

    model_config = ConfigDict(use_enum_values=True)


class TechnicalIndicators(BaseModel):
    ticker: str
    as_of: date_type
    rsi_14: float | None = None
    macd: float | None = None
    macd_signal: float | None = None
    macd_hist: float | None = None
    ema_20: float | None = None
    ema_50: float | None = None
    sma_20: float | None = None
    sma_50: float | None = None
    sma_200: float | None = None
    vwap: float | None = None
    bollinger_upper: float | None = None
    bollinger_lower: float | None = None
    bollinger_mid: float | None = None


class CompanyFundamentals(BaseModel):
    ticker: str
    company_name: str | None = None
    sector: str | None = None
    industry: str | None = None
    market_cap: float | None = None
    pe_ratio: float | None = None
    eps: float | None = None
    dividend_yield: float | None = None
    fifty_two_week_high: float | None = None
    fifty_two_week_low: float | None = None
    beta: float | None = None
    description: str | None = None
    provider: StockProvider

    model_config = ConfigDict(use_enum_values=True)


class QuoteResponse(BaseModel):
    quote: NormalizedQuote
    indicators: TechnicalIndicators | None = None
