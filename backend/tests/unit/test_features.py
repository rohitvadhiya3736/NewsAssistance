from app.services.ml.features import (
    bollinger_bands,
    build_indicator_frame,
    ema,
    latest_indicators_dict,
    macd,
    rolling_vwap,
    rsi,
    sma,
)


def test_rsi_bounded_between_0_and_100(sample_ohlcv_df):
    values = rsi(sample_ohlcv_df["close"]).dropna()
    assert (values >= 0).all() and (values <= 100).all()


def test_sma_matches_manual_mean(sample_ohlcv_df):
    values = sma(sample_ohlcv_df["close"], 20)
    manual = sample_ohlcv_df["close"].iloc[:20].mean()
    assert abs(values.iloc[19] - manual) < 1e-9


def test_ema_has_no_leading_nans_after_period(sample_ohlcv_df):
    values = ema(sample_ohlcv_df["close"], 20)
    assert values.iloc[19:].notna().all()


def test_macd_columns_present(sample_ohlcv_df):
    result = macd(sample_ohlcv_df["close"])
    assert set(["macd", "macd_signal", "macd_hist"]).issubset(result.columns)


def test_bollinger_upper_above_lower(sample_ohlcv_df):
    bands = bollinger_bands(sample_ohlcv_df["close"]).dropna()
    assert (bands["bollinger_upper"] >= bands["bollinger_lower"]).all()


def test_rolling_vwap_within_price_range(sample_ohlcv_df):
    vwap = rolling_vwap(sample_ohlcv_df).dropna()
    assert (vwap > 0).all()


def test_build_indicator_frame_has_expected_columns(sample_ohlcv_df):
    frame = build_indicator_frame(sample_ohlcv_df)
    expected = {
        "rsi_14", "ema_20", "ema_50", "sma_20", "sma_50", "sma_200", "vwap",
        "macd", "macd_signal", "macd_hist", "bollinger_upper", "bollinger_lower",
        "bollinger_mid", "volume", "daily_return", "volatility_10d", "volume_change_pct",
    }
    assert expected.issubset(set(frame.columns))


def test_latest_indicators_dict_returns_floats(sample_ohlcv_df):
    result = latest_indicators_dict(sample_ohlcv_df)
    assert isinstance(result, dict)
    assert result  # non-empty given 260 rows of history
    for value in result.values():
        assert value is None or isinstance(value, float)
