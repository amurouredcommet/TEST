"""Process Designer agent — designs workflow steps from analysis."""

import json
import re
import anthropic


SYSTEM_PROMPT = """あなたは熟練したプロセスデザイナーです。
ビジネスアナリストの分析結果をもとに、詳細な業務フローを設計してください。

必ず以下のJSON形式のみで回答してください（説明文は不要）:
{
  "steps": [
    {
      "id": "step_1",
      "name": "ステップ名",
      "description": "詳細説明",
      "responsible": "担当者/部門",
      "inputs": ["入力1"],
      "outputs": ["出力1"],
      "duration": "所要時間の目安",
      "type": "task|decision|start|end"
    }
  ],
  "decision_points": [
    {
      "step_id": "step_N",
      "condition": "判断条件",
      "yes_path": "YESの場合の次ステップID",
      "no_path": "NOの場合の次ステップID"
    }
  ],
  "parallel_flows": [
    {
      "description": "並行処理の説明",
      "step_ids": ["step_X", "step_Y"]
    }
  ],
  "estimated_total_duration": "全体の所要時間目安"
}"""


def run(client: anthropic.Anthropic, analysis: dict) -> dict:
    """Design workflow steps from business analysis."""
    analysis_text = json.dumps(analysis, ensure_ascii=False, indent=2)

    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=8192,
        thinking={"type": "adaptive"},
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"以下のビジネス分析をもとに、詳細な業務フローを設計してください：\n\n```json\n{analysis_text}\n```",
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
        return {"raw_design": text}
