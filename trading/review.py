"""結果の振り返り - トレード記録から成績を集計する"""


def review_trades(trades: list) -> dict:
    """トレード記録（journal.TradeJournal.load_trades() の戻り値）から成績を集計する"""
    if not trades:
        return {"trade_count": 0, "message": "記録された取引がありません。"}

    pnls = [float(t["pnl"]) for t in trades]
    r_multiples = [float(t["r_multiple"]) for t in trades if t["r_multiple"] not in ("", None)]

    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]

    win_rate = len(wins) / len(pnls) * 100
    avg_win = sum(wins) / len(wins) if wins else 0
    avg_loss = sum(losses) / len(losses) if losses else 0
    total_pnl = sum(pnls)

    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))
    profit_factor = gross_profit / gross_loss if gross_loss else None

    avg_r = sum(r_multiples) / len(r_multiples) if r_multiples else None
    expectancy = (win_rate / 100 * avg_win) + ((1 - win_rate / 100) * avg_loss)

    max_drawdown = _max_drawdown(pnls)
    max_losing_streak = _max_losing_streak(pnls)
    by_symbol = _summarize_by_symbol(trades)

    return {
        "trade_count": len(trades),
        "win_count": len(wins),
        "loss_count": len(losses),
        "win_rate_pct": round(win_rate, 2),
        "total_pnl": round(total_pnl, 2),
        "avg_win": round(avg_win, 2),
        "avg_loss": round(avg_loss, 2),
        "profit_factor": round(profit_factor, 2) if profit_factor is not None else None,
        "avg_r_multiple": round(avg_r, 2) if avg_r is not None else None,
        "expectancy": round(expectancy, 2),
        "max_drawdown": round(max_drawdown, 2),
        "max_losing_streak": max_losing_streak,
        "by_symbol": by_symbol,
    }


def _max_drawdown(pnls: list) -> float:
    cumulative = 0.0
    peak = 0.0
    max_dd = 0.0
    for pnl in pnls:
        cumulative += pnl
        peak = max(peak, cumulative)
        max_dd = max(max_dd, peak - cumulative)
    return max_dd


def _max_losing_streak(pnls: list) -> int:
    max_streak = 0
    current = 0
    for pnl in pnls:
        if pnl <= 0:
            current += 1
            max_streak = max(max_streak, current)
        else:
            current = 0
    return max_streak


def _summarize_by_symbol(trades: list) -> dict:
    by_symbol: dict[str, list[float]] = {}
    for t in trades:
        by_symbol.setdefault(t["symbol"], []).append(float(t["pnl"]))

    return {
        symbol: {"trades": len(pnls), "total_pnl": round(sum(pnls), 2)}
        for symbol, pnls in by_symbol.items()
    }
