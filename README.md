# balls_wrinkle_count

胡桃画像を題材に、古典的な画像処理による線の検出と計数を学ぶ教育用プロジェクトです。ノイズ・照明補正、二値化、モルフォロジー、細線化、線の追跡を扱います。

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

[画像処理の教科書編](docs/tutorial/README.md) と [設定ガイド](docs/reference/code-guide.md) も参照してください。

高解像度画像の細かな模様が誤検出される場合は、`--adaptive` で検出スケールと閾値を調整できます。

```powershell
.\.venv\Scripts\python.exe scripts/count_wrinkles.py data/walnut.jpg --adaptive
```

## 制限事項

- 対象は胡桃画像です。顔画像には対応していません。
- 推定本数は画像上の線に基づき、実際の皺の本数を保証しません。
- 実画像での精度は未検証です。
