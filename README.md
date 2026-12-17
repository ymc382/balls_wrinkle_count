# balls_wrinkle_count

金玉画像を題材に、古典的な画像処理による線の検出と計数を学ぶ教育用プロジェクトです。ノイズ・照明補正、二値化、モルフォロジー、細線化、線の追跡を扱います。

## 環境構築

Windows 64 bit と Python 3.14.11 を対象としています。Python 標準の仮想環境を作成できます。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip --version
```

実行用の依存パッケージをインストールします。Notebook を使う場合は、代わりに `requirements-notebook.in` を指定してください。

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -c constraints-win64-py314.txt -r requirements.in
```

## 実行方法

カラーの JPEG または PNG を指定します。結果には皺の推定本数と、比較用の連結成分数が含まれます。

```powershell
.\.venv\Scripts\python.exe scripts/count_wrinkles.py data/walnut.jpg
.\.venv\Scripts\python.exe scripts/count_wrinkles.py data/walnut.jpg --roi 20 20 200 160 --overlay-dir data/results
```

処理の中間結果は [Notebook](notebooks/01_wrinkle_analysis.ipynb) で確認できます。Notebook 用の依存パッケージを入れた環境で、リポジトリのルートから JupyterLab を起動します。

```powershell
.\.venv\Scripts\jupyter-lab.exe --ip=127.0.0.1
```

[画像処理の技術解説](docs/tutorial/README.md) と [設定ガイド](docs/reference/code-guide.md) も参照してください。

高解像度画像の細かな模様が誤検出される場合は、`--adaptive` で検出スケールと閾値を調整できます。

```powershell
.\.venv\Scripts\python.exe scripts/count_wrinkles.py data/walnut.jpg --adaptive
```

## 制限事項

- 対象は金玉画像です。顔画像には対応していません。
- 推定本数は画像上の線に基づき、実際の皺の本数を保証しません。
- 実画像での精度は未検証です。

## ComfyUI による比較用スタイル変換

ローカル ComfyUI と SD 1.5 チェックポイントを使い、img2img を別工程として実行できます。標準ノードのみを使い、既定モデルは `v15PrunedEmaonly_v15PrunedEmaonly.safetensors` です。生成変換は皺を消したり追加したりするため、計数結果の比較は参考値です。匿名化も保証しません。

ComfyUI をカスタムノードと API ノードを無効にしてループバックで起動します。次の例は ComfyUI の専用仮想環境を使用します。コマンドは ComfyUI のインストール先で実行してください。既に別の設定で起動しているサーバーには画像を送らないでください。新しい環境の `models/checkpoints` に既存の SD 1.5 チェックポイントを配置するか、ComfyUI の `--extra-model-paths-config` で保存先を指定してください。

```powershell
.\.venv\Scripts\python.exe main.py --listen 127.0.0.1 --port 8188 --disable-all-custom-nodes --offline
```

別の PowerShell で本プロジェクトのルートから実行します。送信先は `127.0.0.1` に固定され、プロキシとリダイレクトは使用しません。

```powershell
.\.venv\Scripts\python.exe scripts/comfyui_compare.py data/walnut.jpg --seed 42 --denoise 0.3
```

コマンドは処理をキューに登録し、ジョブ ID と設定を表示します。完了やエラーはローカル ComfyUI の画面で確認してください。入力は ComfyUI の `input`、結果は `output` に保存され、失敗時も入力が残ることがあります。不要になった本作業のファイルは手動で管理してください。結果の PNG は通常の CLI に指定して解析できます。生成結果が元画像と異なるため、同一座標のマスクや皺が維持されるとは限りません。

`--checkpoint`、`--seed`、`--denoise`、`--port` を指定できます。モデルは既存のローカルファイルを使用し、新規取得は行いません。モデル、seed、denoise と出力を記録して比較してください。

## ComfyUI の画面で使うワークフロー

金玉の虹色・漫画風・印象派風・キュビスム風変換と、ラフをアニメ風に仕上げるワークフローを用意しています。モデルと入力画像の準備から実行・調整までの手順は [ワークフローの使い方](workflows_comfyui/README.md) を参照してください。

## ライセンス

このプロジェクトの自作コード（Notebook のコードセルを含む）は [MIT ライセンス](LICENSE) で提供します。著作権表示は `Copyright (c) 2026 ymc382` です。

ブログや解説の本文、画像・図版、サンプルデータ、解析結果、第三者の素材は、この MIT ライセンスの対象外です。
