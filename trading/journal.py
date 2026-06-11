"""トレード記録 - 決済済みポジションをCSVに記録し、結果の振り返りに使う"""

import csv
import os

FIELDS = [
    "id",
    "symbol",
    "direction",
    "entry_date",
    "entry_price",
    "exit_date",
    "exit_price",
    "shares",
    "stop_price",
    "pnl",
    "pnl_pct",
    "r_multiple",
    "close_reason",
    "notes",
]


class TradeJournal:
    """決済済みトレードをCSVファイルに記録・読み込みする"""

    def __init__(self, path: str = "trading_data/journal.csv"):
        self.path = path
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        if not os.path.exists(self.path):
            with open(self.path, "w", newline="", encoding="utf-8") as f:
                csv.DictWriter(f, fieldnames=FIELDS).writeheader()

    def record_from_position(self, position: dict) -> dict:
        """決済済みポジションをトレード記録として追記する"""
        entry = position["entry_price"]
        exit_price = position["exit_price"]
        shares = position["shares"]

        if position["direction"] == "long":
            pnl = (exit_price - entry) * shares
        else:
            pnl = (entry - exit_price) * shares

        pnl_pct = pnl / (entry * shares) * 100 if entry and shares else 0

        risk_per_share = abs(entry - position["stop_price"])
        r_multiple = (pnl / shares) / risk_per_share if shares and risk_per_share else None

        record = {
            "id": position["id"],
            "symbol": position["symbol"],
            "direction": position["direction"],
            "entry_date": position["entry_date"],
            "entry_price": entry,
            "exit_date": position["exit_date"],
            "exit_price": exit_price,
            "shares": shares,
            "stop_price": position["stop_price"],
            "pnl": round(pnl, 2),
            "pnl_pct": round(pnl_pct, 2),
            "r_multiple": round(r_multiple, 2) if r_multiple is not None else "",
            "close_reason": position.get("close_reason", ""),
            "notes": position.get("notes", ""),
        }

        with open(self.path, "a", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=FIELDS).writerow(record)

        return record

    def load_trades(self) -> list:
        with open(self.path, "r", encoding="utf-8") as f:
            return list(csv.DictReader(f))
