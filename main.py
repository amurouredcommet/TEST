#!/usr/bin/env python3
"""
業務フロー作成AIチーム
AI Team for Business Workflow Creation

Usage:
    python main.py
    python main.py --requirement "新規顧客オンボーディングプロセス"
    python main.py --output workflow.md
"""

import argparse
import sys
import os
from team import WorkflowTeamManager


DEMO_REQUIREMENT = (
    "新規顧客がECサイトに登録してから最初の購入を完了するまでの"
    "カスタマーオンボーディングプロセスを作成してください。"
    "メール確認、プロフィール設定、初回クーポン付与、"
    "商品選択から決済完了までを含めてください。"
)


def progress_callback(step: str, detail: str):
    icons = {
        "manager": "🎯",
        "analyst": "🔍",
        "designer": "✏️",
        "documenter": "📝",
    }
    icon = icons.get(step, "⚙️")
    print(f"  {icon} [{step.upper()}] {detail}", flush=True)


def main():
    parser = argparse.ArgumentParser(
        description="AIチームで業務フローを作成します",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--requirement",
        "-r",
        type=str,
        default=None,
        help="業務フローの要件（省略時はインタラクティブ入力またはデモ実行）",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        default=None,
        help="出力先ファイルパス（省略時は標準出力）",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="デモ要件で実行",
    )
    args = parser.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("エラー: ANTHROPIC_API_KEY 環境変数が設定されていません。", file=sys.stderr)
        sys.exit(1)

    if args.demo or (not args.requirement and not sys.stdin.isatty()):
        requirement = DEMO_REQUIREMENT
        print(f"\n📋 デモ要件:\n  {requirement}\n")
    elif args.requirement:
        requirement = args.requirement
    else:
        print("=" * 60)
        print("  業務フロー作成AIチーム")
        print("=" * 60)
        print("\n業務フローの要件を入力してください")
        print("（例: 社員の有給休暇申請から承認・システム反映までのプロセス）")
        print()
        requirement = input("要件: ").strip()
        if not requirement:
            requirement = DEMO_REQUIREMENT
            print(f"\nデモ要件を使用します: {requirement}")

    print("\n🚀 AIチームが業務フローの作成を開始します...\n")

    manager = WorkflowTeamManager()
    document = manager.create_workflow(requirement, on_progress=progress_callback)

    print("\n" + "=" * 60)
    print("  完成した業務フロー")
    print("=" * 60 + "\n")

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(document)
        print(f"✅ 業務フロー文書を保存しました: {args.output}")
    else:
        print(document)


if __name__ == "__main__":
    main()
