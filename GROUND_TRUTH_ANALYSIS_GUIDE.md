# Ground Truth分析ガイド

## 概要

Ground Truth分析は、元画像と処理済み画像のブロックレベル（8×8ピクセル）での詳細な比較を行い、空間的な品質劣化パターンを分析する機能です。

## 特徴

- **高速・メモリ効率的**: SQLiteデータベースから直接分析（大規模CSVファイル不要）
- **詳細なメトリクス**: 30種類以上のブロックレベル品質指標
- **空間分布分析**: 画像の境界部vs中央部での劣化パターンの違いを自動分析
- **自動化**: フォルダ検出、パス設定が全て自動

---

## このデータの用途

### 1. LFV（局所破綻）の証明 🔬 **【メイン用途】**

**目的**: SSIM≥0.95でも、ブロックレベルでは劣化が発生していることを証明

**LFVとは**:
- **Local Failure Verification（局所破綻検証）**
- 「構造的類似度は高いのに、局所的メトリクスが破綻している逆説的現象」
- 人間の目には気づきにくいが、計測すると品質劣化が検出される

**使い方**:

**Step 1**: `spatial_distribution_detailed.csv`から高SSIMブロックを確認
```python
df = pd.read_csv('spatial_distribution_detailed.csv')
high_ssim_blocks = df[df['local_ssim'] >= 0.95]
```

**Step 2**: GUIで「LFV（局所破綻）ブロック抽出」を実行
- 自動的にLFV条件に該当するブロックを抽出
- `lfv_blocks.csv`と`lfv_summary.csv`が生成される

**Step 3**: 結果を分析
- `lfv_summary.csv`で全体統計を確認
- `lfv_blocks.csv`で個別ブロックの劣化パターンを分析

**LFV検出の多因子的アプローチ**:
```
SSIM ≥ 0.95（構造的には非常に良好）
  かつ
以下のいずれかの劣化:
  - アーティファクト増加
  - ノイズ増加
  - リンギング増加
  - テクスチャ劣化
  - シャープネス低下
  - エッジ劣化
```

**論文での記載例（自動抽出結果を使用）**:
```
「29,769,728ブロック中、68,451ブロック（0.23%）がLFVと判定された。
 これらはSSIM≥0.95を示しながらも、ブロックレベルで平均8.2の
 アーティファクト増加が観測された。境界部のLFV発生率は3.2%で、
 中央部（0.18%）の17.8倍であり、境界部での処理不安定性が示唆された。

 この結果は、SSIMが高品質を示す一方で、ブロックレベルでは
 劣化が進行している逆説的現象（LFV）を定量的に実証している。」
```

---

### 2. 空間的な劣化パターンの分析 📊

**目的**: 画像の「どこ」が劣化しやすいかを分析

**使い方**:
- `spatial_distribution_analysis.csv`で境界部vs中央部を比較
- 例: 境界部の方がアーティファクトが多い
- 例: 中央部の方がシャープネスが低下している

**分析例**:
```csv
model_id,image_id,block_type,avg_delta_artifact_block,avg_delta_sharpness
model_A,img001,boundary,5.2,-2.1
model_A,img001,center,2.3,-3.5
```
→ 境界部はアーティファクトが多く、中央部はシャープネス低下が顕著

**論文での記載例**:
```
「境界部ブロック（512個）の平均アーティファクト値は5.2で、
 中央部ブロック（15,872個）の2.3に比べて2.26倍高かった。
 これは、画像処理が境界部で不安定になる傾向を示唆する。」
```

---

### 3. 画像処理アルゴリズムの評価 ⚙️

**目的**: どのモデルが「何を」改善/劣化させているか評価

**使い方**:
- 複数のモデル（例: model_A, model_B）の`delta_*`を比較
- どのメトリクスが改善されているか
- どのメトリクスが劣化しているか

**比較例**:
```
model_A: エントロピー↑、ノイズ↓、シャープネス↓↓
model_B: エントロピー→、ノイズ→、シャープネス↓
```
→ model_Bの方がバランスが良い

**論文での記載例**:
```
「model_Aは平均SSIM 0.92だが、シャープネスが18%低下。
 model_Bは平均SSIM 0.89だが、シャープネス低下は8%に抑制。
 SSIMだけでは捉えられない品質の違いが明らかになった。」
```

