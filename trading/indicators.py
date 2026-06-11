"""テクニカル指標の計算"""

import pandas as pd


def sma(series: pd.Series, window: int) -> pd.Series:
    """単純移動平均"""
    return series.rolling(window=window).mean()


def ema(series: pd.Series, span: int) -> pd.Series:
    """指数移動平均"""
    return series.ewm(span=span, adjust=False).mean()


def rsi(series: pd.Series, window: int = 14) -> pd.Series:
    """RSI (Relative Strength Index)"""
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window=window).mean()
    avg_loss = loss.rolling(window=window).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def macd(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    """MACD（MACD線, シグナル線, ヒストグラム）を返す"""
    macd_line = ema(series, fast) - ema(series, slow)
    signal_line = ema(macd_line, signal)
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def bollinger_bands(series: pd.Series, window: int = 20, num_std: float = 2.0):
    """ボリンジャーバンド（上限, 中央, 下限）を返す"""
    mid = sma(series, window)
    std = series.rolling(window=window).std()
    upper = mid + num_std * std
    lower = mid - num_std * std
    return upper, mid, lower


def atr(df: pd.DataFrame, window: int = 14) -> pd.Series:
    """ATR (Average True Range)"""
    high, low, close = df["High"], df["Low"], df["Close"]
    prev_close = close.shift(1)
    true_range = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return true_range.rolling(window=window).mean()


def volume_sma(volume: pd.Series, window: int = 20) -> pd.Series:
    """出来高の単純移動平均"""
    return volume.rolling(window=window).mean()


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """OHLCVデータフレームに標準的なテクニカル指標を列として追加したコピーを返す"""
    out = df.copy()

    out["SMA5"] = sma(out["Close"], 5)
    out["SMA25"] = sma(out["Close"], 25)
    out["SMA75"] = sma(out["Close"], 75)

    out["RSI14"] = rsi(out["Close"], 14)

    macd_line, signal_line, hist = macd(out["Close"])
    out["MACD"] = macd_line
    out["MACD_signal"] = signal_line
    out["MACD_hist"] = hist

    upper, mid, lower = bollinger_bands(out["Close"])
    out["BB_upper"] = upper
    out["BB_mid"] = mid
    out["BB_lower"] = lower

    out["ATR14"] = atr(out, 14)
    out["VOL_SMA20"] = volume_sma(out["Volume"], 20)

    return out
