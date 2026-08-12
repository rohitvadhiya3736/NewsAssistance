"""Client for Alpha Vantage (https://www.alphavantage.co/documentation/)."""
from datetime import datetime, timezone

from app.schemas.stock import CompanyFundamentals, NormalizedQuote, OHLCVBar, OHLCVSeries, StockProvider
from app.services.stocks.base import BaseStockClient
from app.utils.http import get_json

BASE_URL = "https://www.alphavantage.co/query"


class AlphaVantageClient(BaseStockClient):
    provider = StockProvider.ALPHAVANTAGE
    api_key_field = "alphavantage_key"

    async def get_quote(self, ticker: str) -> NormalizedQuote | None:
        params = {"function": "GLOBAL_QUOTE", "symbol": ticker.upper(), "apikey": self.api_key}
        payload = await get_json(self.provider.value, BASE_URL, params=params)
        data = payload.get("Global Quote") or {}
        if not data or "05. price" not in data:
            return None
        price = float(data["05. price"])
        prev_close = float(data.get("08. previous close", price))
        return NormalizedQuote(
            ticker=ticker.upper(),
            price=price,
            open=float(data["02. open"]) if data.get("02. open") else None,
            high=float(data["03. high"]) if data.get("03. high") else None,
            low=float(data["04. low"]) if data.get("04. low") else None,
            previous_close=prev_close,
            change=float(data.get("09. change", 0)) or None,
            change_percent=float(data.get("10. change percent", "0%").rstrip("%")) or None,
            volume=int(data["06. volume"]) if data.get("06. volume") else None,
            provider=self.provider,
            fetched_at=datetime.now(timezone.utc),
        )

    async def get_ohlcv(self, ticker: str, outputsize: int = 200) -> OHLCVSeries | None:
        params = {
            "function": "TIME_SERIES_DAILY",
            "symbol": ticker.upper(),
            "outputsize": "full" if outputsize > 100 else "compact",
            "apikey": self.api_key,
        }
        payload = await get_json(self.provider.value, BASE_URL, params=params)
        series = payload.get("Time Series (Daily)")
        if not series:
            return None
        bars = []
        for date_str, values in sorted(series.items())[-outputsize:]:
            bars.append(
                OHLCVBar(
                    trade_date=datetime.strptime(date_str, "%Y-%m-%d").date(),
                    open=float(values["1. open"]),
                    high=float(values["2. high"]),
                    low=float(values["3. low"]),
                    close=float(values["4. close"]),
                    volume=int(values["5. volume"]),
                )
            )
        return OHLCVSeries(ticker=ticker.upper(), provider=self.provider, bars=bars)

    async def get_fundamentals(self, ticker: str) -> CompanyFundamentals | None:
        params = {"function": "OVERVIEW", "symbol": ticker.upper(), "apikey": self.api_key}
        payload = await get_json(self.provider.value, BASE_URL, params=params)
        if not payload or "Symbol" not in payload:
            return None

        def _f(key):
            val = payload.get(key)
            try:
                return float(val) if val not in (None, "None", "-") else None
            except ValueError:
                return None

        return CompanyFundamentals(
            ticker=ticker.upper(),
            company_name=payload.get("Name"),
            sector=payload.get("Sector"),
            industry=payload.get("Industry"),
            market_cap=_f("MarketCapitalization"),
            pe_ratio=_f("PERatio"),
            eps=_f("EPS"),
            dividend_yield=_f("DividendYield"),
            fifty_two_week_high=_f("52WeekHigh"),
            fifty_two_week_low=_f("52WeekLow"),
            beta=_f("Beta"),
            description=payload.get("Description"),
            provider=self.provider,
        )
