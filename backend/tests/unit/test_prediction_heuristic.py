from app.services.ml.predict import PredictionService


def test_heuristic_probability_bounded():
    service = PredictionService()
    features = {"rsi_14": 25.0, "macd_hist": 1.2, "sentiment_score": 0.6}
    prob = service._heuristic_probability(features)
    assert 0.05 <= prob <= 0.95


def test_heuristic_leans_up_on_oversold_positive_sentiment():
    service = PredictionService()
    bullish = {"rsi_14": 20.0, "macd_hist": 2.0, "sentiment_score": 0.8}
    bearish = {"rsi_14": 80.0, "macd_hist": -2.0, "sentiment_score": -0.8}
    assert service._heuristic_probability(bullish) > service._heuristic_probability(bearish)


def test_heuristic_neutral_inputs_near_half():
    service = PredictionService()
    prob = service._heuristic_probability({"rsi_14": 50.0, "macd_hist": 0.0, "sentiment_score": 0.0})
    assert abs(prob - 0.5) < 1e-6


def test_heuristic_handles_missing_features_gracefully():
    service = PredictionService()
    prob = service._heuristic_probability({})
    assert 0.05 <= prob <= 0.95
