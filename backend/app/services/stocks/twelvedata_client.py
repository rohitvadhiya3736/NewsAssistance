"""Client for Twelve Data (https://twelvedata.com/docs)."""
from datetime import datetime, timezone

from app.schemas.stock import CompanyFundamentals, NormalizedQuote, OHLCVBar, OHLCVSeries, StockProvider
from app.services.stocks.base import BaseStockClient
from app.utils.http import get_json

QUOTE_URL = "https://api.twelvedata.com/quote"
TIME_SERIES_URL = "https://api.twelvedata.com/time_series"
PROFILE_URL = "https://api.twelvedata.com/profile"


class TwelveDataClient(BaseStockClient):
    provider = StockProvider.TWELVEDATA
    api_key_field = "twelvedata_key"

    async def get_quote(self, ticker: str) -> NormalizedQuote | None:
        params = {"symbol": ticker.upper(), "apikey": self.api_key}
        data = await get_json(self.provider.value, QUOTE_URL, params=params)
        if not data or data.get("status") == "error" or "close" not in data:
            return None
        price = float(data["close"])
        prev_close = float(data.get("previous_close", price))
        return NormalizedQuote(
            ticker=ticker.upper(),
            price=price,
            open=float(data["open"]) if data.get("open") else None,
            high=float(data["high"]) if data.get("high") else None,
            low=float(data["low"]) if data.get("low") else None,
            previous_close=prev_close,
            change=float(data.get("change", 0)) or None,
            change_percent=float(data.get("percent_change", 0)) or None,
            volume=int(data["volume"]) if data.get("volume") else None,
            provider=self.provider,
            fetched_at=datetime.now(timezone.utc),
        )

    async def get_ohlcv(self, ticker: str, outputsize: int = 200) -> OHLCVSeries | None:
        params = {
            "symbol": ticker.upper(),
            "interval": "1day",
            "outputsize": min(outputsize, 5000),
            "apikey": self.api_key,
        }
        data = await get_json(self.provider.value, TIME_SERIES_URL, params=params)
        values = data.get("values") if data else None
        if not values:
            return None
        bars = [
            OHLCVBar(
                trade_date=datetime.strptime(v["datetime"], "%Y-%m-%d").date(),
                open=float(v["open"]),
                high=float(v["high"]),
                low=float(v["low"]),
                close=float(v["close"]),
                volume=int(float(v.get("volume", 0))),
            )
            for v in reversed(values)
        ][-outputsize:]
        return OHLCVSeries(ticker=ticker.upper(), provider=self.provider, bars=bars)

    async def get_fundamentals(self, ticker: str) -> CompanyFundamentals | None:
        params = {"symbol": ticker.upper(), "apikey": self.api_key}
        data = await get_json(self.provider.value, PROFILE_URL, params=params)
        if not data or "name" not in data:
            return None
        return CompanyFundamentals(
            ticker=ticker.upper(),
            company_name=data.get("name"),
            sector=data.get("sector"),
            industry=data.get("industry"),
            market_cap=None,
            pe_ratio=None,
            eps=None,
            dividend_yield=None,
            fifty_two_week_high=None,
            fifty_two_week_low=None,
            beta=None,
            description=data.get("description"),
            provider=self.provider,
        )