---

### 4. ヒートマップ生成 🗺️

**目的**: 視覚的に品質分布を表示

**使い方**:
- `spatial_distribution_detailed.csv`から`row`, `col`, `delta_*`を読み取り
- 128×128グリッド（または実際のサイズ）でヒートマップ作成
- どの領域が劣化しているか一目で分かる

**用途**:
- 論文の図表
- プレゼンテーション資料
- 異常領域の特定

---

### 5. 特定ブロックの詳細調査 🔍

**目的**: 異常なブロックを特定して原因を調査

**使い方**:
```python
# SSIM高いのに大きく劣化しているブロックを探す
import pandas as pd
df = pd.read_csv('spatial_distribution_detailed.csv')
anomalies = df[(df['local_ssim'] >= 0.95) &
               (df['delta_artifact_block'] > 10)]
```
→ 該当ブロックの座標から実際の画像を確認

---

### 6. 論文の実験データ 📝

**目的**: 定量的な評価結果を論文に記載

**使用例**:
- **表**: 各モデルの境界部/中央部での平均メトリクス変化
- **グラフ**: 各メトリクスの分布ヒストグラム
- **統計分析**: t検定、分散分析などによる有意差検定
- **相関分析**: SSIMと各メトリクスの相関係数

---

## まとめ：主な目的

このGround Truth分析データは、**「SSIMなどの全体メトリクスでは見えない、ブロックレベルの詳細な品質変化」**を分析するために使います。

特に重要なのは：
- ✅ **LFV理論の実証**: 「高いSSIMでも局所的には劣化している」という矛盾を定量的に証明
- ✅ **空間パターンの発見**: 境界部vs中央部など、位置による劣化傾向の違いを分析
- ✅ **モデル比較**: 全体メトリクスでは分からない、詳細な品質特性の違いを明らかにする

---

## クイックスタート：作成されるファイル一覧

### Step 1: データインポート実行時
```
ground_truth_analysis_YYYYMMDD_HHMMSS/
└── ground_truth_analysis.db          # 全メトリクスを含むデータベース
```

### Step 2: 空間分布分析実行時（デフォルト・推奨）
```
ground_truth_analysis_YYYYMMDD_HHMMSS/
├── ground_truth_analysis.db                  # 既存
└── spatial_distribution_analysis.csv         # ← 新規（集計結果のみ、数MB）
```
**詳細CSVは作成されません**（チェックボックスなしの場合）

### Step 2（オプション）: 詳細CSVもエクスポートした場合
```
ground_truth_analysis_YYYYMMDD_HHMMSS/
├── ground_truth_analysis.db                  # 既存
├── spatial_distribution_detailed.csv         # ← 新規（全29M行、~20GB）※チェック時のみ
└── spatial_distribution_analysis.csv         # ← 新規（集計結果、数MB）
```

### Step 3: LFVブロック抽出実行時
```
ground_truth_analysis_YYYYMMDD_HHMMSS/
├── ground_truth_analysis.db                  # 既存
├── spatial_distribution_analysis.csv         # 既存
├── lfv_blocks.csv                            # ← 新規（LFVブロック詳細）
└── lfv_summary.csv                           # ← 新規（LFV統計サマリー）
```
**注**: LFVブロック抽出はSQLiteから直接実行されます。詳細CSVは不要です。

**重要**: 中間CSVファイル（`local_metrics_comparison.csv`、`spatial_distribution_detailed.csv`）はデフォルトで作成されません。

---

## GUIの設定項目

### Ground Truthタブの入力設定

#### 1. Ground Truth Data Root Dir 📁 **（唯一の必須設定）**

**設定内容**: 分析対象の画像データフォルダ

**例**:
```
C:/Users/a9515/Desktop/datatest/upscayl_png_high-fidelity-4x_2x/detailed_20251115_060653
```

**フォルダ構造**:
```
detailed_20251115_060653/
├── images_base/              # 元画像フォルダ（必須）
│   ├── 00000001_000.png
│   ├── 00000002_000.png
│   └── ...
├── model_name_1/             # 分析結果フォルダ
│   ├── 00000001_000/
│   │   ├── analysis_results.json
│   │   └── p6_local_quality_data.csv
│   └── 00000002_000/
│       └── ...
├── 00000001_000.png          # AI処理後画像（直下に配置）
├── 00000002_000.png
└── ...
```

