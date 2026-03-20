"""Business Analyst agent — analyzes business requirements."""

import json
import re
import anthropic


SYSTEM_PROMPT = """あなたは熟練したビジネスアナリストです。
与えられたビジネス要件を詳細に分析し、以下の要素を特定してください。

必ず以下のJSON形式のみで回答してください（説明文は不要）:
{
  "process_name": "プロセス名",
  "purpose": "プロセスの目的・概要",
  "stakeholders": ["ステークホルダー1", "ステークホルダー2"],
  "trigger": "プロセス開始のトリガー",
  "inputs": ["入力データ/書類1", "入力データ/書類2"],
  "outputs": ["成果物1", "成果物2"],
  "constraints": ["制約条件1", "制約条件2"],
  "exceptions": ["例外ケース1", "例外ケース2"],
  "success_criteria": ["完了条件1", "完了条件2"]
}"""


def run(client: anthropic.Anthropic, requirement: str) -> dict:
    """Analyze business requirement and return structured analysis."""
    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=4096,
        thinking={"type": "adaptive"},
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"以下の業務要件を分析してください：\n\n{requirement}",
            }
        ],
    )

    text = next(b.text for b in response.content if b.type == "text")

    json_match = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
    if json_match:
        return json.loads(json_match.group(1))

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"raw_analysis": text, "requirement": requirement}
