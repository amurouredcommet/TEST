"""日本株トレーディングツール CLI"""

import argparse
import json
import sys

from . import ai_commentary
from . import analysis as analysis_module
from . import data
from . import entry as entry_module
from . import formatting
from . import journal as journal_module
from . import portfolio
from . import review as review_module
from . import risk

ANALYSIS_SYSTEM_PROMPT = (
    "あなたは日本株のテクニカル分析専門家です。"
    "与えられた市場分析データ（JSON）を読み、現在の市場環境を日本語で簡潔に解説してください。"
    "トレンド・モメンタム・出来高・ボラティリティの観点から、"
    "今後想定されるシナリオや注意点を含めてください。"
    "断定的な投資助言ではなく、客観的な分析コメントとしてください。"
)

ENTRY_SYSTEM_PROMPT = (
    "あなたは日本株のトレード戦略アドバイザーです。"
    "与えられた市場分析とエントリー条件の評価結果（JSON）を読み、"
    "エントリー判断について日本語で解説してください。"
    "各戦略の条件が満たされている／満たされていない理由、推奨される戦略とその根拠、"
    "注意すべきリスクを含めてください。"
    "断定的な投資助言ではなく、判断材料としての客観的なコメントとしてください。"
)

STOPLOSS_SYSTEM_PROMPT = (
    "あなたは日本株のリスク管理アドバイザーです。"
    "与えられた市場分析と損切りラインの計算結果（JSON）を読み、"
    "損切りラインの妥当性について日本語で簡潔に解説してください。"
)

REVIEW_SYSTEM_PROMPT = (
    "あなたは日本株のトレードコーチです。"
    "与えられたトレード成績の集計結果（JSON）を読み、"
    "良かった点・改善点・次に意識すべきことを日本語で簡潔にコメントしてください。"
)


def _add_data_args(parser):
    parser.add_argument("symbol", help="銘柄コード（例: 7203）またはCSVファイルのパス")
    parser.add_argument("--source", choices=["auto", "csv", "yfinance"], default="auto", help="データ取得元（省略時は自動判定）")
    parser.add_argument("--period", default="6mo", help="yfinance取得期間（例: 3mo, 6mo, 1y）")
    parser.add_argument("--lookback", type=int, default=20, help="サポート・レジスタンス算出に使う日数")


def _add_json_arg(parser):
    parser.add_argument("--json", action="store_true", help="結果をJSON形式で出力")


def _add_ai_arg(parser):
    parser.add_argument("--no-ai", action="store_true", help="AIによる解説コメントを無効化")


def _add_portfolio_arg(parser):
    parser.add_argument("--portfolio", default="trading_data/portfolio.json", help="ポジション管理ファイルのパス")


def _add_journal_arg(parser):
    parser.add_argument("--journal", default="trading_data/journal.csv", help="トレード記録CSVのパス")


def _load_analysis(args) -> dict:
    df = data.load_market_data(args.symbol, source=args.source, period=args.period)
    return analysis_module.analyze(df, symbol=args.symbol, lookback=args.lookback)


def _print_ai_commentary(system_prompt: str, payload: dict, no_ai: bool, heading: str) -> None:
    if no_ai:
        return
    client = ai_commentary.get_client()
    commentary = ai_commentary.generate_commentary(client, system_prompt, payload)
    if commentary:
        print(f"\n{heading}")
        print(commentary)


def cmd_analyze(args) -> None:
    result = _load_analysis(args)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    print(formatting.format_analysis(result))
    _print_ai_commentary(ANALYSIS_SYSTEM_PROMPT, result, args.no_ai, "=== AIによる解説 ===")


def cmd_entry(args) -> None:
    analysis_result = _load_analysis(args)
    result = entry_module.design_entry(analysis_result, strategy=args.strategy)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    print(formatting.format_entry(result))
    _print_ai_commentary(
        ENTRY_SYSTEM_PROMPT,
        {"analysis": analysis_result, "entry": result},
        args.no_ai,
        "=== AIによる解説 ===",
    )


