"""Client for Yahoo Finance via `yfinance`. No API key required.

`yfinance` is synchronous under the hood (it scrapes/queries Yahoo's
undocumented endpoints), so calls are offloaded to a thread pool with
`asyncio.to_thread` to keep the event loop unblocked.
"""
import asyncio
from datetime import datetime, timezone

import yfinance as yf

from app.core.logging import get_logger
from app.schemas.stock import CompanyFundamentals, NormalizedQuote, OHLCVBar, OHLCVSeries, StockProvider
from app.services.stocks.base import BaseStockClient

logger = get_logger(__name__)


class YahooFinanceClient(BaseStockClient):
    provider = StockProvider.YAHOO
    requires_key = False

    async def get_quote(self, ticker: str) -> NormalizedQuote | None:
        return await asyncio.to_thread(self._get_quote_sync, ticker)

    def _get_quote_sync(self, ticker: str) -> NormalizedQuote | None:
        tk = yf.Ticker(ticker)
        info = tk.fast_info
        if not info or info.get("lastPrice") is None:
            return None
        price = float(info["lastPrice"])
        prev_close = float(info.get("previousClose") or price)
        change = price - prev_close
        change_pct = (change / prev_close * 100) if prev_close else None
        return NormalizedQuote(
            ticker=ticker.upper(),
            price=price,
            open=float(info.get("open")) if info.get("open") else None,
            high=float(info.get("dayHigh")) if info.get("dayHigh") else None,
            low=float(info.get("dayLow")) if info.get("dayLow") else None,
            previous_close=prev_close,
            change=change,
            change_percent=change_pct,
            volume=int(info.get("lastVolume")) if info.get("lastVolume") else None,
            provider=self.provider,
            fetched_at=datetime.now(timezone.utc),
        )

    async def get_ohlcv(self, ticker: str, outputsize: int = 200) -> OHLCVSeries | None:
        return await asyncio.to_thread(self._get_ohlcv_sync, ticker, outputsize)

    def _get_ohlcv_sync(self, ticker: str, outputsize: int) -> OHLCVSeries | None:
        tk = yf.Ticker(ticker)
        hist = tk.history(period=f"{max(outputsize, 60)}d", interval="1d", auto_adjust=True)
        if hist.empty:
            return None
        bars = [
            OHLCVBar(
                trade_date=idx.date(),
                open=float(row["Open"]),
                high=float(row["High"]),
                low=float(row["Low"]),
                close=float(row["Close"]),
                volume=int(row["Volume"]),
            )
            for idx, row in hist.tail(outputsize).iterrows()
        ]
        return OHLCVSeries(ticker=ticker.upper(), provider=self.provider, bars=bars)

    async def get_fundamentals(self, ticker: str) -> CompanyFundamentals | None:
        return await asyncio.to_thread(self._get_fundamentals_sync, ticker)

    def _get_fundamentals_sync(self, ticker: str) -> CompanyFundamentals | None:
        tk = yf.Ticker(ticker)
        info = tk.info or {}
        if not info:
            return None
        return CompanyFundamentals(
            ticker=ticker.upper(),
            company_name=info.get("longName") or info.get("shortName"),
            sector=info.get("sector"),
            industry=info.get("industry"),
            market_cap=info.get("marketCap"),
            pe_ratio=info.get("trailingPE"),
            eps=info.get("trailingEps"),
            dividend_yield=info.get("dividendYield"),
            fifty_two_week_high=info.get("fiftyTwoWeekHigh"),
            fifty_two_week_low=info.get("fiftyTwoWeekLow"),
            beta=info.get("beta"),
            description=info.get("longBusinessSummary"),
            provider=self.provider,
        )
