"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { useApiResource } from "@/lib/useApiResource";
import { TickerSelector } from "@/components/TickerSelector";
import { Panel, ErrorNote, LoadingNote } from "@/components/Panel";
import { StockPriceCard } from "@/components/StockPriceCard";
import { CandlestickChart } from "@/components/CandlestickChart";
import { TechnicalIndicatorsPanel } from "@/components/TechnicalIndicatorsPanel";
import { NewsFeed } from "@/components/NewsFeed";
import { SentimentGauge } from "@/components/SentimentGauge";
import { PredictionCard } from "@/components/PredictionCard";

export default function DashboardPage() {
  const [ticker, setTicker] = useState("AAPL");

  const quoteState = useApiResource(() => api.getQuote(ticker), [ticker]);
  const ohlcvState = useApiResource(() => api.getOhlcv(ticker, 180), [ticker]);
  const newsState = useApiResource(async () => {
    // Prefer the enriched/stored feed; fall back to a live pull if the
    // ingestion pipeline hasn't seen this ticker yet.
    const stored = await api.getNews({ ticker, limit: 15 });
    if (stored.count > 0) return stored;
    return api.getLiveNews({ ticker, limit: 15 });
  }, [ticker]);
  const sentimentState = useApiResource(() => api.getSentiment(ticker), [ticker]);
  const predictionState = useApiResource(() => api.getPrediction(ticker), [ticker]);
  const fundamentalsState = useApiResource(() => api.getFundamentals(ticker), [ticker]);

  return (
    <div className="flex flex-col gap-4">
      <TickerSelector ticker={ticker} onChange={setTicker} />

      <Panel>
        {quoteState.loading && <LoadingNote label="Loading quote…" />}
        {quoteState.error && <ErrorNote message={quoteState.error} />}
        {quoteState.data && <StockPriceCard quote={quoteState.data.quote} />}
      </Panel>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="flex flex-col gap-4 lg:col-span-2">
          <Panel title="Price Chart">
            {ohlcvState.loading && <LoadingNote label="Loading chart…" />}
            {ohlcvState.error && <ErrorNote message={ohlcvState.error} />}
            {ohlcvState.data && <CandlestickChart bars={ohlcvState.data.bars} />}
          </Panel>

          <Panel title="Technical Indicators">
            {quoteState.data?.indicators ? (
              <TechnicalIndicatorsPanel indicators={quoteState.data.indicators} />
            ) : quoteState.loading ? (
              <LoadingNote label="Computing indicators…" />
            ) : (
              <p className="text-sm text-muted">Not enough history to compute indicators yet.</p>
            )}
          </Panel>

          <Panel title="Latest News">
            {newsState.loading && <LoadingNote label="Loading news…" />}
            {newsState.error && <ErrorNote message={newsState.error} />}
            {newsState.data && <NewsFeed articles={newsState.data.articles} />}
          </Panel>
        </div>

        <div className="flex flex-col gap-4">
          <Panel title="Sentiment (recent news)">
            {sentimentState.loading && <LoadingNote label="Loading sentiment…" />}
            {sentimentState.error && (
              <p className="text-sm text-muted">
                No sentiment snapshot yet — the ingestion pipeline runs every few minutes.
              </p>
            )}
            {sentimentState.data && <SentimentGauge sentiment={sentimentState.data} />}
          </Panel>

          <Panel title="Next-Session Prediction">
            {predictionState.loading && <LoadingNote label="Running model…" />}
            {predictionState.error && <ErrorNote message={predictionState.error} />}
            {predictionState.data && <PredictionCard prediction={predictionState.data} />}
          </Panel>

          <Panel title="Fundamentals">
            {fundamentalsState.loading && <LoadingNote label="Loading fundamentals…" />}
            {fundamentalsState.error && <ErrorNote message={fundamentalsState.error} />}
            {fundamentalsState.data && (
              <dl className="grid grid-cols-2 gap-y-2 text-xs">
                <dt className="text-muted">Company</dt>
                <dd className="text-right text-gray-200">{fundamentalsState.data.company_name ?? "—"}</dd>
                <dt className="text-muted">Sector</dt>
                <dd className="text-right text-gray-200">{fundamentalsState.data.sector ?? "—"}</dd>
                <dt className="text-muted">Market Cap</dt>
                <dd className="text-right text-gray-200">
                  {fundamentalsState.data.market_cap
                    ? `$${(fundamentalsState.data.market_cap / 1e9).toFixed(1)}B`
                    : "—"}
                </dd>
                <dt className="text-muted">P/E</dt>
                <dd className="text-right text-gray-200">{fundamentalsState.data.pe_ratio?.toFixed(1) ?? "—"}</dd>
                <dt className="text-muted">EPS</dt>
                <dd className="text-right text-gray-200">{fundamentalsState.data.eps?.toFixed(2) ?? "—"}</dd>
                <dt className="text-muted">Beta</dt>
                <dd className="text-right text-gray-200">{fundamentalsState.data.beta?.toFixed(2) ?? "—"}</dd>
                <dt className="text-muted">52w High</dt>
                <dd className="text-right text-gray-200">
                  {fundamentalsState.data.fifty_two_week_high?.toFixed(2) ?? "—"}
                </dd>
                <dt className="text-muted">52w Low</dt>
                <dd className="text-right text-gray-200">
                  {fundamentalsState.data.fifty_two_week_low?.toFixed(2) ?? "—"}
                </dd>
              </dl>
            )}
          </Panel>
        </div>
      </div>
    </div>
  );
}