**設定方法**:
1. `Browse...`ボタンをクリック
2. `detailed_YYYYMMDD_HHMMSS`フォルダを選択

---

#### 2. Ground Truth DB Path 🗄️ **（自動設定）**

**内容**: SQLiteデータベースファイルのパス

**初期値**: `ground_truth_analysis.db`

**インポート後の自動更新**:
```
ground_truth_analysis_20251117_213421/ground_truth_analysis.db
```

**操作**: 通常は触らない（自動で更新される）

---

#### 3. Local Metrics CSV Path 📄 **（自動設定・オプション）**

**内容**: ローカルメトリクスCSVの出力先

**用途**:
- 新しいワークフローでは**不要**
- 外部ツールでの分析用にエクスポートしたい場合のみ使用

**操作**: 通常は触らない

---

#### 4. Analysis Output Dir 📂 **（自動設定）**

**内容**: 分析結果の出力フォルダ

**インポート後の自動更新**:
```
ground_truth_analysis_20251117_213421/
```

**操作**:
- 通常は自動検出されるため設定不要
- 複数の分析結果がある場合、手動で選択可能

---

## 操作手順

### 初めて使う場合

#### Step 1: データインポート

1. **Ground Truthタブ**を開く
2. **Ground Truth Data Root Dir**に`detailed_*`フォルダを設定
   - `Browse...`ボタンで選択
3. **「グラウンドトゥルースデータインポート」**ボタンをクリック

**処理内容**:
- 全画像のブロックレベル分析（8×8ピクセル単位）
- 30種類以上のメトリクス計算
  - SSIM、エントロピー、コントラスト、シャープネス
  - テクスチャ、ノイズ、エッジ、アーティファクト
  - 周波数比率、リンギングなど
- SQLiteデータベースに保存

**所要時間**: 画像数・サイズに依存（数分〜数十分）

**出力**:
```
ground_truth_analysis_YYYYMMDD_HHMMSS/
├── ground_truth_analysis.db          # メインデータベース
└── （後続の分析結果がここに追加される）
```

---

#### Step 2: 空間分布分析

**実行前の設定**:
- **□ 詳細CSVファイルを生成** チェックボックス（黄色背景）
  - **チェックなし（推奨）**: 集計結果のみ生成（高速・省ディスク・20GB節約）
  - **チェックあり**: 全29M行の詳細データも生成（デバッグ・詳細確認用、~20GB）

**実行手順**:
1. チェックボックスを確認（通常はチェックなしでOK）
2. **「空間分布分析を実行 (SQLite直接・高速)」**ボタンをクリック
3. 確認ダイアログで**「はい」**を選択

**処理内容**:
- SQLiteから直接データ読み取り（CSVエクスポート不要）
- 差分メトリクス計算（処理済み - 元画像）
- 空間分類（境界部 vs 中央部）
- 統計分析（平均値、ブロック数など）

**所要時間**:
- チェックなし: 数分（カウントのみ、高速）
- チェックあり: 10〜30分（20GB書き込み）

**作成されるファイル（デフォルト・チェックなし）**:

1. **`spatial_distribution_analysis.csv`** - 集計結果（必ず生成）
   - **サイズ**: 小さい（数百KB〜数MB）
   - **用途**: 概要把握、境界部と中央部の劣化パターン比較
   - **主なカラム**:
     - `model_id`, `image_id`: 識別情報
     - `block_type`: `boundary` or `center`
     - `avg_delta_*`: 各メトリクスの平均差分値
     - `block_count`: ブロック数

**追加ファイル（チェックありの場合のみ）**:

2. **`spatial_distribution_detailed.csv`** - 全ブロックの詳細データ（オプション）
   - **サイズ**: 大きい（~20GB、約29M行）
   - **用途**: 詳細な分析、ヒートマップ生成、特定ブロックの調査
   - **主なカラム**:
     - `model_id`, `image_id`, `row`, `col`: 識別情報
     - `block_type`: `boundary`（境界部）または`center`（中央部）
     - `local_ssim`: ブロックレベルSSIM値
     - `delta_*`: 差分メトリクス（処理済み - 元画像）
       - `delta_entropy`, `delta_artifact_block`, `delta_contrast`
       - `delta_sharpness`, `delta_texture`, `delta_noise`
       - `delta_edges`, `delta_artifact_ringing`
       - `delta_low_freq_ratio`, `delta_high_freq_ratio`
     - `*_original_block`: 元画像の各メトリクス値
     - `pixel_y_start`, `pixel_x_start`, `pixel_y_end`, `pixel_x_end`: ピクセル座標

