// TypeScript mirrors of the backend's Pydantic response schemas
// (see backend/app/schemas/*.py). Kept in sync by hand — if you add a field
// on the backend, add it here too.

export type SentimentLabel = "positive" | "negative" | "neutral";

export interface Article {
  id: number;
  title: string;
  description: string | null;
  content: string | null;
  url: string;
  image_url: string | null;
  source_name: string;
  provider: string;
  published_at: string;
  tickers: string[];
  companies: string[];
  sentiment_label: SentimentLabel | null;
  sentiment_score: number | null;
}

export interface NewsListResponse {
  count: number;
  articles: Article[];
}

export interface NormalizedQuote {
  ticker: string;
  price: number;
  open: number | null;
  high: number | null;
  low: number | null;
  previous_close: number | null;
  change: number | null;
  change_percent: number | null;
  volume: number | null;
  provider: string;
  fetched_at: string;
}

export interface TechnicalIndicators {
  ticker: string;
  as_of: string;
  rsi_14: number | null;
  macd: number | null;
  macd_signal: number | null;
  macd_hist: number | null;
  ema_20: number | null;
  ema_50: number | null;
  sma_20: number | null;
  sma_50: number | null;
  sma_200: number | null;
  vwap: number | null;
  bollinger_upper: number | null;
  bollinger_lower: number | null;
  bollinger_mid: number | null;
}

export interface QuoteResponse {
  quote: NormalizedQuote;
  indicators: TechnicalIndicators | null;
}

export interface OHLCVBar {
  trade_date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface OHLCVSeries {
  ticker: string;
  provider: string;
  bars: OHLCVBar[];
}

export interface CompanyFundamentals {
  ticker: string;
  company_name: string | null;
  sector: string | null;
  industry: string | null;
  market_cap: number | null;
  pe_ratio: number | null;
  eps: number | null;
  dividend_yield: number | null;
  fifty_two_week_high: number | null;
  fifty_two_week_low: number | null;
  beta: number | null;
  description: string | null;
  provider: string;
}

export interface TickerSentimentSummary {
  ticker: string;
  window_start: string;
  window_end: string;
  avg_sentiment_score: number;
  positive_count: number;
  negative_count: number;
  neutral_count: number;
  article_count: number;
  label: SentimentLabel;
}

export type Direction = "up" | "down";

export interface PredictionResponse {
  ticker: string;
  prediction_date: string;
  direction: Direction;
  confidence: number;
  probability_up: number;
  probability_down: number;
  model_version: string;
  feature_snapshot: Record<string, number>;
  generated_at: string;
  disclaimer: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface Citation {
  label: string;
  url: string | null;
  source_type: string;
}

export interface ToolCallTrace {
  tool: string;
  input: Record<string, unknown>;
  output_summary: string;
}

export interface ChatResponse {
  answer: string;
  citations: Citation[];
  tool_calls: ToolCallTrace[];
  generated_at: string;
  disclaimer: string;
}

export interface DocumentOut {
  id: number;
  filename: string;
  ticker: string | null;
  doc_type: string;
  status: "pending" | "processing" | "indexed" | "failed";
  chunk_count: number;
  uploaded_at: string;
  indexed_at: string | null;
}

export interface DocumentUploadResponse {
  id: number;
  filename: string;
  ticker: string | null;
  doc_type: string;
  status: string;
  message: string;
}
