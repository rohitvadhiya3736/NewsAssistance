"""Client for Finnhub quotes/candles/fundamentals (https://finnhub.io/docs/api)."""
from datetime import datetime, timedelta, timezone

from app.schemas.stock import CompanyFundamentals, NormalizedQuote, OHLCVBar, OHLCVSeries, StockProvider
from app.services.stocks.base import BaseStockClient
from app.utils.http import get_json

QUOTE_URL = "https://finnhub.io/api/v1/quote"
CANDLE_URL = "https://finnhub.io/api/v1/stock/candle"
PROFILE_URL = "https://finnhub.io/api/v1/stock/profile2"
METRIC_URL = "https://finnhub.io/api/v1/stock/metric"


class FinnhubStockClient(BaseStockClient):
    provider = StockProvider.FINNHUB
    api_key_field = "finnhub_key"

    async def get_quote(self, ticker: str) -> NormalizedQuote | None:
        params = {"symbol": ticker.upper(), "token": self.api_key}
        data = await get_json(self.provider.value, QUOTE_URL, params=params)
        if not data or data.get("c") in (None, 0):
            return None
        price = float(data["c"])
        prev_close = float(data.get("pc", price))
        return NormalizedQuote(
            ticker=ticker.upper(),
            price=price,
            open=data.get("o"),
            high=data.get("h"),
            low=data.get("l"),
            previous_close=prev_close,
            change=data.get("d"),
            change_percent=data.get("dp"),
            volume=None,
            provider=self.provider,
            fetched_at=datetime.now(timezone.utc),
        )

    async def get_ohlcv(self, ticker: str, outputsize: int = 200) -> OHLCVSeries | None:
        to_ts = int(datetime.now(timezone.utc).timestamp())
        from_ts = int((datetime.now(timezone.utc) - timedelta(days=outputsize * 2)).timestamp())
        params = {
            "symbol": ticker.upper(),
            "resolution": "D",
            "from": from_ts,
            "to": to_ts,
            "token": self.api_key,
        }
        data = await get_json(self.provider.value, CANDLE_URL, params=params)
        if not data or data.get("s") != "ok":
            return None
        bars = [
            OHLCVBar(
                trade_date=datetime.fromtimestamp(t, tz=timezone.utc).date(),
                open=o,
                high=h,
                low=lo,
                close=c,
                volume=int(v),
            )
            for t, o, h, lo, c, v in zip(
                data["t"], data["o"], data["h"], data["l"], data["c"], data["v"], strict=True
            )
        ][-outputsize:]
        return OHLCVSeries(ticker=ticker.upper(), provider=self.provider, bars=bars)

    async def get_fundamentals(self, ticker: str) -> CompanyFundamentals | None:
        profile_params = {"symbol": ticker.upper(), "token": self.api_key}
        profile = await get_json(self.provider.value, PROFILE_URL, params=profile_params)
        if not profile:
            return None
        metric_payload = await get_json(
            self.provider.value, METRIC_URL, params={**profile_params, "metric": "all"}
        )
        metrics = (metric_payload or {}).get("metric", {})
        return CompanyFundamentals(
            ticker=ticker.upper(),
            company_name=profile.get("name"),
            sector=profile.get("finnhubIndustry"),
            industry=profile.get("finnhubIndustry"),
            market_cap=profile.get("marketCapitalization"),
            pe_ratio=metrics.get("peNormalizedAnnual"),
            eps=metrics.get("epsNormalizedAnnual"),
            dividend_yield=metrics.get("dividendYieldIndicatedAnnual"),
            fifty_two_week_high=metrics.get("52WeekHigh"),
            fifty_two_week_low=metrics.get("52WeekLow"),
            beta=metrics.get("beta"),
            description=None,
            provider=self.provider,
        )
