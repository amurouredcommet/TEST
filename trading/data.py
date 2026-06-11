"""市場データの読み込み（CSV / yfinance対応）"""

import os
import pandas as pd

REQUIRED_COLUMNS = ["Date", "Open", "High", "Low", "Close", "Volume"]


def normalize_symbol(symbol: str) -> str:
    """日本株のティッカーをyfinance形式に変換する（例: 7203 -> 7203.T）"""
    symbol = symbol.strip().upper()
    if symbol.isdigit() and len(symbol) == 4:
        return f"{symbol}.T"
    return symbol


def load_csv(path: str) -> pd.DataFrame:
    """OHLCV形式のCSVファイルを読み込む。

    必要な列: Date, Open, High, Low, Close, Volume
    """
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            f"CSVに必要な列が不足しています: {missing}（必要な列: {REQUIRED_COLUMNS}）"
        )

    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)
    return df[REQUIRED_COLUMNS]


def fetch_yfinance(symbol: str, period: str = "6mo", interval: str = "1d") -> pd.DataFrame:
    """yfinance経由で株価データを取得する。

    symbolは4桁コード（例: 7203）または ".T" 付きティッカー（例: 7203.T）に対応。
    """
    try:
        import yfinance as yf
    except ImportError as e:
        raise ImportError(
            "yfinanceがインストールされていません。`pip install yfinance` を実行してください。"
        ) from e

    ticker = normalize_symbol(symbol)
    raw = yf.Ticker(ticker).history(period=period, interval=interval)
    if raw.empty:
        raise ValueError(f"{ticker} の市場データを取得できませんでした。")

    df = raw.reset_index()
    df = df.rename(columns={"Datetime": "Date"})
    df["Date"] = pd.to_datetime(df["Date"]).dt.tz_localize(None)
    return df[REQUIRED_COLUMNS]


def load_market_data(symbol_or_path: str, source: str = "auto", period: str = "6mo") -> pd.DataFrame:
    """市場データを読み込む。

    source:
        "csv"      - CSVファイルとして読み込む
        "yfinance" - yfinanceでオンライン取得する
        "auto"     - パスが存在するファイルならCSV、それ以外はyfinanceで取得
    """
    if source == "csv":
        return load_csv(symbol_or_path)
    if source == "yfinance":
        return fetch_yfinance(symbol_or_path, period=period)

    if os.path.exists(symbol_or_path):
        return load_csv(symbol_or_path)
    return fetch_yfinance(symbol_or_path, period=period)
