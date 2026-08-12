"""
Financial sentiment analysis using FinBERT (ProsusAI/finbert), a BERT model
fine-tuned specifically on financial text — general-purpose sentiment models
misread financial language ("shares plunged" reads as merely negative, not
catastrophic; "beat estimates" is strongly positive even without emotive
words), so a domain-tuned model materially improves signal quality here.

The HF pipeline is CPU/GPU-bound sync code; it is lazy-loaded once (module
level `lru_cache`d singleton via the service instance) and inference calls
are offloaded to a thread pool so they don't block the FastAPI event loop.
"""
import asyncio

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.news import SentimentLabel
from app.schemas.sentiment import SentimentResult

logger = get_logger(__name__)
settings = get_settings()

_LABEL_MAP = {
    "positive": SentimentLabel.POSITIVE,
    "negative": SentimentLabel.NEGATIVE,
    "neutral": SentimentLabel.NEUTRAL,
}


class SentimentAnalyzer:
    """Wraps a HuggingFace FinBERT text-classification pipeline.

    Falls back to a lightweight lexicon-based heuristic if `transformers`
    or the model weights aren't available (e.g. offline dev environment),
    so the rest of the system keeps functioning end-to-end.
    """

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.finbert_model
        self._pipeline = None
        self._load_failed = False

    def _lazy_load(self):
        if self._pipeline is not None or self._load_failed:
            return
        try:
            from transformers import (
                AutoModelForSequenceClassification,
                AutoTokenizer,
                pipeline,
            )

            tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
            self._pipeline = pipeline(
                "text-classification",
                model=model,
                tokenizer=tokenizer,
                top_k=None,
                truncation=True,
                max_length=512,
            )
            logger.info("Loaded FinBERT sentiment model: %s", self.model_name)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Could not load FinBERT (%s); falling back to lexicon heuristic. Error: %s",
                self.model_name,
                exc,
            )
            self._load_failed = True

    async def analyze(self, texts: list[str]) -> list[SentimentResult]:
        if not texts:
            return []
        self._lazy_load()
        if self._pipeline is not None:
            return await asyncio.to_thread(self._analyze_with_model, texts)
        return [self._heuristic_sentiment(t) for t in texts]

    def _analyze_with_model(self, texts: list[str]) -> list[SentimentResult]:
        raw_results = self._pipeline(texts)
        results = []
        for scores in raw_results:
            probs = {item["label"].lower(): item["score"] for item in scores}
            positive = probs.get("positive", 0.0)
            negative = probs.get("negative", 0.0)
            neutral = probs.get("neutral", 0.0)
            label = max(probs, key=probs.get)
            signed_score = positive - negative
            results.append(
                SentimentResult(
                    label=_LABEL_MAP.get(label, SentimentLabel.NEUTRAL),
                    score=round(signed_score, 4),
                    positive_prob=round(positive, 4),
                    negative_prob=round(negative, 4),
                    neutral_prob=round(neutral, 4),
                )
            )
        return results

    _POSITIVE_WORDS = {"beat", "surge", "growth", "profit", "gain", "upgrade", "record", "rally", "outperform"}
    _NEGATIVE_WORDS = {"miss", "plunge", "loss", "decline", "downgrade", "lawsuit", "crash", "cut", "warning"}

    def _heuristic_sentiment(self, text: str) -> SentimentResult:
        words = set(text.lower().split())
        pos_hits = len(words & self._POSITIVE_WORDS)
        neg_hits = len(words & self._NEGATIVE_WORDS)
        total = pos_hits + neg_hits
        if total == 0:
            return SentimentResult(
                label=SentimentLabel.NEUTRAL, score=0.0, positive_prob=0.33, negative_prob=0.33, neutral_prob=0.34
            )
        score = (pos_hits - neg_hits) / max(total, 1)
        label = SentimentLabel.POSITIVE if score > 0.15 else SentimentLabel.NEGATIVE if score < -0.15 else SentimentLabel.NEUTRAL
        return SentimentResult(
            label=label,
            score=round(score, 4),
            positive_prob=round(pos_hits / max(total, 1), 4),
            negative_prob=round(neg_hits / max(total, 1), 4),
            neutral_prob=round(1 - (total / max(len(words), 1)), 4),
        )
