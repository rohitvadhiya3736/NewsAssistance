"use client";

import { ArrowDown, ArrowUp } from "lucide-react";
import type { NormalizedQuote } from "@/lib/types";

export function StockPriceCard({ quote }: { quote: NormalizedQuote }) {
  const isUp = (quote.change ?? 0) >= 0;
  return (
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div>
        <div className="flex items-baseline gap-3">
          <span className="text-3xl font-bold text-white">{quote.ticker}</span>
          <span className="text-3xl font-semibold text-white">${quote.price.toFixed(2)}</span>
        </div>
        <div
          className={`mt-1 flex items-center gap-1 text-sm font-medium ${
            isUp ? "text-bullish" : "text-bearish"
          }`}
        >
          {isUp ? <ArrowUp size={14} /> : <ArrowDown size={14} />}
          {quote.change?.toFixed(2) ?? "0.00"} ({quote.change_percent?.toFixed(2) ?? "0.00"}%)
        </div>
      </div>
      <dl className="grid grid-cols-2 gap-x-6 gap-y-1 text-xs text-muted sm:grid-cols-4">
        <div>
          <dt>Open</dt>
          <dd className="text-gray-200">{quote.open?.toFixed(2) ?? "—"}</dd>
        </div>
        <div>
          <dt>High</dt>
          <dd className="text-gray-200">{quote.high?.toFixed(2) ?? "—"}</dd>
        </div>
        <div>
          <dt>Low</dt>
          <dd className="text-gray-200">{quote.low?.toFixed(2) ?? "—"}</dd>
        </div>
        <div>
          <dt>Prev Close</dt>
          <dd className="text-gray-200">{quote.previous_close?.toFixed(2) ?? "—"}</dd>
        </div>
        <div>
          <dt>Volume</dt>
          <dd className="text-gray-200">{quote.volume ? quote.volume.toLocaleString() : "—"}</dd>
        </div>
        <div>
          <dt>Source</dt>
          <dd className="text-gray-200">{quote.provider}</dd>
        </div>
        <div className="col-span-2">
          <dt>As of</dt>
          <dd className="text-gray-200">{new Date(quote.fetched_at).toLocaleString()}</dd>
        </div>
      </dl>
    </div>
  );
}
