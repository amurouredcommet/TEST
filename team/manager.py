"""Manager agent — orchestrates the AI team to create business workflows."""

import json
import anthropic
from . import analyst, designer, documenter


TOOLS = [
    {
        "name": "run_business_analyst",
        "description": "ビジネスアナリストエージェントを起動して業務要件を分析します。ステークホルダー、入出力、制約条件などを特定します。",
        "input_schema": {
            "type": "object",
            "properties": {
                "requirement": {
                    "type": "string",
                    "description": "分析対象の業務要件の説明",
                }
            },
            "required": ["requirement"],
        },
    },
    {
        "name": "run_process_designer",
        "description": "プロセスデザイナーエージェントを起動してビジネス分析をもとに詳細な業務フローを設計します。",
        "input_schema": {
            "type": "object",
            "properties": {
                "analysis": {
                    "type": "object",
                    "description": "ビジネスアナリストの分析結果（JSON）",
                }
            },
            "required": ["analysis"],
        },
    },
    {
        "name": "run_documenter",
        "description": "ドキュメンターエージェントを起動して分析と設計をもとに業務フロー文書を作成します。",
        "input_schema": {
            "type": "object",
            "properties": {
                "analysis": {
                    "type": "object",
                    "description": "ビジネスアナリストの分析結果（JSON）",
                },
                "design": {
                    "type": "object",
                    "description": "プロセスデザイナーの設計結果（JSON）",
                },
            },
            "required": ["analysis", "design"],
        },
    },
]

SYSTEM_PROMPT = """あなたはAIチームのマネージャーです。
業務フロー作成の依頼を受け、以下の専門エージェントを適切な順序で呼び出して業務フローを作成します：

1. run_business_analyst — 要件を分析
2. run_process_designer — フローを設計
3. run_documenter — 文書を作成

必ず上記の順番で全てのツールを呼び出してください。
最後に完成した業務フロー文書を提示してください。"""


def _execute_tool(
    client: anthropic.Anthropic, tool_name: str, tool_input: dict
) -> str:
    """Execute the named specialist agent and return result as JSON string."""
    if tool_name == "run_business_analyst":
        result = analyst.run(client, tool_input["requirement"])
        return json.dumps(result, ensure_ascii=False)

    if tool_name == "run_process_designer":
        result = designer.run(client, tool_input["analysis"])
        return json.dumps(result, ensure_ascii=False)

    if tool_name == "run_documenter":
        result = documenter.run(client, tool_input["analysis"], tool_input["design"])
        return result

    return json.dumps({"error": f"Unknown tool: {tool_name}"})


class WorkflowTeamManager:
    """Orchestrates the AI team to create a business workflow document."""

    def __init__(self, api_key: str | None = None):
        self._client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()

    def create_workflow(self, requirement: str, on_progress=None) -> str:
        """
        Create a business workflow for the given requirement.

        Args:
            requirement: Description of the business process to model.
            on_progress: Optional callback(step: str, detail: str) for progress updates.

        Returns:
            Formatted Markdown workflow document.
        """
        if on_progress:
            on_progress("manager", "チームマネージャーが業務要件を受け取りました")

        messages = [
            {
                "role": "user",
                "content": f"以下の業務フローを作成してください：\n\n{requirement}",
            }
        ]

        while True:
            response = self._client.messages.create(
                model="claude-opus-4-6",
                max_tokens=8192,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
            )

            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "end_turn":
                return next(
                    b.text for b in response.content if b.type == "text"
                )

            if response.stop_reason != "tool_use":
                break

            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue

                if on_progress:
                    agent_labels = {
                        "run_business_analyst": ("analyst", "ビジネスアナリストが要件を分析中..."),
                        "run_process_designer": ("designer", "プロセスデザイナーがフローを設計中..."),
                        "run_documenter": ("documenter", "ドキュメンターが文書を作成中..."),
                    }
                    label = agent_labels.get(block.name, (block.name, f"{block.name} 実行中..."))
                    on_progress(*label)

                result = _execute_tool(self._client, block.name, block.input)

                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    }
                )

            messages.append({"role": "user", "content": tool_results})

        return "エラー: 業務フローの作成に失敗しました。"
