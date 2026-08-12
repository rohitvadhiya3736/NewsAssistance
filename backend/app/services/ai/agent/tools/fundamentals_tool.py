"""Agent tool: company fundamentals."""
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from app.services.stocks.aggregator import StockAggregator


class FundamentalsToolInput(BaseModel):
    ticker: str = Field(description="Stock ticker symbol, e.g. AAPL")


def build_fundamentals_tool(stock_aggregator: StockAggregator) -> StructuredTool:
    async def _run(ticker: str) -> str:
        fundamentals = await stock_aggregator.get_fundamentals(ticker)
        if fundamentals is None:
            return f"Could not retrieve fundamentals for {ticker.upper()}."
        return (
            f"{fundamentals.ticker} ({fundamentals.company_name}) — sector={fundamentals.sector}, "
            f"industry={fundamentals.industry}, market_cap={fundamentals.market_cap}, "
            f"PE={fundamentals.pe_ratio}, EPS={fundamentals.eps}, "
            f"dividend_yield={fundamentals.dividend_yield}, beta={fundamentals.beta}, "
            f"52w_high={fundamentals.fifty_two_week_high}, 52w_low={fundamentals.fifty_two_week_low}"
        )

    return StructuredTool.from_function(
        name="get_company_fundamentals",
        description="Get company fundamentals for a ticker: sector, industry, market cap, P/E, EPS, dividend yield, beta, 52-week range.",
        coroutine=_run,
        args_schema=FundamentalsToolInput,
    )
