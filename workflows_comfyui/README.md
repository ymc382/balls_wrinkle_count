# ComfyUI ワークフローの使い方

このフォルダーの JSON は ComfyUI の画面で読み込むワークフローです。各ワークフローは `Load Image` → `VAE Encode` → `KSampler` → `VAE Decode` → `Save Image` に ControlNet を組み合わせた img2img で、追加カスタムノードや外部 API は使いません。モデルと元画像を指定してから実行します。

## 準備

1. SD 1.5 系のチェックポイント（モデル、CLIP、VAE を含む `.safetensors`）を用意し、ComfyUI のインストール先にある `models/checkpoints` に置きます。金玉には絵画向け、イラストにはアニメ向けの SD 1.5 系が使えます。モデルの配布条件を確認してください。
2. モデルを追加した後、ComfyUI を再起動してください。SDXL や他のモデル形式では、以下の設定がそのまま適切とは限りません。
3. PowerShell で ComfyUI のインストール先に移動してから次を実行し、[ローカル画面](http://127.0.0.1:8188)を開きます。

```powershell
.\.venv\Scripts\python.exe main.py --listen 127.0.0.1 --port 8188 --disable-all-custom-nodes --offline
```

4. ComfyUI の画面へ JSON をドラッグ＆ドロップするか、Workflow の Open から開きます。`1. SD 1.5 checkpoint` で用意したモデルを、`2. Load input image` で入力画像を選びます。`Queue` を押すと実行します。表示は ComfyUI のバージョンで多少異なる場合があります。
5. 完了後、`8. Save result` でプレビューできます。結果は ComfyUI の `output` に保存され、画面で読み込んだ画像は `input` に残ります。画像やワークフロー内のプロンプトの扱いに注意してください。

入力はまず長辺 512 px 程度、縦横それぞれ 8 の倍数を推奨します。VAE により 8 の倍数でない端は切り落とされる場合があります。大きい画像は VRAM 不足になる場合があります。ワークフローに `2b. Resize input` がある場合はその倍率が適用されます。

## ControlNet の準備と調整

全ワークフローは SD 1.5 用の ControlNet モデルが別途必要です。次の配布元から fp16 の `.safetensors` を取得し、ComfyUI の `models/controlnet` にそれぞれ指定の名前で保存してください。モデルを置いた後は ComfyUI を再起動し、`ControlNet model (SD 1.5)` で対応するモデルを選択します。

- 金玉などの写真向け：[Canny](https://huggingface.co/lllyasviel/control_v11p_sd15_canny/blob/main/diffusion_pytorch_model.fp16.safetensors) → `control_v11p_sd15_canny_fp16.safetensors`
- ラフイラスト向け：[Scribble](https://huggingface.co/lllyasviel/control_v11p_sd15_scribble/blob/main/diffusion_pytorch_model.fp16.safetensors) → `control_v11p_sd15_scribble_fp16.safetensors`

どちらも約 723 MB です。異なる種類や SDXL 用モデルでは期待どおりに動きません。写真向けは標準 Canny ノードで輪郭を抽出します。ラフ向けは白地に黒い線の画像を反転して Scribble に渡すため、白または明るい背景に濃い線で描いた画像を使ってください。薄い線や色付き背景は反転後も背景が残り、構図をうまく拾えない場合があります。

`ControlNet strength` の `strength` は写真向けは 0.7 または 0.9、ラフ向けは 0.8 が既定です。線をより重視するなら 0.9～1.0、変換が窮屈なら 0.4～0.6 を試してください。`denoise` が低いほど元画像に近く、高いほど描き直されやすくなります。Canny の線が細部を拾いすぎる場合はしきい値を上げてください。ControlNet は構図を誘導しますが、輪郭や皺の完全な保存は保証しません。

## 共通の調整と困ったとき

- `seed` が同じで他の条件も同じなら再現の目安になります。別の結果を試すときは変更します。GPU やソフトウェアの差で完全一致しない場合があります。
- `steps` は既定 25、`cfg` はワークフローにより 5.5 または 7 です。描画時間や品質を見ながら調整してください。
- モデル一覧が空の場合は配置場所と SD 1.5 のチェックポイントであることを確認し、ComfyUI を再起動してください。VAE が含まれないチェックポイントには別の VAE の設定が必要です。
- メモリ不足の場合は入力画像を小さくしてください。元画像はコピーして残しておくと比較できます。

## 虹色のゲーミング金玉

[01_rainbow.json](01_rainbow.json) は、元の金玉の形と背景を保ちながら虹色に光らせる設定です。PC やキーボードなどのモチーフは指定していません。入力画像を `2b. Resize input` で縮小し、`denoise` 0.45 で変換します。既定の倍率 0.5 は 1536×1024 の入力を 768×512 にする例です。別の大きさの画像では倍率を調整してください。結果画像は縮小後の大きさになります。

変化が弱ければ `denoise` を 0.05 ずつ上げ、金玉の形が崩れる場合は下げてください。生成モデルは殻の皺を変えるため、細部の保持は保証されません。

## 漫画風・印象派風・キュビスム風

- [漫画風](02_manga.json)：白黒のインク線と網点を指定します。既定の `denoise` は 0.40 です。
- [印象派風](03_impressionism.json)：元の色と構図を保ちつつ油絵の筆跡を指定します。既定は 0.42 です。
- [キュビスム風](04_cubism.json)：元の輪郭に沿う幾何学的な面を指定します。既定は 0.45 です。

いずれも画面に JSON を読み込み、`1. SD 1.5 checkpoint` で DreamShaper 8、`2. Load input image` で元画像を選び、`Queue` を押します。出力は ComfyUI の `output` に保存されます。

`2b. Resize input` の `scale_by` は 0.5 が既定で、1536×1024 の入力を 768×512 にします。異なる画像では倍率を調整してください。縮小しない場合は 1.0 にします。出力は縮小後の大きさです。`denoise` は低くすると元画像に近づき、高くすると画風が強くなる一方で形も変わりやすくなります。漫画・印象派・キュビスムの 3 種類は新しい人物や絵画の構図が現れにくいよう、ControlNet の強さを 0.9、cfg を 5.5 にしています。変化が弱い場合は `denoise` を 0.05 ずつ上げ、別の人物や構図が出たら下げてください。線の保持と画風の強さにはトレードオフがあり、モデルと画像によって結果は異なります。

## 能美クドリャフカのラフをイラストにする

[05_kudryavka_sketch.json](05_kudryavka_sketch.json) は、『リトルバスターズ！』の能美クドリャフカを想定した img2img です。ComfyUI で JSON を開き、`1. Anime SD 1.5 checkpoint` で MeinaMix V5.1 Baked VAE を選択して、`2. Load your rough sketch` から落書きを読み込み、`Queue` を押します。既定モデルが見つからない場合は、選択欄で実際のファイル名を選んでください。入力画像は自動で縮小しないため、最初は縦横が 8 の倍数で長辺 512～768 px 程度の画像を推奨します。

`3. Positive prompt` にキャラクター名と銀髪・青い目・白い帽子の特徴を記載しています。ラフの服装やポーズに合わせて、服装・構図などを追記できます。既定の `denoise` は 0.65 です。ラフから変わりすぎる場合は 0.4～0.55、仕上がりの変化が弱い場合は 0.7～0.8 を試してください。`seed` を変えると別の結果を試せます。

ControlNet を使っても元絵の線やキャラクターの細部は完全には固定されず、モデルが名前を十分に理解しない場合もあります。出力は `output` に、読み込んだラフは `input` に保存されます。

## ゲーミング・漫画用 LoRA

[虹色のゲーミング金玉](01_rainbow.json) と [漫画風](02_manga.json) は `Style LoRA (adjust strength)` ノードを使います。それぞれ `rainbow.safetensors` と `animeoutlineV4_16.safetensors` を ComfyUI の `models/loras` に配置し、ComfyUI を再起動した後、ノードの一覧で選択してください。`1. SD 1.5 checkpoint` は DreamShaper 8 を選びます。LoRA は checkpoint 欄では選択しません。

LoRA の `strength_model` と `strength_clip` はどちらも 0.5 が既定です。画風が弱ければ少しずつ上げ、人物や余計なものが現れる場合は下げてください。両方を 0 にすると LoRA の影響を外して比較できます。モデルの配布条件は各配布元で確認してください。