**出力先（デフォルト）**:
```
ground_truth_analysis_YYYYMMDD_HHMMSS/
├── ground_truth_analysis.db                  # 既存（インポート時作成）
└── spatial_distribution_analysis.csv         # ← 新規作成（集計結果のみ）
```

**出力先（チェックありの場合）**:
```
ground_truth_analysis_YYYYMMDD_HHMMSS/
├── ground_truth_analysis.db                  # 既存（インポート時作成）
├── spatial_distribution_detailed.csv         # ← 新規作成（大、~20GB）
└── spatial_distribution_analysis.csv         # ← 新規作成（小）
```

**ログ出力の意味**:
- `Counting blocks (detailed CSV export skipped)...` → 詳細CSVをスキップ（推奨・高速）
- `⚠️ Detailed CSV export enabled...` → 詳細CSVも生成中（時間かかる）

**重要**: デフォルトでは詳細CSVは作成されません。LFVブロック抽出はSQLiteから直接実行するため、詳細CSVは不要です。

---

#### Step 3: LFV（局所破綻）ブロック抽出

1. **「LFV（局所破綻）ブロック抽出」**ボタンをクリック（赤色背景）
2. 確認ダイアログで**「はい」**を選択

**処理内容**:
- **SQLiteデータベースから直接**LFVブロックを抽出（メモリ効率的）
- 詳細CSV（`spatial_distribution_detailed.csv`）は**不要**
- LFVの定義: **「SSIM≥0.955なのに、ブロックレベルで劣化している逆説的破綻」**

**LFV検出条件**:
```
条件1: SSIM ≥ 0.95 （構造的類似度は非常に高い）
     AND
条件2: 以下のいずれかの劣化が検出される（多因子的検出、Delta基準のみ）

【Delta基準】（処理による変化量）
- アーティファクト増加 (delta_artifact_block > 4.38)
- ノイズ増加 (delta_noise > 0.0009)
- リンギング増加 (delta_artifact_ringing > 6.52)
- テクスチャ劣化 (delta_texture > 4.65)
- シャープネス低下 (delta_sharpness < -556.6)
- エッジ劣化 (delta_edges < -4.74)

※絶対値基準は削除されました（処理による変化のみを検出）
```

**所要時間**: 数秒〜数分

**作成されるファイル**:

1. **`lfv_blocks.csv`** - LFVブロックの詳細データ
   - **内容**: LFVと判定された全ブロックの詳細情報
   - **用途**:
     - どのブロックがLFVか特定
     - 座標から実際の画像領域を確認
     - 詳細な劣化パターン分析
   - **主なカラム**:
     - `model_id`, `image_id`, `row`, `col`
     - `local_ssim`: ブロックSSIM値
     - `block_type`: `boundary` or `center`
     - `delta_*`: 各メトリクスの差分値
     - `*_original_block`: 元画像の各メトリクス値

2. **`lfv_summary.csv`** - LFV統計サマリー
   - **内容**: LFV検出結果の統計サマリー
   - **用途**: 論文の表、統計分析
   - **主な項目**:
     - `total_blocks`: 総ブロック数
     - `lfv_blocks`: LFVブロック数
     - `lfv_rate_percent`: LFV発生率（%）
     - `boundary_lfv`: 境界部のLFV数
     - `center_lfv`: 中央部のLFV数
     - `boundary_lfv_rate_percent`: 境界部LFV率
     - `center_lfv_rate_percent`: 中央部LFV率
     - `boundary_bias_ratio`: 境界部への偏り（倍率）
     - 各種閾値パラメータ

**出力先**:
```
ground_truth_analysis_YYYYMMDD_HHMMSS/
├── ground_truth_analysis.db                  # SQLiteから直接読み取り
├── spatial_distribution_analysis.csv         # （参照のみ、LFV抽出には不要）
├── lfv_blocks.csv                            # ← 新規作成（LFV詳細データ）
└── lfv_summary.csv                           # ← 新規作成（LFV統計サマリー）
```

