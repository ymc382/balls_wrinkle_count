# コードと設定

画像処理の原理は[教科書編](../tutorial/README.md)を参照する。

`pipeline.py` は読み込み、グレースケール化、補正、候補抽出、二値化、マスク整理と細線化を担当する。`tracing.py` は骨格の画素を受け取る。端点から分岐点までの区間を取り出し、隣接した分岐画素を一つの分岐として扱う。向きが近い区間の組を順に選んだ後、区間群の長さで最終的に残す線を決める。CLI と Notebook はどちらも `analyze` を呼ぶ。

CLI の `--settings` は、既定値から変更する項目だけを記載した JSON を受け取る。例を示す。

```json
{
  "method": "intensity",
  "denoise": "median",
  "illumination": 20,
  "closing": 3,
  "min_length": 16,
  "max_gap": 4
}
```

- `method` は `ridge` または `intensity` である。既定の暗線検出を明線検出に切り替えるには `bright` を `true` とする。
- `threshold` の範囲は 0～255 である。省略時は解析領域内の応答に大津の方法を使う。応答が閾値を超えた画素を前景とする。
- `illumination` は背景平滑化の標準偏差、`opening` と `closing` はカーネル幅、`max_gap` は接続距離である。単位は画素で、0 は処理を無効にする。
- `connectivity` は 4 または 8 である。4 近傍では斜めだけで接する骨格は切れるため、近傍の違いを比較する教材として使う。
- `erosion` と `dilation` は単独の収縮・膨張のカーネル幅である。`max_angle` は通常の接続で許す方向のずれの上限で、単位は度である。Y 字で条件を満たす組がない場合の扱いは[細線化・グラフ・計数](../tutorial/03-counting.md)に示す。

失敗した画像の `count` は JSON では `null`、CSV では空欄となる。正常なゼロとは区別される。入力がディレクトリなら JPEG と PNG を直下から読み、画像ごとに結果を出す。失敗を含むと終了コードは非ゼロとなる。結果画像は `--overlay-dir` を明示した場合にだけ保存する。
