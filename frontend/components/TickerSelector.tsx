"use client";

import { useState } from "react";
import { Search } from "lucide-react";

const QUICK_PICKS = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "NVDA", "META"];

export function TickerSelector({
  ticker,
  onChange,
}: {
  ticker: string;
  onChange: (ticker: string) => void;
}) {
  const [draft, setDraft] = useState(ticker);

  const submit = (value: string) => {
    const clean = value.trim().toUpperCase();
    if (clean) onChange(clean);
  };

  return (
    <div className="flex flex-wrap items-center gap-2">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit(draft);
        }}
        className="flex items-center gap-2 rounded-md border border-panelBorder bg-panel px-3 py-1.5"
      >
        <Search size={16} className="text-muted" />
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder="Ticker (e.g. AAPL)"
          className="w-32 bg-transparent text-sm text-white outline-none placeholder:text-muted"
        />
      </form>
      <div className="flex flex-wrap gap-1.5">
        {QUICK_PICKS.map((t) => (
          <button
            key={t}
            onClick={() => {
              setDraft(t);
              submit(t);
            }}
            className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
              t === ticker ? "bg-accent text-white" : "bg-panel text-muted hover:text-white"
            }`}
          >
            {t}
          </button>
        ))}
      </div>
    </div>
  );
}