**注**: `spatial_distribution_detailed.csv`（20GB）は不要です。SQLiteから直接抽出します。

**統計出力例**:
```
LFV Detection Results:
==================================================
Total Blocks:     29,769,728
LFV Blocks:       68,451 (0.23%)
Non-LFV Blocks:   29,701,277 (99.77%)

Spatial Distribution of LFV:
  Boundary LFV:   16,384 (23.94%)
  Center LFV:     52,067 (76.06%)

LFV Rate by Region:
  Boundary LFV Rate: 3.20% (16,384/512,000)
  Center LFV Rate:   0.18% (52,067/29,257,728)
  Boundary Bias Ratio: 17.8x
  → Strong boundary bias detected! (境界部に17.8倍集中)
```

**論文での使用例**:
```
「29,769,728ブロック中、68,451ブロック（0.23%）がLFVと判定された。
 これらはSSIM≥0.95を示しながらも、ブロックレベルで平均8.2の
 アーティファクト増加が観測された。境界部のLFV発生率は3.2%で、
 中央部（0.18%）の17.8倍であり、境界部での処理不安定性が示唆された。」
```

---

### 2回目以降（既にインポート済み）

**何も設定不要！**

1. **「空間分布分析を実行」**ボタンをクリック
2. 最新の`ground_truth_analysis_*`フォルダが自動検出される
3. 確認ダイアログで**「はい」**を選択

---

## 新しいワークフロー（SQLiteベース）

### 従来の方法（非推奨）

```
データベース
  ↓ エクスポート (40分+、5GB+)
29M行CSV
  ↓ 差分計算 (数分、5GB+)
差分CSV
  ↓ 空間分析 (数分)
結果
```

**問題点**:
- 巨大なCSVファイル（数GB）を作成
- メモリ大量消費
- ディスク容量圧迫
- 処理時間が長い

---

### 新しい方法（推奨）✨

```
データベース
  ↓ 直接SQL分析 (数分、メモリ効率的)
結果
```

**メリット**:
- ✅ **高速**: CSVエクスポート不要
- ✅ **メモリ効率的**: チャンク処理で100,000行ずつ処理
- ✅ **ディスク節約**: 中間CSVファイル不要
- ✅ **自動化**: ワンクリックで完了

---

## 出力ファイルの説明

### 1. spatial_distribution_analysis.csv

**内容**: 画像・モデルごとの境界部/中央部の平均値

**カラム**:
- `model_id`: モデル名
- `image_id`: 画像ID
- `block_type`: `boundary`（境界部）または`center`（中央部）
- `avg_delta_*`: 各メトリクスの平均差分値
  - `avg_delta_entropy`: エントロピー変化
  - `avg_delta_artifact_block`: ブロックアーティファクト変化
  - `avg_delta_contrast`: コントラスト変化
  - `avg_delta_sharpness`: シャープネス変化
  - `avg_delta_texture`: テクスチャ変化
  - `avg_delta_noise`: ノイズ変化
  - `avg_delta_edges`: エッジ変化
  - `avg_delta_artifact_ringing`: リンギング変化
  - `avg_delta_low_freq_ratio`: 低周波比率変化
  - `avg_delta_high_freq_ratio`: 高周波比率変化
- `block_count`: ブロック数

**用途**: 境界部と中央部の劣化傾向の比較

**サンプル**:
```csv
model_id,image_id,block_type,avg_delta_entropy,avg_delta_contrast,...,block_count
model_A,img001,boundary,-0.15,2.3,...,512
model_A,img001,center,-0.08,1.1,...,15872
```

---

### 2. spatial_distribution_detailed.csv

**内容**: 全ブロックの詳細データ

**カラム**:
- `model_id`: モデル名
- `image_id`: 画像ID
- `row`, `col`: ブロック座標
- `block_type`: `boundary` or `center`
- `local_ssim`: ブロックレベルSSIM値
- `delta_*`: 各メトリクスの差分値（処理済み - 元画像）
- `*_original_block`: 元画像の各メトリクス値
- `pixel_y_start`, `pixel_x_start`, `pixel_y_end`, `pixel_x_end`: ピクセル座標

**用途**:
- 詳細な空間パターン分析
- ヒートマップ生成
- 特定ブロックの調査

