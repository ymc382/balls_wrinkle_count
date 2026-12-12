# balls_wrinkle_count

胡桃画像を対象に、ローカルの古典的画像処理で皺の検出・計数を検証するプロジェクトです。画像解析や顔画像への対応はまだ実装していません。

## 開発環境

Windows 64 bit、Python 3.14.11、Python 標準の venv と pip を使用します。プロジェクト専用 `.venv` は標準 venv で準備済みで、pip 26.3 が利用できます。新規作成の例は次のとおりです。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip --version
```

`requirements.in`、`requirements-dev.in`、`requirements-notebook.in` に用途別の直接依存関係を記載しています。依存関係はまだインストールしておらず、推移依存関係を含む固定ファイルも未作成です。公式セキュリティ情報および TLS クライアント・OS 証明書ストアを確認した後、必要な依存関係を解決・固定し、Windows 向け互換性と脆弱性を検証します。

## フォルダ

- `data/`: ローカルデータ。Git 管理対象外。
- `docs/`: 画像処理技術やコードの解説。関連画像は `docs/assets/`。
- `notebooks/`: Jupyter Notebook。
- `scripts/`: 実行スクリプト。
- `src/`: 共通実装。
- `tests/`: ローカルテスト。Git 管理対象外。

`AGENTS.md`、`doc.md`、`PLAN.md`、テスト用ファイルも Git 管理対象外です。実画像、解析結果、Notebook 出力はコミットしません。実画像の精度、ComfyUI の実機動作は未検証です。
