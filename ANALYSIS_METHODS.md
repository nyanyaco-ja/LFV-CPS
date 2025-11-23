# LFV-CPS 分析方法ドキュメント

## 概要
このドキュメントでは、LFV-CPS（Loss Function Verification - Compression Parameter Study）プロジェクトで使用される画質評価メトリクスの計算方法と、空間分布分析のワークフローについて説明します。

## 関連ドキュメント

- **`LFV_INPUT_DATA_SPECIFICATION.md`**: 外部アプリ向けLFV入力データ仕様（DOI公開用、完全版）
- **`LFV_THRESHOLD_RATIONALE.md`**: 閾値の統計的根拠の詳細
- **`GROUND_TRUTH_ANALYSIS_GUIDE.md`**: グラウンドトゥルース分析の実行ガイド

## 目次
1. [メトリクス計算関数](#メトリクス計算関数)
2. [空間分布分析ワークフロー](#空間分布分析ワークフロー)
3. [使用方法](#使用方法)
4. [技術的詳細](#技術的詳細)

---

## メトリクス計算関数

### 1. テクスチャ (Texture)
**実装**: GLCMベースの複合メトリクス

**手法**:
- Gray Level Co-occurrence Matrix (GLCM) を使用した学術的に最も信頼性の高いテクスチャ分析
- 4方向（0°, 45°, 90°, 135°）での共起行列を計算
- 以下の特徴量を統合:
  - **コントラスト**: テクスチャの強度変化
  - **均質性**: ローカルな均一性
  - **エネルギー**: テクスチャの規則性
  - **相関**: 方向性のある構造

**計算式**:
```
texture_complexity = contrast × (1 - homogeneity) + (1 - energy) × 10
```

**適応的処理**:
- **4x4未満**: 標準偏差ベース
- **8x8ブロック**: GLCM（32レベル）
- **16x16以上**: GLCM（64レベル）
- **フォールバック**: Sobel勾配ベース

**利点**:
- あらゆるサイズの画像・ブロックに対応
- 圧縮アーティファクトによるテクスチャ劣化を高精度で検出

---

### 2. ノイズ (Noise)
**実装**: 改良型高周波エネルギー法

**手法**:
- DCT（離散コサイン変換）による周波数領域分析
- 高周波成分のエネルギーを測定してノイズレベルを推定
- ブロックサイズに応じて適応的に高周波領域を調整

**適応的処理**:
- **4x4未満**: ラプラシアンベース
- **8x8ブロック**: DCT右下25%を高周波とする
- **16x16以上**: DCT右下10%を高周波とする
- サイズ正規化により異なるブロックサイズ間での比較が可能

**計算式**:
```
noise_level = Σ|DCT_coefficients[high_freq_region]| / (height × width)
```

**利点**:
- 圧縮によるノイズ増加を定量的に評価
- ブロックサイズに依存しない比較が可能

---

### 3. エッジ (Edges)
**実装**: Sobel勾配ベースのエッジ検出

**手法**:
- Canny検出器よりも小さいブロックで安定
- Sobelフィルタ（3x3）でX方向・Y方向の勾配を計算
- 勾配強度の平均からエッジ密度を算出

**適応的処理**:
- **3x3未満**: 差分ベース
- **3x3以上**: Sobel勾配ベース

**計算式**:
```
gradient_magnitude = √(sobel_x² + sobel_y²)
edge_density = mean(gradient_magnitude) / 255.0 × 100
```

**利点**:
- エッジのぼやけや損失を検出
- 小さいブロックでも安定した計算

---

### 4. リンギング (Ringing)
**実装**: 適応的エッジ周辺分散法

**手法**:
- 圧縮アーティファクトの一種であるリンギング（エッジ周辺の振動）を検出
- Sobel勾配でエッジを検出し、その周辺領域の標準偏差を計算
- ブロックサイズに応じてカーネルサイズを調整

**適応的処理**:
- **5x5未満**: ラプラシアンの標準偏差
- **8x8〜16x16**: 3x3カーネル、1回拡張
- **16x16以上**: 5x5カーネル、2回拡張

**計算式**:
```
threshold = mean(gradient) + std(gradient)
edges = gradient_magnitude > threshold
edge_region = dilate(edges, kernel)
ringing = std(image[edge_region])
```

**利点**:
- JPEGなど圧縮によるリンギングアーティファクトを定量化
- エッジ周辺の品質劣化を高感度で検出

---

### 5. 周波数比率 (Frequency Ratios)
**実装**: 適応的FFT法

**手法**:
- 2次元FFT（高速フーリエ変換）で周波数領域を分析
- 低周波・高周波エネルギー比を計算
- ブロックサイズに応じて周波数領域の分割半径を調整

**適応的処理**:
- **4x4未満**: 標準偏差ベースの推定
- **8x8ブロック**: 半径 = 中心から40%
- **16x16以上**: 半径 = 中心から33%

**計算式**:
```
FFT_magnitude = |fftshift(fft2(image))|
low_freq_energy = Σ FFT_magnitude[r ≤ radius]
high_freq_energy = Σ FFT_magnitude[r > radius]
low_freq_ratio = low_freq_energy / total_energy
high_freq_ratio = high_freq_energy / total_energy
```

**利点**:
- 画像の周波数特性の変化を捉える
- ぼやけ（高周波減少）やノイズ（高周波増加）を識別

---

### 6. その他のメトリクス

#### シャープネス (Sharpness)
- **手法**: ラプラシアン分散法
- **計算**: `laplacian.var()`
- **意味**: 画像の鮮鋭度

#### コントラスト (Contrast)
- **手法**: RMS対比
- **計算**: `image.std()`
- **意味**: 画像の明暗の差

#### エントロピー (Entropy)
- **手法**: 情報エントロピー
- **計算**: `-Σ(p × log₂(p))`
- **意味**: 画像の情報量

#### アーティファクトブロック (Artifact Block)
- **手法**: ブロック境界不連続性検出
- **計算**: 8x8グリッド境界での輝度差
- **意味**: ブロッキングアーティファクト

---

## 空間分布分析ワークフロー

### ステップ1: グラウンドトゥルースデータインポート
**実行**: `import_ground_truth_data.py`

**処理内容**:
1. `detailed_*` フォルダからモデルごとの分析結果を読み込み
2. オリジナル画像と処理済み画像をブロック単位（8x8ピクセル）で分割
3. 各ブロックに対して全メトリクスを計算:
   - entropy, artifact_block, contrast, sharpness
   - texture, noise, edges, ringing
   - low_freq_ratio, high_freq_ratio
4. SQLiteデータベースに保存:
   - テーブル: `global_comparison_metrics`（画像全体のメトリクス）
   - テーブル: `local_comparison_metrics`（ブロックレベルのメトリクス）

**出力**:
- `ground_truth_analysis.db`: 全データを含むSQLiteデータベース

---

### ステップ2: ローカルメトリクスCSVエクスポート
**実行**: `export_local_metrics.py`

**処理内容**:
1. データベースから `local_comparison_metrics` テーブルを読み込み
2. ブロック位置情報とメトリクスをCSV形式でエクスポート

**出力**:
- `local_metrics_comparison.csv`: 各ブロックの全メトリクス

**カラム例**:
```
id, model_id, image_id, row, col, local_ssim,
pixel_y_start, pixel_x_start, pixel_y_end, pixel_x_end,
entropy_original_block, entropy_processed_block,
texture_original_block, texture_processed_block,
...
```

---

### ステップ3: 差分メトリクス計算
**実行**: `calculate_difference_metrics.py`

**処理内容**:
1. `local_metrics_comparison.csv` を読み込み
2. 各メトリクスの差分（delta）を計算:
   ```
   delta_metric = processed_value - original_value
   ```
3. 差分カラムを追加した新しいCSVを生成

**出力**:
- `local_difference_metrics.csv`: 差分メトリクスを含むCSV

**差分メトリクス**:
- `delta_entropy`: エントロピーの変化
- `delta_artifact_block`: ブロッキングアーティファクトの変化
- `delta_contrast`: コントラストの変化
- `delta_sharpness`: シャープネスの変化
- `delta_texture`: テクスチャの変化
- `delta_noise`: ノイズの変化
- `delta_edges`: エッジの変化
- `delta_ringing`: リンギングの変化
- `delta_low_freq_ratio`: 低周波比率の変化
- `delta_high_freq_ratio`: 高周波比率の変化

---

### ステップ4: 空間分布分析
**実行**: `analyze_spatial_distribution.py`

**処理内容**:
1. `local_difference_metrics.csv` を読み込み
2. 各ブロックを位置に基づいて分類:
   - **境界 (boundary)**: 画像の縁（row=0, row=max, col=0, col=max）
   - **中央 (center)**: 画像の内側
3. 境界vs中央で各差分メトリクスの平均値を計算
4. モデル・画像ごとの空間分布傾向を分析

**出力**:
- `spatial_distribution_analysis.csv`: 境界vs中央の比較結果

**結果の解釈例**:
```
model_id, image_id, block_type, delta_sharpness, delta_texture, ...
model1,   img001,   boundary,   -15.2,           -3.5,        ...
model1,   img001,   center,     -8.1,            -1.2,        ...
```

この例では：
- 境界部分でシャープネスが-15.2低下（より大きな劣化）
- 中央部分でシャープネスが-8.1低下（劣化は少ない）
- → **境界部分の方が品質劣化が大きい**という空間法則を発見

---

## 使用方法

### GUIでの操作手順

1. **グラウンドトゥルースタブを開く**

2. **入力設定タブで設定**:
   - Ground Truth Data Root Dir: `detailed_*` フォルダを選択
   - Ground Truth DB Path: データベース保存先を指定

3. **メトリクス計算テスト（オプション）**:
   - 「メトリクス計算テスト」ボタンをクリック
   - ログで各メトリクスが正常に計算されることを確認
   - **重要**: texture値が0でないことを確認

4. **グラウンドトゥルースデータインポート**:
   - 「グラウンドトゥルースデータインポート」ボタンをクリック
   - 処理完了を待つ（大量のデータの場合、数分かかる場合があります）

5. **ローカルメトリクスエクスポート**:
   - 「ローカルメトリクスCSVをエクスポート」ボタンをクリック
   - `local_metrics_comparison.csv` が生成される

6. **空間分布分析実行**:
   - 「空間分布分析を実行」ボタンをクリック
   - 内部で自動的に2ステップ実行:
     - ステップ1: 差分メトリクス計算
     - ステップ2: 空間分布分析
   - `spatial_distribution_analysis.csv` が生成される

### コマンドラインでの実行

```bash
# ステップ1: データインポート
python import_ground_truth_data.py \
  --root_dir detailed_20241117_120000 \
  --db_path ground_truth_analysis.db

# ステップ2: ローカルメトリクスエクスポート
python export_local_metrics.py \
  --db_path ground_truth_analysis.db \
  --output_csv_path local_metrics_comparison.csv

# ステップ3: 差分メトリクス計算
python calculate_difference_metrics.py \
  --input_csv_path local_metrics_comparison.csv \
  --output_csv_path local_difference_metrics.csv

# ステップ4: 空間分布分析
python analyze_spatial_distribution.py \
  --input_csv_path local_difference_metrics.csv \
  --output_dir ./
```

---

## 技術的詳細

### 依存ライブラリ

```python
import cv2              # OpenCV: 画像処理
import numpy as np      # NumPy: 数値計算
import pandas as pd     # Pandas: データ処理
from scipy import ndimage                    # SciPy: 高度な画像処理
from skimage.feature import graycomatrix, graycoprops  # scikit-image: GLCM
```

### インストール

```bash
pip install opencv-python numpy pandas scipy scikit-image
```

### パフォーマンス最適化

1. **ブロック単位処理**: 大きな画像を8x8ブロックに分割して並列処理可能
2. **適応的アルゴリズム**: ブロックサイズに応じて最適な手法を自動選択
3. **フォールバック機構**: エラー時に代替手法で計算を継続

### 精度保証

- **学術的根拠**: 各手法は画像品質評価の学術論文に基づく
- **テスト機能**: GUI上でメトリクス計算をテスト可能
- **例外処理**: 全ての関数にエラーハンドリングとフォールバック実装

---

## 参考文献

- GLCM (Gray Level Co-occurrence Matrix): Haralick et al., 1973
- SSIM (Structural Similarity Index): Wang et al., 2004
- DCTベースノイズ推定: JPEG標準仕様
- Sobel勾配: Sobel, 1968

---

## 更新履歴

- **2024-11-17**:
  - メトリクス計算関数を最適化（GLCM、適応的手法）
  - 空間分布分析ワークフローに差分計算ステップを追加
  - GUIにメトリクステストボタンを追加
  - 全メトリクスが8x8ブロック〜大画像まで対応

---

## LFV（局所破綻）検出

### LFV定義（最新版）

LFV（Local Failure Verification）の**本質**:
「**構造的類似度は非常に高い（SSIM ≥ 0.95）のに、局所的メトリクスが劣化している**」
→ 人間の目には気づきにくいが、計測すると品質劣化が検出される**逆説的破綻**

**重要な原則:**
- ✅ **Delta基準のみ**を使用（処理による変化を検出）
- ❌ **絶対値基準は削除**（元画像の品質は評価しない）
- ✅ **統計的根拠**（SSIM≥0.95ブロックの99thパーセンタイル）

**検出条件（最新版 - Delta基準のみ）:**
```
LFV = (local_ssim ≥ 0.95) AND
      (
        delta_artifact_block > 4.38 OR
        delta_noise > 0.0009 OR
        delta_artifact_ringing > 3.26 OR
        delta_texture > 4.65 OR
        delta_sharpness < -556.6 OR
        delta_edges < -4.74
      )
```

**Delta (Δ)** = 処理後の値 - 元画像の値（処理による変化量）

**論理:**
1. **SSIM が非常に高い**（≥0.95 = 構造的には非常に似ている）
2. **かつ、以下のいずれか1つでも該当:**
   - **delta_artifact_block > 4.38**: ブロッキングアーティファクトが増加
   - **delta_noise > 0.0009**: ノイズが増加
   - **delta_artifact_ringing > 3.26**: リンギングが増加
   - **delta_texture > 4.65**: テクスチャが劣化
   - **delta_sharpness < -556.6**: シャープネスが大幅低下
   - **delta_edges < -4.74**: エッジ情報が劣化

**理論実装の特徴:**
- **逆説的検出**: 構造的には非常に良好（SSIM≥0.95）だが局所的に劣化
- **単因子トリガー型**: 1つでも閾値を超えればLFV（OR条件）
- **データドリブン**: SSIM≥0.95ブロックの統計分析に基づく閾値設定

---

### デフォルト閾値と設定根拠（最新版）

すべての閾値は**SSIM≥0.95のブロック**の統計分析に基づいて設定されています。
詳細は `LFV_THRESHOLD_RATIONALE.md` を参照してください。

#### 1. SSIM閾値: ≥ 0.95

**根拠:**
- **LFVの本質**: 構造的には非常に良好（≥0.95）だが局所的に劣化
- SSIM論文（Wang et al., 2004）における品質分類:
  - SSIM ≥ 0.95: **Excellent** (非常に高い構造的類似度)
  - 0.8 ≤ SSIM < 0.95: **Good** (良好)

**意味:**
- SSIM ≥ 0.95 = 「非常に似ている」なのに劣化している → **強い逆説**
- より高い閾値 = より強いLFVパラドックス

**設定:**
- **現在**: 0.95（推奨）
- より厳格: 0.98（最強の逆説）
- より緩和: 0.90（中程度の逆説）

---

#### 2. Delta Artifact閾値: 4.38

**根拠:**
- **99thパーセンタイル法**（SSIM≥0.95 blocks分析）
- 99%のブロックは4.38以下の変化 → 上位1%を異常検出

**意味:**
- delta_artifact_block > 4.38 = ブロックノイズが統計的に異常増加

**データ:**
- 平均: 0.15
- 標準偏差: 1.12
- 99th %ile: **4.38**

---

#### 3. Delta Noise閾値: 0.0009

**根拠:**
- **99thパーセンタイル法**

**意味:**
- delta_noise > 0.0009 = ノイズレベルが統計的に異常増加

**データ:**
- 平均: -0.0001
- 標準偏差: 0.0002
- 99th %ile: **0.0009**

---

#### 4. Delta Texture閾値: 4.65

**根拠:**
- **99thパーセンタイル法**
- GLCM（Gray-Level Co-occurrence Matrix）ベースのテクスチャ複雑度

**意味:**
- delta_texture > 4.65 = テクスチャが統計的に異常劣化

**データ:**
- 平均: 0.08
- 標準偏差: 1.35
- 99th %ile: **4.65**

---

#### 5. Delta Sharpness閾値: -556.6

**根拠:**
- **mean - 3σ法**（下側の異常値検出）
- Laplacianベースのシャープネス測定

**意味:**
- delta_sharpness < -556.6 = シャープネスが統計的に異常低下

**データ:**
- 平均: -114.8
- 標準偏差: 257.3
- mean - 3σ: **-556.6**

---

#### 6. Delta Edges閾値: -4.74

**根拠:**
- **mean - 3σ法**
- Sobelベースのエッジ密度測定

**意味:**
- delta_edges < -4.74 = エッジ情報が統計的に異常劣化

**データ:**
- 平均: -0.34
- 標準偏差: 1.56
- mean - 3σ: **-4.74**

---

#### 7. Delta Artifact Ringing閾値: 3.26

**根拠:**
- **artifact閾値の50%**（リンギングはartifactの派生）

**意味:**
- delta_artifact_ringing > 3.26 = リンギングが異常増加

**設定:**
- artifact_threshold (4.38) × 0.5 = **3.26**

---

### 統計的根拠の要約

| メトリクス | 閾値 | 根拠 | 検出率 |
|-----------|------|------|--------|
| SSIM | ≥ 0.95 | 非常に高い構造的類似度 | - |
| Artifact | > 4.38 | 99th %ile | 0.57% |
| Noise | > 0.0009 | 99th %ile | 0.00% |
| Texture | > 4.65 | 99th %ile | 5.89% |
| Sharpness | < -556.6 | mean-3σ | 0.62% |
| Edges | < -4.74 | mean-3σ | 0.35% |

**重要**: 絶対値閾値は削除されました（Delta基準のみを使用）

---

### LFV抽出結果の解釈

#### 出力ファイル

1. **lfv_blocks.csv**
   - 全LFVブロックの詳細データ
   - カラム: model_id, image_id, row, col, block_type, local_ssim, 全メトリクス

2. **lfv_summary.csv**
   - LFV統計サマリー
   - LFV率、境界偏り、使用した閾値など

3. **lfv_by_image.csv**
   - 画像ごとのLFV統計
   - モデル・画像ごとのLFV発生率

#### 重要な指標

**LFV Rate (LFV率)**
```
LFV率 = LFVブロック数 / 総ブロック数 × 100
```
- 15%以下: 良好
- 15-30%: 注意が必要
- 30%以上: 深刻な劣化

**Boundary Bias Ratio (境界偏り率)**
```
Boundary Bias = 境界LFV率 / 中央LFV率
```
- 1.0: 偏りなし
- 1.5以上: 境界に偏り（空間法則の証拠）
- 2.0以上: 強い境界偏り

#### 空間法則の検証

LFVが境界に集中している場合、以下を示唆：
1. **エッジ処理の問題**: 境界処理アルゴリズムの劣化
2. **圧縮アーティファクト**: ブロック境界での不連続性
3. **パディングの影響**: 画像端での処理の違い

---

### 使用例

#### GUI操作
1. **入力設定タブ** → **LFV検出閾値**で閾値を調整（必要に応じて）
2. **グラウンドトゥルースタブ** → **「LFV（局所破綻）ブロック抽出」**ボタンをクリック
3. 結果を確認：`ground_truth_analysis_*/lfv_summary.csv`

#### コマンドライン
```bash
python extract_lfv_blocks.py \
  --input_csv_path ground_truth_analysis_*/spatial_distribution_detailed.csv \
  --output_dir ground_truth_analysis_* \
  --ssim_threshold 0.7 \
  --artifact_threshold 5.0 \
  --noise_threshold 0.05
```

#### 結果例

```
LFV Detection Results:
Total Blocks:     12,800
LFV Blocks:       1,920 (15.00%)
Non-LFV Blocks:   10,880 (85.00%)

Spatial Distribution of LFV:
  Boundary LFV:   1,536 (80.00%)
  Center LFV:     384 (20.00%)

LFV Rate by Region:
  Boundary LFV Rate: 30.00% (1536/5120)
  Center LFV Rate:   5.00% (384/7680)
  Boundary Bias Ratio: 6.00x
  → Strong boundary bias detected! (境界部に6.0倍集中)
```

**解釈:**
- 全体の15%がLFV → 一定の劣化が存在
- LFVの80%が境界に集中 → **強い空間法則が成立**
- 境界のLFV率は中央の6倍 → **境界処理に問題がある可能性**

---

## トラブルシューティング

### Textureが0になる
**原因**: 旧バージョンのコードでリサイズが原因
**解決**: 最新版に更新済み（GLCMベース実装）

### 空間分布分析に追加因子が含まれない
**原因**: 差分メトリクス計算ステップが実行されていない
**解決**: 最新版では自動的に2ステップ実行

### scikit-imageがインストールされていない
**エラー**: `ModuleNotFoundError: No module named 'skimage'`
**解決**:
```bash
pip install scikit-image
```

---

## サポート

問題が発生した場合は、以下を確認してください：
1. 全ての依存ライブラリがインストールされているか
2. 入力データが正しい形式か（`detailed_*` フォルダ構造）
3. ログメッセージでエラー内容を確認

---

**最終更新**: 2025-11-22
