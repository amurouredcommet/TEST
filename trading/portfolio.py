"""ポジション管理 - 保有中・決済済みポジションをJSONファイルで管理する"""

import json
import os
from datetime import date


class PositionManager:
    """ポジションの新規登録・評価・決済を行う"""

    def __init__(self, path: str = "trading_data/portfolio.json"):
        self.path = path
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        self._positions = self._load()

    def _load(self) -> list:
        if os.path.exists(self.path):
            with open(self.path, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

    def _save(self) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self._positions, f, ensure_ascii=False, indent=2)

    def _next_id(self) -> int:
        if not self._positions:
            return 1
        return max(p["id"] for p in self._positions) + 1

    def add_position(
        self,
        symbol: str,
        direction: str,
        entry_price: float,
        shares: int,
        stop_price: float,
        target_price: float | None = None,
        entry_date: str | None = None,
        notes: str = "",
    ) -> dict:
        """新規ポジションを登録する"""
        direction = direction.lower()
        if direction not in ("long", "short"):
            raise ValueError("directionは 'long' か 'short' を指定してください。")

        position = {
            "id": self._next_id(),
            "symbol": symbol,
            "direction": direction,
            "entry_price": entry_price,
            "shares": shares,
            "stop_price": stop_price,
            "target_price": target_price,
            "entry_date": entry_date or date.today().isoformat(),
            "notes": notes,
            "status": "open",
        }
        self._positions.append(position)
        self._save()
        return position

    def list_positions(self, status: str = "open") -> list:
        """ポジション一覧を取得する（status: "open" | "closed" | "all"）"""
        if status == "all":
            return list(self._positions)
        return [p for p in self._positions if p["status"] == status]

    def get_position(self, position_id: int) -> dict:
        for p in self._positions:
            if p["id"] == position_id:
                return p
        raise ValueError(f"ポジションID {position_id} は見つかりません。")

    def update_stop(self, position_id: int, new_stop_price: float) -> dict:
        """損切りラインを更新する（トレーリングストップなど）"""
        position = self.get_position(position_id)
        if position["status"] != "open":
            raise ValueError(f"ポジションID {position_id} は既に決済済みです。")
        position["stop_price"] = new_stop_price
        self._save()
        return position

    def evaluate(self, position_id: int, current_price: float) -> dict:
        """現在価格に基づく未実現損益・R倍率を算出する"""
        position = self.get_position(position_id)
        entry = position["entry_price"]
        shares = position["shares"]

        if position["direction"] == "long":
            pnl = (current_price - entry) * shares
        else:
            pnl = (entry - current_price) * shares

        pnl_pct = pnl / (entry * shares) * 100 if entry and shares else 0

        risk_per_share = abs(entry - position["stop_price"])
        r_multiple = (pnl / shares) / risk_per_share if shares and risk_per_share else None

        return {
            **position,
            "current_price": current_price,
            "unrealized_pnl": round(pnl, 2),
            "unrealized_pnl_pct": round(pnl_pct, 2),
            "r_multiple": round(r_multiple, 2) if r_multiple is not None else None,
        }

    def close_position(
        self,
        position_id: int,
        exit_price: float,
        exit_date: str | None = None,
        reason: str = "",
    ) -> dict:
        """ポジションを決済し、状態を更新する"""
        position = self.get_position(position_id)
        if position["status"] != "open":
            raise ValueError(f"ポジションID {position_id} は既に決済済みです。")

        position["status"] = "closed"
        position["exit_price"] = exit_price
        position["exit_date"] = exit_date or date.today().isoformat()
        position["close_reason"] = reason
        self._save()
        return position
