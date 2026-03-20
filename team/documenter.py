"""Documentation agent — creates formatted workflow documents."""

import json
import anthropic


SYSTEM_PROMPT = """あなたは熟練したテクニカルライターです。
ビジネスアナリストの分析とプロセスデザイナーの設計をもとに、
読みやすく実用的な業務フロー文書をMarkdown形式で作成してください。

文書には以下を含めてください：
1. タイトルと概要
2. 関係者と役割
3. 前提条件・入力
4. 詳細な業務フロー（番号付きステップ、判断分岐、並行処理を明示）
5. 成果物・出力
6. 例外対応
7. 完了条件

フローはテキストベースで分かりやすく表現してください（→ 記号などを活用）。"""


def run(client: anthropic.Anthropic, analysis: dict, design: dict) -> str:
    """Create formatted workflow document from analysis and design."""
    combined = json.dumps(
        {"analysis": analysis, "design": design}, ensure_ascii=False, indent=2
    )

    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=8192,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"以下の分析と設計をもとに、業務フロー文書を作成してください：\n\n```json\n{combined}\n```",
            }
        ],
    )

    return next(b.text for b in response.content if b.type == "text")