def cmd_stoploss(args) -> None:
    analysis_result = _load_analysis(args) if args.symbol else None

    result = risk.calc_stop_loss(
        entry_price=args.entry_price,
        direction=args.direction,
        analysis=analysis_result,
        atr_multiplier=args.atr_mult,
        pct=args.pct,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    print(formatting.format_stop_loss(result))
    _print_ai_commentary(
        STOPLOSS_SYSTEM_PROMPT,
        {"analysis": analysis_result, "stop_loss": result},
        args.no_ai,
        "=== AIによる解説 ===",
    )


def cmd_position_add(args) -> None:
    pm = portfolio.PositionManager(args.portfolio)
    position = pm.add_position(
        symbol=args.symbol,
        direction=args.direction,
        entry_price=args.entry_price,
        shares=args.shares,
        stop_price=args.stop_price,
        target_price=args.target_price,
        entry_date=args.entry_date,
        notes=args.notes or "",
    )
    print("ポジションを登録しました。")
    print(formatting.format_position(position))


def cmd_position_list(args) -> None:
    pm = portfolio.PositionManager(args.portfolio)
    positions = pm.list_positions(status=args.status)

    if args.json:
        print(json.dumps(positions, ensure_ascii=False, indent=2))
        return

    if not positions:
        print(f"該当するポジションはありません（status={args.status}）。")
        return

    for position in positions:
        print(formatting.format_position(position))
        print()


def cmd_position_eval(args) -> None:
    pm = portfolio.PositionManager(args.portfolio)
    result = pm.evaluate(args.id, args.current_price)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    print(formatting.format_position(result))


def cmd_position_update_stop(args) -> None:
    pm = portfolio.PositionManager(args.portfolio)
    position = pm.update_stop(args.id, args.stop_price)
    print("損切りラインを更新しました。")
    print(formatting.format_position(position))


def cmd_position_close(args) -> None:
    pm = portfolio.PositionManager(args.portfolio)
    position = pm.close_position(args.id, args.exit_price, exit_date=args.exit_date, reason=args.reason or "")

    tj = journal_module.TradeJournal(args.journal)
    record = tj.record_from_position(position)

    print("ポジションを決済し、トレード記録に追加しました。")
    print(formatting.format_position(position))
    r_text = f"{record['r_multiple']}R" if record["r_multiple"] != "" else "計算不可"
    print(f"\n損益: {record['pnl']:,}円（{record['pnl_pct']}%） / R倍率: {r_text}")


def cmd_position_size(args) -> None:
    result = risk.calc_position_size(
        account_equity=args.equity,
        entry_price=args.entry_price,
        stop_price=args.stop_price,
        risk_pct=args.risk_pct,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    print(formatting.format_position_size(result))


def cmd_review(args) -> None:
    tj = journal_module.TradeJournal(args.journal)
    trades = tj.load_trades()
    result = review_module.review_trades(trades)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    print(formatting.format_review(result))
    if result["trade_count"] > 0:
        _print_ai_commentary(REVIEW_SYSTEM_PROMPT, result, args.no_ai, "=== AIによる振り返りコメント ===")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trade_tool",
        description="日本株トレーディングツール（市場分析・エントリー設計・損切り判断・ポジション管理・振り返り）",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_analyze = subparsers.add_parser("analyze", help="市場データを分析する")
    _add_data_args(p_analyze)
    _add_json_arg(p_analyze)
    _add_ai_arg(p_analyze)
    p_analyze.set_defaults(func=cmd_analyze)

    p_entry = subparsers.add_parser("entry", help="エントリー条件を設計・評価する")
    _add_data_args(p_entry)
    p_entry.add_argument(
        "--strategy",
        choices=["auto"] + entry_module.STRATEGIES,
        default="auto",
        help="評価する戦略（省略時はauto＝全戦略を評価）",
    )
    _add_json_arg(p_entry)
    _add_ai_arg(p_entry)
    p_entry.set_defaults(func=cmd_entry)

    p_stop = subparsers.add_parser("stoploss", help="損切りラインを判断する")
    p_stop.add_argument(
        "symbol",
        nargs="?",
        default=None,
        help="銘柄コードまたはCSVパス（省略可。指定するとATR・サポレジも考慮）",
    )
    p_stop.add_argument("--source", choices=["auto", "csv", "yfinance"], default="auto")
    p_stop.add_argument("--period", default="6mo")
    p_stop.add_argument("--lookback", type=int, default=20)
    p_stop.add_argument("--entry-price", type=float, required=True, help="エントリー予定価格")
    p_stop.add_argument("--direction", choices=["long", "short"], required=True, help="買い(long)/売り(short)")
    p_stop.add_argument("--atr-mult", type=float, default=1.5, help="ATRに掛ける係数（デフォルト1.5）")
    p_stop.add_argument("--pct", type=float, default=0.05, help="価格に対する許容割合（デフォルト0.05=5%）")
    _add_json_arg(p_stop)
    _add_ai_arg(p_stop)
    p_stop.set_defaults(func=cmd_stoploss)

    p_position = subparsers.add_parser("position", help="ポジション管理")
    position_sub = p_position.add_subparsers(dest="position_command", required=True)

    p_add = position_sub.add_parser("add", help="新規ポジションを登録する")
    p_add.add_argument("--symbol", required=True)
    p_add.add_argument("--direction", choices=["long", "short"], required=True)
    p_add.add_argument("--entry-price", type=float, required=True)
    p_add.add_argument("--shares", type=int, required=True)
    p_add.add_argument("--stop-price", type=float, required=True)
    p_add.add_argument("--target-price", type=float, default=None)
    p_add.add_argument("--entry-date", default=None, help="YYYY-MM-DD（省略時は本日）")
    p_add.add_argument("--notes", default=None)
    _add_portfolio_arg(p_add)
    p_add.set_defaults(func=cmd_position_add)

    p_list = position_sub.add_parser("list", help="ポジション一覧を表示する")
    p_list.add_argument("--status", choices=["open", "closed", "all"], default="open")
    _add_portfolio_arg(p_list)
    _add_json_arg(p_list)
    p_list.set_defaults(func=cmd_position_list)

    p_eval = position_sub.add_parser("eval", help="現在価格でポジションを評価する")
    p_eval.add_argument("id", type=int)
    p_eval.add_argument("--current-price", type=float, required=True)
    _add_portfolio_arg(p_eval)
    _add_json_arg(p_eval)
    p_eval.set_defaults(func=cmd_position_eval)

    p_update = position_sub.add_parser("update-stop", help="損切りラインを更新する（トレーリングストップ等）")
    p_update.add_argument("id", type=int)
    p_update.add_argument("--stop-price", type=float, required=True)
    _add_portfolio_arg(p_update)
    p_update.set_defaults(func=cmd_position_update_stop)

    p_close = position_sub.add_parser("close", help="ポジションを決済し、トレード記録に追加する")
    p_close.add_argument("id", type=int)
    p_close.add_argument("--exit-price", type=float, required=True)
    p_close.add_argument("--exit-date", default=None, help="YYYY-MM-DD（省略時は本日）")
    p_close.add_argument("--reason", default=None, help="決済理由（例: 目標達成、損切り、トレンド転換）")
    _add_portfolio_arg(p_close)
    _add_journal_arg(p_close)
    p_close.set_defaults(func=cmd_position_close)

    p_size = position_sub.add_parser("size", help="資金管理ルールからポジションサイズを計算する")
    p_size.add_argument("--equity", type=float, required=True, help="運用資金")
    p_size.add_argument("--entry-price", type=float, required=True)
    p_size.add_argument("--stop-price", type=float, required=True)
    p_size.add_argument("--risk-pct", type=float, default=1.0, help="1トレードあたりの許容リスク%（デフォルト1.0）")
    _add_json_arg(p_size)
    p_size.set_defaults(func=cmd_position_size)

    p_review = subparsers.add_parser("review", help="トレード結果を振り返る")
    _add_journal_arg(p_review)
    _add_json_arg(p_review)
    _add_ai_arg(p_review)
    p_review.set_defaults(func=cmd_review)

    return parser


def main(argv=None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        args.func(args)
    except Exception as e:
        print(f"エラー: {e}", file=sys.stderr)
        sys.exit(1)
