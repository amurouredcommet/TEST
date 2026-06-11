"""ハイブリッド型エンジンの補助 - 定量分析結果にClaudeによる解説を付与する

ANTHROPIC_API_KEYが設定されていない場合は何もせず None を返す。
"""

import json
import os

MODEL = "claude-opus-4-6"


def get_client():
    """ANTHROPIC_API_KEYが設定されていればAnthropicクライアントを返す。なければNone。"""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None

    import anthropic

    return anthropic.Anthropic()


def generate_commentary(client, system_prompt: str, data: dict) -> str | None:
    """定量分析結果（dict）をもとにClaudeで日本語の解説コメントを生成する"""
    if client is None:
        return None

    data_text = json.dumps(data, ensure_ascii=False, indent=2)
    response = client.messages.create(
        model=MODEL,
        max_tokens=1500,
        system=system_prompt,
        messages=[{"role": "user", "content": data_text}],
    )
    return next((b.text for b in response.content if b.type == "text"), None)