**サンプル**:
```csv
model_id,image_id,row,col,block_type,local_ssim,delta_entropy,...
model_A,img001,0,0,boundary,0.95,-0.12,...
model_A,img001,0,1,boundary,0.96,-0.10,...
model_A,img001,1,1,center,0.98,-0.05,...
```

---

## データベーススキーマ

### global_comparison_metrics テーブル

**内容**: 画像全体レベルのメトリクス

**主なカラム**:
- `model_id`, `image_id`
- `global_ssim`, `global_psnr`, `global_ms_ssim`
- `global_lpips`, `global_dists`
- `original_image_path`, `processed_image_path`

---

### local_comparison_metrics テーブル

**内容**: ブロックレベルのメトリクス（メインテーブル）

**主なカラム**:
- `model_id`, `image_id`, `row`, `col`
- `local_ssim`
- `pixel_y_start`, `pixel_x_start`, `pixel_y_end`, `pixel_x_end`
- `entropy_original_block`, `entropy_processed_block`
- `artifact_block_original_block`, `artifact_block_processed_block`
- `contrast_original_block`, `contrast_processed_block`
- `sharpness_original_block`, `sharpness_processed_block`
- `texture_original_block`, `texture_processed_block`
- `noise_original_block`, `noise_processed_block`
- `edges_original_block`, `edges_processed_block`
- `artifact_ringing_original_block`, `artifact_ringing_processed_block`
- `low_freq_ratio_original_block`, `low_freq_ratio_processed_block`
- `high_freq_ratio_original_block`, `high_freq_ratio_processed_block`

**レコード数**: 画像数 × ブロック数（例: 1,817画像 × 16,384ブロック = 29,769,728レコード）

---

## トラブルシューティング

### エラー: "Database not found"

**原因**: `ground_truth_analysis.db`が見つからない

**解決方法**:
1. 先に「グラウンドトゥルースデータインポート」を実行
2. または、Analysis Output Dirに正しいフォルダを手動設定

---

### エラー: "local_comparison_metrics table not found"

**原因**: データベースは存在するがテーブルが空

**解決方法**:
1. インポートを再実行
2. JSONファイルとimages_base/フォルダの存在を確認

---

### 処理が遅い

**原因**: 大量のデータを処理中

**対策**:
- 新しいSQLiteベースの方法を使用（自動的に使われる）
- チャンクサイズを調整したい場合：
  ```python
  python analyze_spatial_distribution_db.py --chunk_size 50000
  ```

---

### メモリ不足エラー

**原因**: 旧方式のCSVエクスポートを使用している

**解決方法**:
- 「空間分布分析を実行」ボタンを使用（新方式）
- 「ローカルメトリクスCSVをエクスポート」は使わない

---

## よくある質問（FAQ）

### Q1: 「ローカルメトリクスCSVをエクスポート」ボタンは必要？

**A**: **不要です**。新しいワークフローでは、SQLiteから直接分析するため、CSVエクスポートは必要ありません。外部ツールで使いたい場合のみ実行してください。

---

### Q2: 複数の画像セットを分析したい

**A**:
1. 各セットごとに「グラウンドトゥルースデータインポート」を実行
2. それぞれ別の`ground_truth_analysis_*`フォルダが作成される
3. 分析時に対象フォルダを選択

---

### Q3: 分析結果を削除したい

**A**: `ground_truth_analysis_YYYYMMDD_HHMMSS/`フォルダごと削除してOKです。

---

### Q4: 境界部と中央部の定義は？

**A**:
- **境界部（boundary）**: `row=0`, `row=最大行`, `col=0`, `col=最大列`のいずれか
- **中央部（center）**: 上記以外の全てのブロック

---

### Q5: 差分メトリクスの意味は？

**A**: `delta_* = 処理済み画像の値 - 元画像の値`
- **正の値**: 処理によって増加（例: delta_noise > 0 はノイズ増加）
- **負の値**: 処理によって減少（例: delta_sharpness < 0 はシャープネス低下）

---

## コマンドライン使用方法

GUIを使わず、コマンドラインから実行することも可能です：

### データインポート

```bash
python import_ground_truth_data.py \
  --root_dir "C:/Users/a9515/Desktop/datatest/.../detailed_20251115_060653" \
  --db_path "ground_truth_analysis_test/ground_truth_analysis.db"
```

