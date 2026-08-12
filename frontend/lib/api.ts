// Thin fetch wrapper around the FastAPI backend. Centralizing this here
// means every component gets consistent error handling and base-URL
// resolution instead of re-implementing fetch() everywhere.
import type {
  ChatMessage,
  ChatResponse,
  CompanyFundamentals,
  DocumentOut,
  DocumentUploadResponse,
  NewsListResponse,
  OHLCVSeries,
  PredictionResponse,
  QuoteResponse,
  TechnicalIndicators,
  TickerSentimentSummary,
} from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    cache: "no-store",
  });
  if (!res.ok) {
    let message = res.statusText;
    try {
      const body = await res.json();
      message = body.message || message;
    } catch {
      // ignore body parse failure
    }
    throw new ApiError(message, res.status);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getQuote: (ticker: string) => request<QuoteResponse>(`/stocks/${ticker}/quote`),
  getOhlcv: (ticker: string, outputsize = 200) =>
    request<OHLCVSeries>(`/stocks/${ticker}/ohlcv?outputsize=${outputsize}`),
  getIndicators: (ticker: string) => request<TechnicalIndicators>(`/stocks/${ticker}/indicators`),
  getFundamentals: (ticker: string) => request<CompanyFundamentals>(`/stocks/${ticker}/fundamentals`),

  getNews: (params: { ticker?: string; query?: string; limit?: number } = {}) => {
    const qs = new URLSearchParams();
    if (params.ticker) qs.set("ticker", params.ticker);
    if (params.query) qs.set("query", params.query);
    qs.set("limit", String(params.limit ?? 15));
    return request<NewsListResponse>(`/news?${qs.toString()}`);
  },
  getLiveNews: (params: { ticker?: string; query?: string; limit?: number } = {}) => {
    const qs = new URLSearchParams();
    if (params.ticker) qs.set("ticker", params.ticker);
    if (params.query) qs.set("query", params.query);
    qs.set("limit", String(params.limit ?? 15));
    return request<NewsListResponse>(`/news/live?${qs.toString()}`);
  },

  getSentiment: (ticker: string) => request<TickerSentimentSummary>(`/sentiment/${ticker}`),

  getPrediction: (ticker: string) => request<PredictionResponse>(`/predictions/${ticker}`),

  sendChatMessage: (message: string, history: ChatMessage[], tickerHint?: string) =>
    request<ChatResponse>(`/chat`, {
      method: "POST",
      body: JSON.stringify({ message, history, ticker_hint: tickerHint }),
    }),

  listDocuments: (ticker?: string) => {
    const qs = ticker ? `?ticker=${ticker}` : "";
    return request<DocumentOut[]>(`/documents${qs}`);
  },
  uploadDocument: async (file: File, ticker: string, docType: string): Promise<DocumentUploadResponse> => {
    const form = new FormData();
    form.append("file", file);
    if (ticker) form.append("ticker", ticker);
    form.append("doc_type", docType);
    const res = await fetch(`${API_BASE_URL}/documents/upload`, { method: "POST", body: form });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new ApiError(body.message || res.statusText, res.status);
    }
    return res.json();
  },
};
