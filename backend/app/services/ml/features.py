"""
Technical indicator feature engineering over daily OHLCV bars: RSI, MACD,
EMA, SMA, VWAP, Bollinger Bands. Implemented directly on pandas Series (no
extra TA dependency) so behavior is transparent and easy to unit test.

All functions are pure and operate on a DataFrame indexed/sorted by date
ascending with columns: open, high, low, close, volume.
"""
from __future__ import annotations

import pandas as pd


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, 1e-9)
    return 100 - (100 / (1 + rs))


def ema(close: pd.Series, period: int) -> pd.Series:
    return close.ewm(span=period, adjust=False, min_periods=period).mean()


def sma(close: pd.Series, period: int) -> pd.Series:
    return close.rolling(window=period, min_periods=period).mean()


def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    ema_fast = ema(close, fast)
    ema_slow = ema(close, slow)
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False, min_periods=signal).mean()
    histogram = macd_line - signal_line
    return pd.DataFrame({"macd": macd_line, "macd_signal": signal_line, "macd_hist": histogram})


def bollinger_bands(close: pd.Series, period: int = 20, num_std: float = 2.0) -> pd.DataFrame:
    mid = sma(close, period)
    std = close.rolling(window=period, min_periods=period).std()
    upper = mid + num_std * std
    lower = mid - num_std * std
    return pd.DataFrame({"bollinger_mid": mid, "bollinger_upper": upper, "bollinger_lower": lower})


def rolling_vwap(df: pd.DataFrame, period: int = 20) -> pd.Series:
    """Rolling `period`-day volume-weighted average price (proxy for
    intraday VWAP when only daily bars are available)."""
    typical_price = (df["high"] + df["low"] + df["close"]) / 3
    pv = typical_price * df["volume"]
    return pv.rolling(window=period, min_periods=period).sum() / df["volume"].rolling(
        window=period, min_periods=period
    ).sum().replace(0, 1e-9)


def build_indicator_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Given OHLCV `df` (sorted ascending by date), return a DataFrame with
    all indicator columns aligned to the same index."""
    out = pd.DataFrame(index=df.index)
    out["rsi_14"] = rsi(df["close"], 14)
    out["ema_20"] = ema(df["close"], 20)
    out["ema_50"] = ema(df["close"], 50)
    out["sma_20"] = sma(df["close"], 20)
    out["sma_50"] = sma(df["close"], 50)
    out["sma_200"] = sma(df["close"], 200)
    out["vwap"] = rolling_vwap(df, 20)

    macd_df = macd(df["close"])
    out = out.join(macd_df)

    bb_df = bollinger_bands(df["close"])
    out = out.join(bb_df)

    out["volume"] = df["volume"]
    out["daily_return"] = df["close"].pct_change()
    out["volatility_10d"] = out["daily_return"].rolling(window=10, min_periods=10).std()
    out["volume_change_pct"] = df["volume"].pct_change()

    return out


def latest_indicators_dict(df: pd.DataFrame) -> dict:
    """Convenience: compute indicators and return only the most recent row as a dict."""
    frame = build_indicator_frame(df)
    if frame.empty:
        return {}
    last = frame.iloc[-1]
    return {k: (float(v) if pd.notna(v) else None) for k, v in last.items()}
