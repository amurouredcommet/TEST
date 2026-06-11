"""CLI出力用のテキストフォーマット"""


def _line(title: str, width: int = 48) -> str:
    return f"\n{title}\n" + "-" * width


def format_analysis(analysis: dict) -> str:
    trend = analysis["trend"]
    momentum = analysis["momentum"]
    vol = analysis["volatility"]
    volume = analysis["volume"]
    levels = analysis["levels"]
    price = analysis["price"]

    lines = []
    lines.append(f"=== 市場データ分析: {analysis.get('symbol') or '(銘柄未指定)'} ===")
    if analysis.get("as_of"):
        lines.append(f"基準日: {analysis['as_of']}")

    lines.append(_line("価格"))
    lines.append(f"  終値        : {price['close']}")
    lines.append(f"  前日比      : {price['change_pct']}%")

    lines.append(_line("トレンド"))
    lines.append(f"  判定        : {trend['judgement']}")
    lines.append(f"  5日線       : {trend['sma5']}")
    lines.append(f"  25日線      : {trend['sma25']}")
    lines.append(f"  75日線      : {trend['sma75']}")
    lines.append(f"  クロス      : {trend['cross_signal']}")

    lines.append(_line("モメンタム"))
    lines.append(f"  RSI(14)     : {momentum['rsi14']}（{momentum['judgement']}）")
    lines.append(f"  MACD        : ヒストグラム {momentum['macd_hist']}（{momentum['macd_state']}）")

    lines.append(_line("ボラティリティ"))
    lines.append(f"  ATR(14)     : {vol['atr14']}")
    lines.append(f"  BB幅        : {vol['bb_width_pct']}%")
    lines.append(f"  BB上限/下限 : {vol['bb_upper']} / {vol['bb_lower']}")

    lines.append(_line("出来高"))
    lines.append(f"  直近        : {volume['latest']}")
    lines.append(f"  20日平均    : {volume['avg20']}")
    lines.append(f"  比率        : {volume['ratio']}")

    lines.append(_line("サポート・レジスタンス"))
    lines.append(f"  サポート    : {levels['support']}（直近{levels['lookback_days']}日安値）")
    lines.append(f"  レジスタンス: {levels['resistance']}（直近{levels['lookback_days']}日高値）")

    return "\n".join(lines)


def format_entry(entry_result: dict) -> str:
    lines = [f"=== エントリー条件の評価: {entry_result.get('symbol') or '(銘柄未指定)'} ==="]

    for result in entry_result["evaluated"]:
        lines.append(_line(f"{result['strategy_name']} [{result['signal']}] (score: {result['score']})"))
        for cond in result["conditions"]:
            mark = "OK" if cond["met"] else "--"
            lines.append(f"  [{mark}] {cond['name']}")
        lines.append(f"  想定エントリー価格: {result['suggested_entry_price']}")
        lines.append(f"  解説: {result['rationale']}")

    recommended = entry_result["recommended"]
    lines.append(_line("推奨"))
    lines.append(f"  戦略: {recommended['strategy_name']}")
    lines.append(f"  シグナル: {recommended['signal']}")
    lines.append(f"  想定エントリー価格: {recommended['suggested_entry_price']}")

    return "\n".join(lines)


def format_stop_loss(result: dict) -> str:
    lines = ["=== 損切りラインの判断 ==="]
    lines.append(f"方向          : {'買い (long)' if result['direction'] == 'long' else '売り (short)'}")
    lines.append(f"エントリー価格: {result['entry_price']}")

    lines.append(_line("候補"))
    for method, price in result["candidates"].items():
        lines.append(f"  {method:18s}: {price}")

    rec = result["recommended"]
    lines.append(_line("推奨ライン"))
    lines.append(f"  手法        : {rec['method']}")
    lines.append(f"  価格        : {rec['price']}")
    lines.append(f"  1株あたりリスク: {rec['risk_per_share']}")
    lines.append(f"  リスク率    : {rec['risk_pct']}%")

    return "\n".join(lines)


def format_position_size(result: dict) -> str:
    lines = ["=== ポジションサイズの計算 ==="]
    lines.append(f"運用資金      : {result['account_equity']:,}")
    lines.append(f"許容リスク    : {result['risk_pct']}% ({result['risk_amount']:,}円)")
    lines.append(f"1株あたりリスク: {result['risk_per_share']}")
    lines.append(_line("計算結果"))
    lines.append(f"  推奨株数    : {result['shares']:,}株（{result['lots']}単元）")
    lines.append(f"  ポジション額: {result['position_value']:,}円（資金の{result['position_pct_of_equity']}%）")
    lines.append(f"  実際のリスク額: {result['actual_risk_amount']:,}円")

    if result["shares"] == 0:
        lines.append("\n  ※ 1単元（100株）分のリスク額が許容リスクを超えているため、株数は0になりました。")

    return "\n".join(lines)


def format_position(position: dict) -> str:
    lines = [f"--- ポジション #{position['id']}: {position['symbol']} ---"]
    direction_label = "買い (long)" if position["direction"] == "long" else "売り (short)"
    lines.append(f"  方向        : {direction_label}")
    lines.append(f"  エントリー  : {position['entry_price']}（{position['entry_date']}）")
    lines.append(f"  株数        : {position['shares']}")
    lines.append(f"  損切りライン: {position['stop_price']}")
    if position.get("target_price") is not None:
        lines.append(f"  目標価格    : {position['target_price']}")
    if position.get("notes"):
        lines.append(f"  メモ        : {position['notes']}")

    if "current_price" in position:
        lines.append(f"  現在価格    : {position['current_price']}")
        lines.append(f"  未実現損益  : {position['unrealized_pnl']:,}円（{position['unrealized_pnl_pct']}%）")
        if position.get("r_multiple") is not None:
            lines.append(f"  R倍率       : {position['r_multiple']}R")

    if position["status"] == "closed":
        lines.append(f"  決済        : {position['exit_price']}（{position['exit_date']}）")
        if position.get("close_reason"):
            lines.append(f"  決済理由    : {position['close_reason']}")

    return "\n".join(lines)


def format_review(result: dict) -> str:
    if result["trade_count"] == 0:
        return result["message"]

    lines = ["=== 結果の振り返り ==="]
    lines.append(f"トレード数    : {result['trade_count']}（勝ち {result['win_count']} / 負け {result['loss_count']}）")
    lines.append(f"勝率          : {result['win_rate_pct']}%")
    lines.append(f"合計損益      : {result['total_pnl']:,}円")
    lines.append(f"平均利益      : {result['avg_win']:,}円")
    lines.append(f"平均損失      : {result['avg_loss']:,}円")
    lines.append(f"プロフィットファクター: {result['profit_factor']}")
    lines.append(f"平均R倍率     : {result['avg_r_multiple']}")
    lines.append(f"期待値（1トレードあたり）: {result['expectancy']:,}円")
    lines.append(f"最大ドローダウン: {result['max_drawdown']:,}円")
    lines.append(f"最大連敗数    : {result['max_losing_streak']}")

    lines.append(_line("銘柄別"))
    for symbol, summary in result["by_symbol"].items():
        lines.append(f"  {symbol:10s}: {summary['trades']}トレード / 合計 {summary['total_pnl']:,}円")

    return "\n".join(lines)
