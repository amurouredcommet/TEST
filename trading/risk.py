"""損切りラインの判断とポジションサイズの計算"""

import math

LOT_SIZE = 100  # 日本株の単元株数（2018年以降、全銘柄100株単位）


def calc_stop_loss(
    entry_price: float,
    direction: str,
    analysis: dict | None = None,
    atr_multiplier: float = 1.5,
    pct: float = 0.05,
) -> dict:
    """複数の手法で損切りラインの候補を算出し、推奨ラインを決定する。

    Args:
        entry_price: エントリー予定価格
        direction: "long"（買い） または "short"（売り）
        analysis: analysis.analyze() の戻り値（ATR・サポレジを使う場合に指定）
        atr_multiplier: ATRに掛ける係数
        pct: 価格に対する許容割合（例: 0.05 = 5%）
    """
    direction = direction.lower()
    if direction not in ("long", "short"):
        raise ValueError("directionは 'long' か 'short' を指定してください。")

    sign = -1 if direction == "long" else 1
    candidates = {"percent": round(entry_price * (1 + sign * pct), 2)}

    if analysis:
        atr_value = analysis.get("volatility", {}).get("atr14")
        if atr_value:
            candidates["atr"] = round(entry_price + sign * atr_value * atr_multiplier, 2)

        levels = analysis.get("levels", {})
        if direction == "long" and levels.get("support") is not None:
            candidates["support_resistance"] = round(levels["support"] * 0.99, 2)
        elif direction == "short" and levels.get("resistance") is not None:
            candidates["support_resistance"] = round(levels["resistance"] * 1.01, 2)

    # entryに最も近い（リスクが最小の）候補を推奨ラインとする
    if direction == "long":
        recommended_method = max(candidates, key=lambda k: candidates[k])
    else:
        recommended_method = min(candidates, key=lambda k: candidates[k])

    recommended_price = candidates[recommended_method]
    risk_per_share = abs(entry_price - recommended_price)
    risk_pct = risk_per_share / entry_price * 100 if entry_price else 0

    return {
        "direction": direction,
        "entry_price": entry_price,
        "candidates": candidates,
        "recommended": {
            "method": recommended_method,
            "price": recommended_price,
            "risk_per_share": round(risk_per_share, 2),
            "risk_pct": round(risk_pct, 2),
        },
    }


def calc_position_size(
    account_equity: float,
    entry_price: float,
    stop_price: float,
    risk_pct: float = 1.0,
) -> dict:
    """資金管理（許容リスク%）に基づいてポジションサイズ（株数）を算出する。

    日本株は100株単位（単元株）でのみ売買できるため、100株単位に切り下げる。

    Args:
        account_equity: 運用資金
        entry_price: エントリー予定価格
        stop_price: 損切り価格
        risk_pct: 1トレードあたりに許容するリスク（資金に対する%）
    """
    if entry_price == stop_price:
        raise ValueError("entry_priceとstop_priceが同じため、ポジションサイズを計算できません。")
    if account_equity <= 0:
        raise ValueError("account_equityは正の値を指定してください。")

    risk_amount = account_equity * (risk_pct / 100)
    risk_per_share = abs(entry_price - stop_price)

    lots = math.floor((risk_amount / risk_per_share) / LOT_SIZE)
    shares = lots * LOT_SIZE

    position_value = shares * entry_price
    actual_risk_amount = shares * risk_per_share

    return {
        "account_equity": account_equity,
        "risk_pct": risk_pct,
        "risk_amount": round(risk_amount, 2),
        "risk_per_share": round(risk_per_share, 2),
        "shares": shares,
        "lots": lots,
        "lot_size": LOT_SIZE,
        "position_value": round(position_value, 2),
        "position_pct_of_equity": round(position_value / account_equity * 100, 2),
        "actual_risk_amount": round(actual_risk_amount, 2),
    }
