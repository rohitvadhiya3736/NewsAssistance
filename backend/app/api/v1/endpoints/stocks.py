"""Stock data endpoints: quotes, historical OHLCV, technical indicators, fundamentals."""

import pandas as pd
from fastapi import APIRouter, Depends, Query

from app.core.dependencies import get_stock_aggregator
from app.core.exceptions import NotFoundError
from app.schemas.stock import (
    CompanyFundamentals,
    NormalizedQuote,
    OHLCVSeries,
    QuoteResponse,
    TechnicalIndicators,
)
from app.services.ml.features import latest_indicators_dict
from app.services.stocks.aggregator import StockAggregator

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/{ticker}/quote", response_model=QuoteResponse)
async def get_quote(ticker: str, aggregator: StockAggregator = Depends(get_stock_aggregator)) -> QuoteResponse:
    quote = await aggregator.get_quote(ticker)
    if quote is None:
        raise NotFoundError(f"No quote available for {ticker.upper()}")

    indicators_model = None
    series = await aggregator.get_ohlcv(ticker, outputsize=250)
    if series is not None and len(series.bars) >= 30:
        df = pd.DataFrame([b.model_dump() for b in series.bars])
        df["trade_date"] = pd.to_datetime(df["trade_date"])
        df = df.sort_values("trade_date").set_index("trade_date")
        indicators = latest_indicators_dict(df)
        if indicators:
            indicators_model = TechnicalIndicators(ticker=ticker.upper(), as_of=df.index[-1].date(), **{
                k: v for k, v in indicators.items()
                if k in TechnicalIndicators.model_fields
            })

    return QuoteResponse(quote=quote, indicators=indicators_model)


@router.get("/{ticker}/quote/all-providers", response_model=dict[str, NormalizedQuote])
async def get_quote_all_providers(
    ticker: str, aggregator: StockAggregator = Depends(get_stock_aggregator)
) -> dict[str, NormalizedQuote]:
    return await aggregator.get_quote_all_providers(ticker)


@router.get("/{ticker}/ohlcv", response_model=OHLCVSeries)
async def get_ohlcv(
    ticker: str,
    outputsize: int = Query(default=200, ge=10, le=5000),
    aggregator: StockAggregator = Depends(get_stock_aggregator),
) -> OHLCVSeries:
    series = await aggregator.get_ohlcv(ticker, outputsize=outputsize)
    if series is None:
        raise NotFoundError(f"No historical OHLCV data available for {ticker.upper()}")
    return series


@router.get("/{ticker}/indicators", response_model=TechnicalIndicators)
async def get_indicators(
    ticker: str, aggregator: StockAggregator = Depends(get_stock_aggregator)
) -> TechnicalIndicators:
    series = await aggregator.get_ohlcv(ticker, outputsize=250)
    if series is None or len(series.bars) < 30:
        raise NotFoundError(f"Not enough historical data to compute indicators for {ticker.upper()}")

    df = pd.DataFrame([b.model_dump() for b in series.bars])
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    df = df.sort_values("trade_date").set_index("trade_date")
    indicators = latest_indicators_dict(df)

    return TechnicalIndicators(
        ticker=ticker.upper(),
        as_of=df.index[-1].date(),
        **{k: v for k, v in indicators.items() if k in TechnicalIndicators.model_fields},
    )


@router.get("/{ticker}/fundamentals", response_model=CompanyFundamentals)
async def get_fundamentals(
    ticker: str, aggregator: StockAggregator = Depends(get_stock_aggregator)
) -> CompanyFundamentals:
    fundamentals = await aggregator.get_fundamentals(ticker)
    if fundamentals is None:
        raise NotFoundError(f"No fundamentals data available for {ticker.upper()}")
    return fundamentals
