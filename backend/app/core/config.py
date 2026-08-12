"""
Centralized application configuration.

All runtime configuration is sourced from environment variables (via a
`.env` file in development, real env vars in production/Docker) through a
single Pydantic `Settings` object. Nothing sensitive is hardcoded.
"""
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    # --- App ---------------------------------------------------------
    environment: str = "development"
    app_name: str = "Financial AI Assistant"
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    secret_key: str = "change-me"
    backend_cors_origins: list[str] = ["http://localhost:3000"]

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def _split_cors(cls, v):
        if isinstance(v, str) and not v.startswith("["):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    # --- News API keys -------------------------------------------------
    newsapi_key: str | None = None
    gnews_key: str | None = None
    finnhub_key: str | None = None
    marketaux_key: str | None = None
    fmp_key: str | None = None

    # --- Stock API keys ------------------------------------------------
    alphavantage_key: str | None = None
    twelvedata_key: str | None = None
    polygon_key: str | None = None

    # --- LLM / AI --------------------------------------------------------
    # One of: "openai", "anthropic", "ollama". "ollama" runs a local model
    # (via https://ollama.com) — no API key, no billing, no rate limits.
    # It needs the Ollama app/daemon running and a model pulled first
    # (see backend/README.md), but otherwise costs nothing.
    llm_provider: str = "ollama"
    openai_api_key: str | None = None
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    anthropic_api_key: str | None = None
    # Local dev default; docker-compose overrides this to
    # http://host.docker.internal:11434 so the container can reach Ollama
    # running natively on the host Mac (see docker-compose.yml).
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    sentence_transformer_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    finbert_model: str = "ProsusAI/finbert"

    # --- Datastores ----------------------------------------------------
    database_url: str = "postgresql+asyncpg://fin_user:fin_password@localhost:5432/financial_ai"
    redis_url: str = "redis://localhost:6379/0"
    chroma_host: str = "localhost"
    chroma_port: int = 8001
    chroma_persist_dir: str = "./chroma_data"
    chroma_collection: str = "financial_documents"

    # --- Pipeline --------------------------------------------------------
    ingestion_interval_minutes: int = 5
    tracked_tickers: str = "AAPL,MSFT,GOOGL,AMZN,TSLA,NVDA,META"
    news_cache_ttl_seconds: int = 180
    quote_cache_ttl_seconds: int = 30
    fundamentals_cache_ttl_seconds: int = 3600
    # Whether this process should run the in-process APScheduler ingestion
    # job. In docker-compose, the `backend` (API) service sets this to
    # false and a dedicated `scheduler` service (running `app.worker`) sets
    # it implicitly true — keeping request-serving and background ML/IO
    # work in separate, independently-scalable containers.
    enable_scheduler: bool = True

    # --- ML ----------------------------------------------------------
    model_store_dir: str = "./models_store"
    prediction_lookback_days: int = 365

    @property
    def tracked_ticker_list(self) -> list[str]:
        return [t.strip().upper() for t in self.tracked_tickers.split(",") if t.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton — import this everywhere instead of instantiating directly."""
    return Settings()