### 空間分布分析（新方式）

```bash
python analyze_spatial_distribution_db.py \
  --db_path "ground_truth_analysis_20251117_213421/ground_truth_analysis.db" \
  --output_dir "ground_truth_analysis_20251117_213421"
```

### オプション: CSVエクスポート

```bash
python export_local_metrics.py \
  --db_path "ground_truth_analysis.db" \
  --output_csv_path "local_metrics.csv" \
  --chunk_size 100000
```

---

## 技術詳細

### SQLクエリによる差分計算

新しい方法では、SQLクエリで直接差分を計算します：

```sql
SELECT
  model_id,
  image_id,
  row,
  col,
  (entropy_processed_block - entropy_original_block) as delta_entropy,
  (contrast_processed_block - contrast_original_block) as delta_contrast,
  ...
FROM local_comparison_metrics
```

### 空間分類ロジック

```sql
CASE
  WHEN row <= 1 OR row >= max_row - 1 OR col <= 1 OR col >= max_col - 1
  THEN 'boundary'
  ELSE 'center'
END as block_type
```

**境界定義（2ブロック層マージン）:**
- 先頭2層: `row IN (0, 1)` または `col IN (0, 1)`
- 末尾2層: `row IN (126, 127)` または `col IN (126, 127)` (128×128グリッドの場合)
- マージン: 16ピクセル (2ブロック × 8ピクセル/ブロック)

### チャンク処理

```python
for chunk in pd.read_sql_query(query, conn, chunksize=100000):
    # 10万行ずつ処理
    chunk.to_csv(output_path, mode='a', header=False, index=False)
```

---

## 関連スクリプト

| スクリプト名 | 用途 | 備考 |
|------------|------|------|
| `import_ground_truth_data.py` | データインポート | 必須（Step 1） |
| `analyze_spatial_distribution_db.py` | 空間分布分析（SQLite） | 推奨（Step 2） |
| `extract_lfv_blocks_db.py` | LFVブロック抽出（SQLite） | **推奨（Step 3）** |
| `extract_perfect_ssim_blocks_db.py` | Perfect SSIM抽出（SQLite） | **推奨（オプション）** |
| `extract_lfv_blocks.py` | LFVブロック抽出（CSV） | 非推奨（旧） |
| `extract_perfect_ssim_blocks.py` | Perfect SSIM抽出（CSV） | 非推奨（旧） |
| `analyze_lfv_results.py` | LFV分析・可視化 | オプション |
| `export_local_metrics.py` | CSVエクスポート | オプション |
| `calculate_difference_metrics.py` | 差分計算（旧） | 非推奨 |
| `analyze_spatial_distribution.py` | 空間分析（旧） | 非推奨 |
| `check_db.py` | DB状態確認 | デバッグ用 |
| `check_schema.py` | DBスキーマ確認 | デバッグ用 |
| `create_comparison_csv.py` | グローバルメトリクスCSV | オプション |

---

## 更新履歴

- **2025-11-18**: 詳細CSV生成のオプション化 + 全分析のSQLite統一
  - **チェックボックス追加**: 詳細CSV（~20GB）生成をオプション化
  - **デフォルトで高速化**: 集計結果のみ生成、20GBディスク節約
  - **SQLiteベースLFV抽出**: 詳細CSV不要、データベースから直接抽出
  - **SQLiteベースPerfect SSIM抽出**: 20GB CSV不要、完全メモリ効率化
  - **完全SQLiteワークフロー達成**: 全ての分析がDBから直接実行可能に
  - ドキュメント更新: 新しいワークフローの詳細説明追加

- **2025-11-17**: SQLiteベースの新ワークフロー実装、LFVブロック抽出機能追加
  - SQLiteから直接分析（CSVエクスポート不要）
  - メモリ効率・処理速度の大幅改善
  - チャンク処理による大規模データ対応
  - **LFVブロック自動抽出機能**追加
    - 多因子的劣化検出アルゴリズム実装
    - 境界部バイアス分析機能
    - 統計サマリー自動生成

- **2025-11-16**: 柔軟な画像パス解決機能追加
  - 自動検出機能
  - 日本語パス対応（推奨: 英語パスに変更）

- **2025-11-15**: Ground Truth分析機能初版
