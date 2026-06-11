"""市場データの分析 - 移動平均・モメンタム・出来高・サポレジから市場環境を判定する"""

import pandas as pd

from . import indicators

MIN_ROWS = 30


def analyze(df: pd.DataFrame, symbol: str = "", lookback: int = 20) -> dict:
    """OHLCVデータフレームを分析し、構造化された市場分析結果を返す。

    Args:
        df: Date, Open, High, Low, Close, Volume を含むデータフレーム
        symbol: 銘柄コード（表示用）
        lookback: サポート・レジスタンス算出に使う日数
    """
    if len(df) < MIN_ROWS:
        raise ValueError(f"分析には最低{MIN_ROWS}件以上の価格データが必要です。")

    data = indicators.add_indicators(df)
    latest = data.iloc[-1]
    prev = data.iloc[-2]

    close = float(latest["Close"])
    sma5, sma25, sma75 = latest["SMA5"], latest["SMA25"], latest["SMA75"]

    trend = _judge_trend(close, sma5, sma25, sma75)
    cross_signal = _detect_cross(data)

    rsi_value = latest["RSI14"]
    momentum = _judge_momentum(rsi_value)
    macd_state = "上向き" if latest["MACD_hist"] > 0 else "下向き"

    bb_width = None
    if pd.notna(latest["BB_upper"]) and pd.notna(latest["BB_lower"]) and pd.notna(latest["BB_mid"]) and latest["BB_mid"]:
        bb_width = (latest["BB_upper"] - latest["BB_lower"]) / latest["BB_mid"] * 100

    vol_ratio = None
    if pd.notna(latest["VOL_SMA20"]) and latest["VOL_SMA20"]:
        vol_ratio = latest["Volume"] / latest["VOL_SMA20"]

    recent_window = data.tail(lookback)
    resistance = float(recent_window["High"].max())
    support = float(recent_window["Low"].min())

    return {
        "symbol": symbol,
        "as_of": str(pd.Timestamp(latest["Date"]).date()) if "Date" in data.columns else None,
        "price": {
            "close": round(close, 2),
            "change_pct": round(float((close - prev["Close"]) / prev["Close"] * 100), 2),
        },
        "trend": {
            "judgement": trend,
            "sma5": _round_or_none(sma5),
            "sma25": _round_or_none(sma25),
            "sma75": _round_or_none(sma75),
            "cross_signal": cross_signal,
        },
        "momentum": {
            "rsi14": _round_or_none(rsi_value),
            "judgement": momentum,
            "macd_hist": _round_or_none(latest["MACD_hist"], 4),
            "macd_state": macd_state,
        },
        "volatility": {
            "atr14": _round_or_none(latest["ATR14"]),
            "bb_width_pct": _round_or_none(bb_width),
            "bb_upper": _round_or_none(latest["BB_upper"]),
            "bb_lower": _round_or_none(latest["BB_lower"]),
        },
        "volume": {
            "latest": int(latest["Volume"]),
            "avg20": _round_or_none(latest["VOL_SMA20"], 0),
            "ratio": _round_or_none(vol_ratio),
        },
        "levels": {
            "support": round(support, 2),
            "resistance": round(resistance, 2),
            "lookback_days": lookback,
        },
    }


def _judge_trend(close: float, sma5, sma25, sma75) -> str:
    if pd.notna(sma75):
        if close > sma25 > sma75:
            return "上昇トレンド"
        if close < sma25 < sma75:
            return "下降トレンド"
        return "レンジ・もみ合い"

    if pd.notna(sma25):
        if close > sma25:
            return "上昇傾向"
        if close < sma25:
            return "下降傾向"

    return "判定不可（データ不足）"


def _judge_momentum(rsi_value) -> str:
    if pd.isna(rsi_value):
        return "判定不可（データ不足）"
    if rsi_value >= 70:
        return "過熱（買われすぎ）"
    if rsi_value <= 30:
        return "売られすぎ"
    return "中立"


def _detect_cross(data: pd.DataFrame, window: int = 5) -> str:
    """直近window日間でのSMA5とSMA25のゴールデンクロス／デッドクロスを検出する"""
    recent = data.tail(window)
    diff = recent["SMA5"] - recent["SMA25"]

    if len(diff) < 2:
        return "なし"

    prior = diff.iloc[:-1]
    latest = diff.iloc[-1]

    if pd.notna(latest):
        if (prior < 0).any() and latest > 0:
            return "ゴールデンクロス（短期線が中期線を上抜け）"
        if (prior > 0).any() and latest < 0:
            return "デッドクロス（短期線が中期線を下抜け）"

    return "なし"


def _round_or_none(value, digits: int = 2):
    if value is None or pd.isna(value):
        return None
    return round(float(value), digits)
