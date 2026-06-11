"""エントリー条件の設計 - 市場分析結果から具体的な売買戦略・条件を評価する"""

STRATEGIES = ["trend_follow", "breakout", "pullback"]


def design_entry(analysis: dict, strategy: str = "auto") -> dict:
    """市場分析結果からエントリー条件を設計する。

    Args:
        analysis: analysis.analyze() の戻り値
        strategy: "trend_follow" | "breakout" | "pullback" | "auto"
                  "auto" の場合は全戦略を評価し、BUY判定が出た最初の戦略を推奨する。
    """
    if strategy == "auto":
        evaluated = [fn(analysis) for fn in _EVALUATORS.values()]
        buy_signals = [r for r in evaluated if r["signal"] == "BUY"]
        recommended = buy_signals[0] if buy_signals else evaluated[0]
        return {"symbol": analysis.get("symbol"), "evaluated": evaluated, "recommended": recommended}

    if strategy not in _EVALUATORS:
        raise ValueError(f"未対応の戦略です: {strategy}（対応: {STRATEGIES} / auto）")

    result = _EVALUATORS[strategy](analysis)
    return {"symbol": analysis.get("symbol"), "evaluated": [result], "recommended": result}


def _evaluate_trend_follow(analysis: dict) -> dict:
    trend = analysis["trend"]
    momentum = analysis["momentum"]
    volume = analysis["volume"]

    conditions = [
        {
            "name": "上昇トレンド（終値 > 25日線 > 75日線）",
            "met": trend["judgement"] == "上昇トレンド",
        },
        {
            "name": "RSI14が45〜70の範囲（過熱していない）",
            "met": momentum["rsi14"] is not None and 45 <= momentum["rsi14"] <= 70,
        },
        {
            "name": "MACDヒストグラムが上向き",
            "met": momentum["macd_state"] == "上向き",
        },
        {
            "name": "出来高が20日平均以上",
            "met": volume["ratio"] is not None and volume["ratio"] >= 1.0,
        },
    ]

    met_count = sum(c["met"] for c in conditions)
    signal = "BUY" if met_count >= 3 and conditions[0]["met"] else "WAIT"

    return {
        "strategy": "trend_follow",
        "strategy_name": "トレンドフォロー（順張り）",
        "signal": signal,
        "score": f"{met_count}/{len(conditions)}",
        "conditions": conditions,
        "suggested_entry_price": analysis["price"]["close"],
        "rationale": "上昇トレンド継続中に、過熱していないタイミングで順張りエントリーする戦略です。",
    }


def _evaluate_breakout(analysis: dict) -> dict:
    price = analysis["price"]["close"]
    resistance = analysis["levels"]["resistance"]
    lookback = analysis["levels"]["lookback_days"]
    volume = analysis["volume"]
    rsi_value = analysis["momentum"]["rsi14"]

    conditions = [
        {
            "name": f"直近{lookback}日高値（{resistance}）に接近・突破",
            "met": price >= resistance * 0.995,
        },
        {
            "name": "出来高が20日平均の1.5倍以上（ブレイク確認）",
            "met": volume["ratio"] is not None and volume["ratio"] >= 1.5,
        },
        {
            "name": "RSI14が75未満（極端な過熱でない）",
            "met": rsi_value is not None and rsi_value < 75,
        },
    ]

    met_count = sum(c["met"] for c in conditions)
    signal = "BUY" if met_count == len(conditions) else "WAIT"

    return {
        "strategy": "breakout",
        "strategy_name": "ブレイクアウト（新値ブレイク）",
        "signal": signal,
        "score": f"{met_count}/{len(conditions)}",
        "conditions": conditions,
        "suggested_entry_price": round(max(price, resistance), 2),
        "rationale": "直近の高値を出来高を伴って突破した場合にエントリーする戦略です。",
    }


def _evaluate_pullback(analysis: dict) -> dict:
    trend = analysis["trend"]
    momentum = analysis["momentum"]
    price = analysis["price"]["close"]
    sma25 = trend["sma25"]

    near_sma25 = sma25 is not None and abs(price - sma25) / sma25 <= 0.02

    conditions = [
        {
            "name": "中長期的に上昇トレンド",
            "met": trend["judgement"] in ("上昇トレンド", "上昇傾向"),
        },
        {
            "name": "25日線付近まで価格が戻している（±2%以内）",
            "met": near_sma25,
        },
        {
            "name": "RSI14が35〜55（一時的な売られすぎからの回復ゾーン）",
            "met": momentum["rsi14"] is not None and 35 <= momentum["rsi14"] <= 55,
        },
    ]

    met_count = sum(c["met"] for c in conditions)
    signal = "BUY" if met_count >= 2 and conditions[0]["met"] else "WAIT"

    return {
        "strategy": "pullback",
        "strategy_name": "プルバック（押し目買い）",
        "signal": signal,
        "score": f"{met_count}/{len(conditions)}",
        "conditions": conditions,
        "suggested_entry_price": sma25 if sma25 is not None else price,
        "rationale": "上昇トレンド中の一時的な下落（押し目）を狙ってエントリーする戦略です。",
    }


_EVALUATORS = {
    "trend_follow": _evaluate_trend_follow,
    "breakout": _evaluate_breakout,
    "pullback": _evaluate_pullback,
}
