import pytest

from app.services.ai.sentiment import SentimentAnalyzer


@pytest.fixture
def heuristic_analyzer():
    analyzer = SentimentAnalyzer()
    # Force the lexicon fallback so tests don't require downloading FinBERT
    # weights or network access — the same code path used when the model
    # genuinely can't be loaded in a constrained environment.
    analyzer._load_failed = True
    return analyzer


async def test_positive_words_yield_positive_label(heuristic_analyzer):
    results = await heuristic_analyzer.analyze(["Company reports record profit and strong growth"])
    assert results[0].label == "positive"
    assert results[0].score > 0


async def test_negative_words_yield_negative_label(heuristic_analyzer):
    results = await heuristic_analyzer.analyze(["Stock plunges after major loss and downgrade"])
    assert results[0].label == "negative"
    assert results[0].score < 0


async def test_neutral_text_yields_neutral_label(heuristic_analyzer):
    results = await heuristic_analyzer.analyze(["The company held its annual shareholder meeting"])
    assert results[0].label == "neutral"


async def test_empty_input_returns_empty_list(heuristic_analyzer):
    results = await heuristic_analyzer.analyze([])
    assert results == []


async def test_batch_analysis_preserves_order(heuristic_analyzer):
    results = await heuristic_analyzer.analyze(
        ["record profit growth", "major loss and lawsuit", "quarterly shareholder meeting"]
    )
    assert len(results) == 3
    assert results[0].label == "positive"
    assert results[1].label == "negative"
