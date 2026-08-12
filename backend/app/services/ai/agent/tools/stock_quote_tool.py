"""Agent tool: live stock quote."""
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from app.services.stocks.aggregator import StockAggregator


class StockQuoteToolInput(BaseModel):
    ticker: str = Field(description="Stock ticker symbol, e.g. AAPL")


def build_stock_quote_tool(stock_aggregator: StockAggregator) -> StructuredTool:
    async def _run(ticker: str) -> str:
        quote = await stock_aggregator.get_quote(ticker)
        if quote is None:
            return f"Could not retrieve a live quote for {ticker.upper()}."
        return (
            f"{quote.ticker}: price=${quote.price:.2f}, change={quote.change or 0:+.2f} "
            f"({quote.change_percent or 0:+.2f}%), open={quote.open}, high={quote.high}, "
            f"low={quote.low}, prev_close={quote.previous_close}, volume={quote.volume}, "
            f"source={quote.provider}, as_of={quote.fetched_at.isoformat()}"
        )

    return StructuredTool.from_function(
        name="get_stock_quote",
        description="Get the current/latest price quote for a stock ticker (price, change, volume, day range).",
        coroutine=_run,
        args_schema=StockQuoteToolInput,
    )
