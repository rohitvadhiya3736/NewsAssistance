FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# System deps: build tools for lightgbm/xgboost/sentence-transformers native
# wheels, plus libgomp for LightGBM's OpenMP runtime.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-fetch the spaCy small English model used for company NER (best-effort;
# NER falls back to gazetteer-only matching if this is skipped/unavailable).
RUN python -m spacy download en_core_web_sm || true

COPY . .

RUN mkdir -p /app/models_store /app/uploaded_documents /data/chroma

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
