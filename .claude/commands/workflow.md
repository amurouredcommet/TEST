業務フロー作成AIチームを使って、指定された要件の業務フローを作成します。

## 手順

1. `$ARGUMENTS` を業務フローの要件として使用します。
   - 引数がない場合は、AskUserQuestion ツールで要件を質問してください。

2. 以下のコマンドを実行して業務フローを生成します：
   ```
   python main.py --requirement "<要件>"
   ```
   - 出力ファイルを指定する場合： `python main.py --requirement "<要件>" --output workflow.md`

3. 生成された業務フロー文書をユーザーに提示してください。

## チーム構成

- **Manager**: 全体オーケストレーション（tool use）
- **Business Analyst**: 要件分析（ステークホルダー・入出力・制約）
- **Process Designer**: フロー設計（ステップ・判断分岐・並行処理）
- **Documenter**: Markdown文書作成

## 実行例

```
/workflow 新規顧客オンボーディングプロセス
/workflow 社員の有給休暇申請から承認・システム反映までのフロー
/workflow 購買発注から納品検収までのプロセス
```
