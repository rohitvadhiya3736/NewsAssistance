"""Ingestion pipeline: pulls news + quotes on a schedule, enriches with
sentiment/NER/embeddings, persists to Postgres, and indexes into ChromaDB."""
