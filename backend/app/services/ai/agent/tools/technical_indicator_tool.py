"""Agent tool: technical indicators (RSI, MACD, EMA, SMA, VWAP, Bollinger)."""
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from app.services.ml.features import latest_indicators_dict
from app.services.stocks.aggregator import StockAggregator


class TechnicalIndicatorToolInput(BaseModel):
    ticker: str = Field(description="Stock ticker symbol, e.g. AAPL")


def build_technical_indicator_tool(stock_aggregator: StockAggregator) -> StructuredTool:
    async def _run(ticker: str) -> str:
        series = await stock_aggregator.get_ohlcv(ticker, outputsize=250)
        if series is None or len(series.bars) < 30:
            return f"Not enough historical price data to compute indicators for {ticker.upper()}."

        import pandas as pd

        df = pd.DataFrame([b.model_dump() for b in series.bars])
        df["trade_date"] = pd.to_datetime(df["trade_date"])
        df = df.sort_values("trade_date").set_index("trade_date")
        indicators = latest_indicators_dict(df)
        if not indicators:
            return f"Could not compute indicators for {ticker.upper()}."

        return (
            f"{ticker.upper()} technical indicators — "
            f"RSI(14)={indicators.get('rsi_14'):.2f}, "
            f"MACD={indicators.get('macd'):.4f} (signal={indicators.get('macd_signal'):.4f}, "
            f"hist={indicators.get('macd_hist'):.4f}), "
            f"EMA20={indicators.get('ema_20'):.2f}, EMA50={indicators.get('ema_50'):.2f}, "
            f"SMA20={indicators.get('sma_20'):.2f}, SMA50={indicators.get('sma_50'):.2f}, "
            f"VWAP(20d)={indicators.get('vwap'):.2f}, "
            f"Bollinger[{indicators.get('bollinger_lower'):.2f}, {indicators.get('bollinger_mid'):.2f}, "
            f"{indicators.get('bollinger_upper'):.2f}]"
        )

    return StructuredTool.from_function(
        name="get_technical_indicators",
        description=(
            "Compute current technical indicators for a ticker: RSI(14), MACD, EMA20/50, "
            "SMA20/50, 20-day VWAP, and Bollinger Bands. Use this for momentum/trend questions "
            "or as input to a buy/sell discussion (never as investment advice)."
        ),
        coroutine=_run,
        args_schema=TechnicalIndicatorToolInput,
    )
