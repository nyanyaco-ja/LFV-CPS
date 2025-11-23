# LFV分析用 入力データ仕様書

## LFVとは？

**LFV (Local Failure Verification)** = 局所的失敗検証

### 定義

LFVは、画像処理における**逆説的な品質劣化現象**を検出する手法です。

```
高いSSIM（構造的類似度） ≥ 0.95  ← 「非常に似ている」
        ＋
局所的な品質劣化（Delta > 閾値）  ← 「でも劣化している」
        ↓
     LFV検出（逆説）
```

### なぜ重要か？

- **SSIMの限界を暴露**: SSIM（構造的類似度）は広く使われる品質評価指標ですが、SSIMが高くても実際には劣化が起きている場合があります
- **局所的な問題を検出**: 画像全体では良好に見えても、ブロック単位では品質劣化が発生
- **処理アルゴリズムの評価**: どの処理がLFVを引き起こすかを定量的に評価

### 検出条件

LFVは以下の**2つの条件を同時に満たす**ブロックとして定義されます：

#### 1. 高いSSIM（構造的類似度）
```
local_ssim ≥ 0.95  （非常に高い構造的類似度）
```

#### 2. 処理による劣化（Delta基準、単因子トリガー）
以下の**いずれか1つでも該当**すればLFV：

| メトリクス | 条件 | 閾値 | 根拠 |
|-----------|------|------|------|
| Artifact（ブロックノイズ） | `delta > 4.38` | 4.38 | 99th %ile（23.9M blocks） |
| Noise（ノイズ） | `delta > 0.0009` | 0.0009 | 99th %ile |
| Artifact Ringing（リンギング） | `delta > 1.97` | 1.97 | artifact閾値の50% |
| Texture（テクスチャ） | `delta > 4.65` | 4.65 | 99th %ile |
| Sharpness（シャープネス） | `delta < -556.6` | 556.6 | mean-3σ（劣化=負の値） |
| Edges（エッジ） | `delta < -4.74` | 4.74 | mean-3σ（劣化=負の値） |

**Delta（Δ）** = 処理後の値 - 元画像の値（処理による変化量）

### LFV検出の哲学

1. **Delta基準のみ**（絶対値基準は使用しない）
   - ❌ 元画像の品質（絶対値）を評価しない
   - ✅ 処理による変化（Delta）のみを評価

2. **統計的根拠**
   - 23,958,491ブロックの大規模分析
   - 99thパーセンタイル法（上位1%を異常検出）
   - 恣意的な閾値設定なし

3. **単因子トリガー型**
   - 1つでもメトリクスが閾値を超えればLFV
   - OR条件（厳格な検出）

詳細は `LFV_THRESHOLD_RATIONALE.md` を参照してください。

### 関連ドキュメント

- **`ANALYSIS_METHODS.md`**: プロジェクト全体の分析方法とワークフロー（空間分布分析、詳細な技術解説）
- **`LFV_THRESHOLD_RATIONALE.md`**: 閾値の統計的根拠の詳細
- **`GROUND_TRUTH_ANALYSIS_GUIDE.md`**: グラウンドトゥルース分析の実行ガイド

---

## 概要

このドキュメントは、LFV（Local Failure Verification）分析システムが必要とする入力データの仕様を定義します。
別のアプリケーション（画像品質分析ツール）がこの仕様に従ってデータを出力することで、LFV分析が可能になります。

## ディレクトリ構造

### 基本構造

```
detailed_YYYYMMDD_HHMMSS/              # ルートディレクトリ（必須: detailed_で始まる）
├── images_base/                        # 元画像ディレクトリ（必須）
│   ├── img001.png
│   ├── img002.png
│   └── ...
├── model_A/                            # モデルID（処理アルゴリズム名）
│   ├── img001/                         # 画像ID
│   │   ├── analysis_results.json       # 必須
│   │   └── p6_local_quality_data.csv   # 必須
│   └── img002/
│       ├── analysis_results.json
│       └── p6_local_quality_data.csv
├── model_B/
│   └── ...
├── img001.png                          # AI処理後画像（直下に配置）
├── img002.png
└── ...
```

### 重要な要件

#### 1. ディレクトリ名の制約

**ルートディレクトリは `detailed_` で始まる必要があります**

```python
# import_ground_truth_data.py の検証コード
if not root_path.name.startswith('detailed_'):
    print("Error: The selected directory is not a 'detailed_*' folder.")
    return
```

❌ `analysis_20251120/` → エラー
✅ `detailed_20251120_120000/` → OK

---

### GUIインポートの動作

GUIの「グラウンドトゥルースデータインポート」ボタンは以下の処理を行います：

1. **出力ディレクトリを自動生成**: `ground_truth_analysis_YYYYMMDD_HHMMSS/`
2. **`import_ground_truth_data.py`を実行**
3. **画像ディレクトリを自動検出**

#### 画像ファイルの検索順序

**元画像**（`original_path`）:
1. `analysis_results.json`の`original_path`（絶対パス）
2. `images_base/`ディレクトリ内（ファイル名で検索）
3. 画像IDディレクトリ内

**処理済み画像**（`image2_path`）:
1. `analysis_results.json`の`image2_path`（絶対パス）
2. `detailed_*/`ディレクトリ直下
3. 画像IDディレクトリ内

---

### チェックリスト（インポート前の確認）

| チェック項目 | 必須 | 確認方法 |
|------------|------|---------|
| ディレクトリ名が`detailed_`で始まる | ✅ | フォルダ名を確認 |
| モデルIDディレクトリが存在する | ✅ | `detailed_*/model_id/`が存在 |
| 画像IDディレクトリが存在する | ✅ | `detailed_*/model_id/image_id/`が存在 |
| `analysis_results.json`が存在する | ✅ | 各画像IDディレクトリ内 |
| `p6_local_quality_data.csv`が存在する | ✅ | 各画像IDディレクトリ内 |
| JSONに`original_path`がある | ✅ | 元画像のパス情報 |
| JSONに`image2_path`がある | ✅ | 処理済み画像のパス情報 |
| 元画像ファイルが見つかる | ⚠️ | 上記検索順序のいずれか |
| 処理済み画像ファイルが見つかる | ⚠️ | 上記検索順序のいずれか |

⚠️ 画像ファイルが見つからない場合：
- グローバルメトリクスは登録される
- ブロック単位のメトリクス（artifact, noise, texture等）はスキップされる
- LFV検出が不完全になる

---

### 推奨構成（最も確実）

ブロック分析を確実に実行するための推奨構成：

```
detailed_20251120_120000/
├── images_base/                    ← 元画像を全てここに配置（必須）
│   ├── img001.png
│   ├── img002.png
│   └── img003.png
├── model_A/
│   ├── img001/
│   │   ├── analysis_results.json   ← original_path, image2_path を含む
│   │   └── p6_local_quality_data.csv
│   ├── img002/
│   │   ├── analysis_results.json
│   │   └── p6_local_quality_data.csv
│   └── img003/
│       ├── analysis_results.json
│       └── p6_local_quality_data.csv
├── model_B/
│   └── ...（同様の構造）
├── img001.png                      ← AI処理後画像（直下に配置）
├── img002.png
└── img003.png
```

**ポイント**:
- 元画像は`images_base/`に集約（自動検出される）
- AI処理後画像はルートディレクトリ直下に配置（自動検出される）
- 分析結果（JSON/CSV）はモデル/画像IDディレクトリに配置
- ファイル名を統一（`img001.png`など）

---

### よくあるエラーと解決方法

#### エラー1: `Error: The selected directory is not a 'detailed_*' folder`

**原因**: 選択したディレクトリ名が`detailed_`で始まっていない

**解決**:
```bash
# ディレクトリ名を変更
mv analysis_20251120 detailed_20251120_120000
```

---

#### エラー2: `Warning: JSON or CSV file not found in {image_dir}, skipping`

**原因**: 画像IDディレクトリに`analysis_results.json`または`p6_local_quality_data.csv`がない

**解決**:
- 元のアプリでこれらのファイルを生成する
- ファイル名が正確か確認（大文字小文字に注意）

---

#### エラー3: `Warning: Could not find original/processed image`

**原因**:
- `analysis_results.json`の`original_path`/`image2_path`が絶対パスで、そのパスに画像がない
- `images_base/`に元画像がない
- 処理済み画像がどこにもない

**解決**:
1. `images_base/`ディレクトリを作成し、元画像を全て配置
2. 処理済み画像を画像IDディレクトリに配置
3. JSONの`original_path`/`image2_path`にファイル名を含める（フルパスでなくてもOK）

```json
{
  "original_path": "C:/old/path/img001.png",  // このパスが存在しなくても
  "image2_path": "C:/old/path/processed/img001.png"  // ファイル名で検索される
}
```

---

#### エラー4: `No model directories found in {current_detailed_dir}`

**原因**: `detailed_*/`直下にディレクトリがない（またはファイルのみ）

**解決**:
- モデルIDディレクトリを作成
- `images_base`以外のディレクトリが必要

---

#### エラー5: `Skipping block analysis for {image_id}`

**原因**: 画像ファイルが見つからないため、ブロック単位のメトリクス計算をスキップ

**影響**:
- `local_comparison_metrics`テーブルにデータが入らない
- LFV検出ができない

**解決**: 上記「推奨構成」に従って画像ファイルを配置

## 必須ファイル

### 1. `analysis_results.json` - グローバルメトリクス

画像全体の品質比較メトリクスを含むJSONファイル。

#### 必須フィールド

```json
{
  "original_path": "path/to/original_image.png",
  "image2_path": "path/to/processed_image.png",
  "timestamp": "2025-11-19T12:00:00",

  "ssim": {
    "img2_vs_original": 0.95
  },
  "ms_ssim": 0.94,
  "psnr": {
    "img2_vs_original": 35.2
  },
  "mae": {
    "img2_vs_original": 5.3,
    "img1_diff_ratio": 0.02,
    "img2_diff_ratio": 0.03,
    "img1_text_mae": 2.1,
    "img2_text_mae": 2.5,
    "text_region_ratio": 0.1
  },
  "lpips": 0.05,
  "clip_similarity": {
    "img2_vs_original": 0.98,
    "is_document": false
  },

  "sharpness": {
    "img1": 1250.5,
    "img2": 1200.3,
    "difference_pct": -4.0
  },
  "contrast": {
    "img1": 45.2,
    "img2": 44.8,
    "difference_pct": -0.9
  },
  "entropy": {
    "img1": 7.5,
    "img2": 7.4,
    "preservation_ratio": 0.987
  },
  "noise": {
    "img1": 0.02,
    "img2": 0.025,
    "noise_ratio": 1.25
  },
  "artifacts": {
    "img1_block_noise": 3.5,
    "img2_block_noise": 4.2,
    "img1_ringing": 8.1,
    "img2_ringing": 9.5,
    "artifact_ratio": 1.2
  },
  "edges": {
    "img1_density": 15.3,
    "img2_density": 14.8,
    "difference_pct": -3.3
  },
  "frequency_analysis": {
    "img1": {
      "high_freq_ratio": 0.25
    },
    "img2": {
      "high_freq_ratio": 0.22
    }
  },
  "texture": {
    "img1": {
      "texture_complexity": 12.5
    },
    "img2": {
      "texture_complexity": 11.8
    },
    "preservation_ratio": 0.944
  },
  "total_score": {
    "img1": 85.5,
    "img2": 82.3
  },

  "color_distribution": {
    "img1": {
      "LAB": {
        "L_mean": 128.5,
        "L_std": 45.2,
        "a_mean": 5.3,
        "a_std": 12.1,
        "b_mean": 8.7,
        "b_std": 15.4
      }
    },
    "img2": {
      "LAB": {
        "L_mean": 127.8,
        "L_std": 44.9,
        "a_mean": 5.1,
        "a_std": 12.0,
        "b_mean": 8.5,
        "b_std": 15.2
      }
    },
    "delta_e": {
      "img2_vs_original": 2.5
    }
  },

  "histogram_correlation": 0.98,
  "local_quality": {
    "mean_ssim": 0.94,
    "min_ssim": 0.85,
    "max_ssim": 1.0,
    "std_ssim": 0.05
  }
}
```

#### フィールド説明

| カテゴリ | フィールド | 型 | 必須 | 説明 |
|---------|----------|-----|-----|------|
| 基本情報 | original_path | string | ✅ | 元画像のパス |
| | image2_path | string | ✅ | 処理済み画像のパス |
| | timestamp | string | ✅ | 分析実行日時（ISO 8601形式） |
| 構造的類似度 | ssim.img2_vs_original | float | ✅ | SSIM値（0.0～1.0） |
| | ms_ssim | float | ❌ | Multi-Scale SSIM |
| | psnr.img2_vs_original | float | ❌ | PSNR値（dB、無限大の場合はnull） |
| 画素差 | mae.img2_vs_original | float | ❌ | 平均絶対誤差 |
| 知覚的類似度 | lpips | float | ❌ | LPIPS値（低いほど類似） |
| | clip_similarity.img2_vs_original | float | ❌ | CLIP類似度（0.0～1.0） |
| 色差 | color_distribution.delta_e.img2_vs_original | float | ❌ | Delta E（LAB色空間での色差） |
| シャープネス | sharpness.img1 | float | ❌ | 元画像のシャープネス |
| | sharpness.img2 | float | ❌ | 処理済み画像のシャープネス |
| | sharpness.difference_pct | float | ❌ | 変化率（%） |
| コントラスト | contrast.img1 | float | ❌ | 元画像のコントラスト |
| | contrast.img2 | float | ❌ | 処理済み画像のコントラスト |
| | contrast.difference_pct | float | ❌ | 変化率（%） |
| エントロピー | entropy.img1 | float | ❌ | 元画像のエントロピー |
| | entropy.img2 | float | ❌ | 処理済み画像のエントロピー |
| | entropy.preservation_ratio | float | ❌ | 保持率（0.0～1.0） |
| ノイズ | noise.img1 | float | ❌ | 元画像のノイズレベル |
| | noise.img2 | float | ❌ | 処理済み画像のノイズレベル |
| | noise.noise_ratio | float | ❌ | ノイズ比（img2/img1） |
| アーティファクト | artifacts.img1_block_noise | float | ❌ | 元画像のブロックノイズ |
| | artifacts.img2_block_noise | float | ❌ | 処理済み画像のブロックノイズ |
| | artifacts.img1_ringing | float | ❌ | 元画像のリンギング |
| | artifacts.img2_ringing | float | ❌ | 処理済み画像のリンギング |
| | artifacts.artifact_ratio | float | ❌ | アーティファクト比 |
| エッジ | edges.img1_density | float | ❌ | 元画像のエッジ密度 |
| | edges.img2_density | float | ❌ | 処理済み画像のエッジ密度 |
| | edges.difference_pct | float | ❌ | 変化率（%） |
| 周波数 | frequency_analysis.img1.high_freq_ratio | float | ❌ | 元画像の高周波比 |
| | frequency_analysis.img2.high_freq_ratio | float | ❌ | 処理済み画像の高周波比 |
| テクスチャ | texture.img1.texture_complexity | float | ❌ | 元画像のテクスチャ複雑度 |
| | texture.img2.texture_complexity | float | ❌ | 処理済み画像のテクスチャ複雑度 |
| | texture.preservation_ratio | float | ❌ | 保持率 |
| 総合スコア | total_score.img1 | float | ❌ | 元画像の総合スコア |
| | total_score.img2 | float | ❌ | 処理済み画像の総合スコア |
| 色分布（LAB） | color_distribution.img1.LAB.* | float | ❌ | 元画像のLAB統計量 |
| | color_distribution.img2.LAB.* | float | ❌ | 処理済み画像のLAB統計量 |
| ヒストグラム | histogram_correlation | float | ❌ | ヒストグラム相関 |
| ローカル品質 | local_quality.mean_ssim | float | ❌ | ローカルSSIMの平均 |
| | local_quality.min_ssim | float | ❌ | ローカルSSIMの最小値 |
| | local_quality.max_ssim | float | ❌ | ローカルSSIMの最大値 |
| | local_quality.std_ssim | float | ❌ | ローカルSSIMの標準偏差 |

### 2. `p6_local_quality_data.csv` - ローカルSSIMデータ

ブロック単位のSSIM値と位置情報を含むCSVファイル。

#### CSVフォーマット

```csv
row,col,local_ssim,pixel_y_start,pixel_x_start,pixel_y_end,pixel_x_end
0,0,0.98,0,0,64,64
0,1,0.96,0,64,64,128
0,2,0.94,0,128,64,192
1,0,0.97,64,0,128,64
...
```

#### 必須カラム

| カラム名 | 型 | 説明 |
|---------|-----|------|
| row | int | ブロックの行番号（0-indexed） |
| col | int | ブロックの列番号（0-indexed） |
| local_ssim | float | ブロックのSSIM値（0.0～1.0） |
| pixel_y_start | int | ブロックの開始Y座標（ピクセル） |
| pixel_x_start | int | ブロックの開始X座標（ピクセル） |
| pixel_y_end | int | ブロックの終了Y座標（ピクセル） |
| pixel_x_end | int | ブロックの終了X座標（ピクセル） |

#### データ要件

- **ブロックサイズ**: 任意（推奨: 64x64、128x128）
- **オーバーラップ**: 任意（オーバーラップなしを推奨）
- **カバレッジ**: 画像全体をカバーすること
- **欠損値**: 許容しない（すべてのブロックのデータが必要）

### 3. 画像ファイル（オプション）

ブロック単位のメトリクス計算を行う場合に必要。

#### 要件

- **フォーマット**: PNG, JPEG, BMP など（OpenCV読み込み可能な形式）
- **元画像**: `analysis_results.json`の`original_path`で指定されたパス
- **処理済み画像**: `analysis_results.json`の`image2_path`で指定されたパス
- **サイズ**: 元画像と処理済み画像は同じサイズであること
- **配置**: 自動検出される（`images_base/`または画像IDディレクトリ内）

## CLI実行ワークフロー

LFV分析を実行するための完全なワークフローです。

### ステップ1: データベースへのインポート

**ファイル名**: `import_ground_truth_data.py`

**目的**: 別アプリが生成したCSV/JSONデータをSQLiteデータベースに変換

**実行コマンド**:
```bash
python import_ground_truth_data.py \
  --root_dir /path/to/detailed_YYYYMMDD_HHMMSS \
  --db_path ground_truth_analysis.db \
  --original_images_dir /path/to/images_base \
  --processed_images_dir /path/to/processed_images
```

**パラメータ**:
| パラメータ | 必須 | デフォルト | 説明 |
|----------|-----|-----------|------|
| `--root_dir` | ✅ | - | `detailed_*`ディレクトリのパス |
| `--db_path` | ❌ | `ground_truth_analysis.db` | 出力データベースのパス |
| `--original_images_dir` | ❌ | 自動検出 | 元画像ディレクトリ（`images_base/`を探す） |
| `--processed_images_dir` | ❌ | 自動検出 | 処理済み画像ディレクトリ（root_dirを使用） |

**実行例**:
```bash
# 最小限の実行（自動検出を使用）
python import_ground_truth_data.py --root_dir ./detailed_20251119_120000

# 完全指定
python import_ground_truth_data.py \
  --root_dir ./detailed_20251119_120000 \
  --db_path my_analysis.db \
  --original_images_dir ./detailed_20251119_120000/images_base \
  --processed_images_dir ./detailed_20251119_120000
```

**出力**: `ground_truth_analysis.db`（SQLiteデータベース）

---

### ステップ2: LFV検出の実行

**ファイル名**: `extract_lfv_blocks_db.py`

**目的**: データベースから高SSIM・高劣化のLFVブロックを検出

**実行コマンド**:
```bash
python extract_lfv_blocks_db.py \
  --db_path ground_truth_analysis.db \
  --output_dir ./lfv_results \
  --ssim_threshold 0.95 \
  --artifact_threshold 4.38 \
  --noise_threshold 0.0009 \
  --texture_threshold 4.65 \
  --sharpness_threshold 556.6 \
  --edges_threshold 4.74
```

**パラメータ**:
| パラメータ | 必須 | デフォルト | 説明 |
|----------|-----|-----------|------|
| `--db_path` | ❌ | `ground_truth_analysis.db` | インポート済みデータベースのパス |
| `--output_dir` | ❌ | `.` | 出力CSVファイルの保存ディレクトリ |
| `--ssim_threshold` | ❌ | `0.95` | SSIM閾値（これ以上で逆説） |
| `--artifact_threshold` | ❌ | `4.38` | Delta artifact閾値（99th %ile） |
| `--noise_threshold` | ❌ | `0.0009` | Delta noise閾値（99th %ile） |
| `--texture_threshold` | ❌ | `4.65` | Delta texture閾値（99th %ile） |
| `--sharpness_threshold` | ❌ | `556.6` | Delta sharpness閾値（mean-3σ） |
| `--edges_threshold` | ❌ | `4.74` | Delta edges閾値（mean-3σ） |

**実行例**:
```bash
# デフォルト閾値で実行（推奨）
python extract_lfv_blocks_db.py

# カスタム閾値で実行
python extract_lfv_blocks_db.py \
  --ssim_threshold 0.98 \
  --artifact_threshold 5.0

# カスタム出力ディレクトリ
python extract_lfv_blocks_db.py \
  --output_dir ./results_20251119
```

**出力ファイル**:
- `lfv_blocks_extracted_YYYYMMDD_HHMMSS.csv` - 検出されたLFVブロック一覧
- `lfv_summary_YYYYMMDD_HHMMSS.csv` - 画像ごとの統計サマリー
- `perfect_ssim_blocks_YYYYMMDD_HHMMSS.csv` - SSIM=1.0のブロック（参考）

---

### ステップ3: 出力結果の詳細

#### 3-1. `lfv_blocks_extracted_YYYYMMDD_HHMMSS.csv`

**内容**: LFV条件を満たすブロックの完全なリスト

**主要カラム**:
```csv
model_id,image_id,row,col,local_ssim,
pixel_y_start,pixel_x_start,pixel_y_end,pixel_x_end,
delta_artifact_block,delta_noise,delta_artifact_ringing,
delta_texture,delta_sharpness,delta_edges,
artifact_block_original_block,artifact_block_processed_block,
noise_original_block,noise_processed_block,
is_lfv,trigger_factors
```

**重要カラムの説明**:
| カラム | 説明 | 例 |
|--------|------|-----|
| `local_ssim` | ブロックのSSIM値 | 0.98 |
| `delta_artifact_block` | アーティファクト変化量 | 5.2（増加=劣化） |
| `delta_sharpness` | シャープネス変化量 | -900.5（減少=劣化） |
| `is_lfv` | LFV判定 | True/False |
| `trigger_factors` | トリガー因子 | "artifact_block;noise" |

**is_lfv判定ロジック**:
```
is_lfv = True ⇔ (local_ssim ≥ 0.95) AND (いずれか1つ該当)
  ✓ delta_artifact_block > 4.38
  ✓ delta_noise > 0.0009
  ✓ delta_artifact_ringing > 1.97
  ✓ delta_texture > 4.65
  ✓ delta_sharpness < -556.6
  ✓ delta_edges < -4.74
```

---

#### 3-2. `lfv_summary_YYYYMMDD_HHMMSS.csv`

**内容**: 画像ごとのLFV統計サマリー

**カラム**:
```csv
model_id,image_id,total_blocks,lfv_blocks,lfv_ratio,
avg_ssim_all,avg_ssim_lfv,avg_ssim_non_lfv,
most_common_trigger
```

**カラム説明**:
| カラム | 説明 |
|--------|------|
| `total_blocks` | SSIM≥0.95の総ブロック数 |
| `lfv_blocks` | LFV検出ブロック数 |
| `lfv_ratio` | LFV検出率（0.0～1.0） |
| `avg_ssim_lfv` | LFVブロックの平均SSIM |
| `most_common_trigger` | 最頻トリガー因子 |

**解釈ガイド**:
- `lfv_ratio > 0.2` → 処理に問題がある可能性
- `avg_ssim_lfv > 0.98` → 強い逆説（SSIMほぼ完璧なのに劣化）

---

#### 3-3. `perfect_ssim_blocks_YYYYMMDD_HHMMSS.csv`

**内容**: SSIM=1.0（完全一致）ブロックの分析

**用途**:
- SSIM=1.0でもLFV検出されるケースの確認
- 最強の逆説の検証

---

### 結果の確認方法

```bash
# LFVブロック数を確認
grep ",True," lfv_blocks_extracted_*.csv | wc -l

# 画像ごとのLFV率を確認
cat lfv_summary_*.csv | column -t -s,

# 主なトリガー因子を集計
cut -d, -f20 lfv_blocks_extracted_*.csv | grep -v "^$" | tr ';' '\n' | sort | uniq -c | sort -rn
```

---

### 完全な実行フロー（例）

```bash
# ステップ1: データインポート
python import_ground_truth_data.py \
  --root_dir ./detailed_20251119_120000 \
  --db_path ground_truth_analysis.db

# 確認: データベースが作成されたか確認
ls -lh ground_truth_analysis.db

# ステップ2: LFV検出
python extract_lfv_blocks_db.py \
  --db_path ground_truth_analysis.db \
  --output_dir ./lfv_results_20251119

# 確認: 結果CSVファイルを確認
ls -lh ./lfv_results_20251119/
```

---

## LFV空間分布分析

### 概要

LFVの発生原因は、画像内の**位置（境界部 vs 中央部）によって異なる**ことが定量的に証明されています。

### 分析ツール

**ファイル名**: `analyze_boundary_bias_cause.py`

**実行コマンド**:
```bash
python analyze_boundary_bias_cause.py \
  --lfv_csv /path/to/lfv_blocks.csv \
  --output_dir /path/to/output
```

### 分析結果（LFVブロックの空間分布分析）

#### 境界部 vs 中央部のLFVトリガー因子

| トリガー因子 | 境界部 (%) | 中央部 (%) | 比率 | 主な位置 |
|------------|-----------|-----------|------|---------|
| **delta_sharpness** | 3.75% | 2.27% | **1.65x** | 境界部 |
| **delta_edges** | 5.86% | 3.66% | **1.60x** | 境界部 |
| delta_artifact_block | 19.47% | 16.21% | 1.20x | 境界部 |
| delta_noise | 20.73% | 17.89% | 1.16x | 境界部 |
| **delta_texture** | 6.07% | 19.16% | **0.32x** | 中央部 |

### 結論

#### 境界部のLFV主要因

1. **delta_sharpness（シャープネス劣化）** - 境界部で1.65倍多い
   - 原因: パディング処理、境界条件の問題
   - 処理アルゴリズムが画像端を適切に処理できていない

2. **delta_edges（エッジ劣化）** - 境界部で1.60倍多い
   - 原因: オーバーラップ処理、畳み込みの境界効果
   - エッジ情報が境界部で失われやすい

#### 中央部のLFV主要因

1. **delta_texture（テクスチャ劣化）** - 中央部で3.16倍多い
   - 原因: 複雑なテクスチャ領域の処理問題
   - 画像中央の詳細な模様が圧縮・処理で劣化

### 元画像の特性差（参考）

境界部と中央部では元画像の特性も異なります：

| 特性 | 境界部/中央部 比率 | 意味 |
|------|------------------|------|
| contrast | 1.80x | 境界部はコントラストが高い |
| edges | 1.67x | 境界部はエッジが多い |
| artifact_block | 1.66x | 境界部はアーティファクトが多い |
| artifact_ringing | 1.60x | 境界部はリンギングが多い |
| texture | 1.45x | 境界部はテクスチャが複雑 |

これは画像の境界部がもともと高コントラスト・高エッジ密度であり、処理時に劣化しやすい特性を持っていることを示しています。

### 科学的意義

この分析は以下を定量的に証明します：

1. **LFVの原因は位置依存**: 境界部と中央部で異なるメカニズム
2. **処理アルゴリズムの改善点を特定**:
   - 境界部 → パディング・境界条件の改善
   - 中央部 → テクスチャ保持アルゴリズムの改善
3. **画像処理の品質向上に貢献**: どの領域でどのような劣化が起きるか予測可能

### 出力ファイル

- `boundary_bias_analysis_YYYYMMDD_HHMMSS.csv` - Delta/Original値の比較
- `boundary_trigger_analysis_YYYYMMDD_HHMMSS.csv` - トリガー因子の閾値超過率

---

## メトリクス計算方法

### 概要

LFV分析では、ブロック単位で以下のメトリクスを計算します。
これらのメトリクスは `import_ground_truth_data.py` で自動計算されますが、別のアプリケーションで事前計算する場合は以下のアルゴリズムを使用してください。

### 参照実装

**ファイル名**: `import_ground_truth_data.py`

このファイルには、すべてのメトリクス計算関数が実装されています（lines 291-623）。
別アプリで実装する際の参照実装として使用できます。

### 各メトリクスの計算方法

#### 1. Sharpness（シャープネス）- `calculate_sharpness()`

**目的**: 画像の鮮鋭度を測定

**アルゴリズム**: ラプラシアン分散法
```python
# OpenCV使用例
laplacian = cv2.Laplacian(image_gray, cv2.CV_64F)
sharpness = laplacian.var()
```

**特徴**:
- 高い値 = 鮮明な画像
- 低い値 = ボケた画像
- エッジの強度を測定

---

#### 2. Contrast（コントラスト）- `calculate_contrast()`

**目的**: 明暗の差を測定

**アルゴリズム**: RMS対比（標準偏差）
```python
contrast = image_gray.std()
```

**特徴**:
- 高い値 = 明暗差が大きい
- 低い値 = 平坦な画像

---

#### 3. Entropy（エントロピー）- `calculate_entropy()`

**目的**: 情報量・複雑度を測定

**アルゴリズム**: シャノンエントロピー
```python
hist = cv2.calcHist([image_gray], [0], None, [256], [0, 256])
hist = hist.ravel() / hist.sum()
hist = hist[hist > 0]
entropy = -np.sum(hist * np.log2(hist))
```

**特徴**:
- 高い値 = 情報量が多い（複雑な画像）
- 低い値 = 情報量が少ない（単純な画像）

---

#### 4. Artifact - Block Noise（ブロックノイズ）- `detect_artifacts()`

**目的**: 圧縮アーティファクト（ブロックノイズ）を検出

**アルゴリズム**: 8x8グリッド境界での不連続性測定

**大きい画像の場合**（h>8 or w>8）:
```python
block_noise = 0
# 垂直境界をチェック
for y in range(8, h, 8):
    diff = abs(image[y-1, :] - image[y, :])
    block_noise += diff.mean()
# 水平境界をチェック
for x in range(8, w, 8):
    diff = abs(image[:, x-1] - image[:, x])
    block_noise += diff.mean()
```

**小さいブロックの場合**（≤8x8）:
```python
# 中央線での不連続性を測定
center_y = h // 2
center_x = w // 2
v_diff = abs(image[center_y-1, :] - image[center_y, :]).mean()
h_diff = abs(image[:, center_x-1] - image[:, center_x]).mean()
block_noise = (h_diff + v_diff) / 2
```

**特徴**:
- JPEG圧縮などで発生する8x8ブロック境界のアーティファクトを検出

---

#### 5. Artifact - Ringing（リンギング）- `calculate_ringing()`

**目的**: エッジ周辺の振動（リンギング）を検出

**アルゴリズム**: エッジ領域の標準偏差

```python
# エッジ検出（Sobel勾配）
sobel_x = cv2.Sobel(image_gray, cv2.CV_64F, 1, 0, ksize=3)
sobel_y = cv2.Sobel(image_gray, cv2.CV_64F, 0, 1, ksize=3)
gradient_magnitude = np.sqrt(sobel_x**2 + sobel_y**2)

# エッジ領域を抽出
threshold = gradient_magnitude.mean() + gradient_magnitude.std()
edges = (gradient_magnitude > threshold).astype(np.uint8) * 255

# エッジ領域を拡張
kernel = np.ones((5, 5), np.uint8)
edge_region = cv2.dilate(edges, kernel, iterations=2)

# エッジ周辺のピクセルの標準偏差
edge_pixels = image_gray[edge_region > 0]
ringing = np.std(edge_pixels) if len(edge_pixels) > 0 else 0
```

**特徴**:
- JPEG圧縮でエッジ周辺に現れる波打ち現象
- 高い値 = 強いリンギング

---

#### 6. Texture（テクスチャ）- `calculate_texture()`

**目的**: テクスチャの複雑度を測定

**アルゴリズム**: GLCM（Gray-Level Co-occurrence Matrix）ベース

```python
from skimage.feature import graycomatrix, graycoprops

# 画像を量子化（32または64レベル）
levels = 32 if min(h, w) < 16 else 64
img_quantized = (image_gray / 256.0 * levels).astype(np.uint8)

# GLCM計算（4方向の平均）
distances = [1]
angles = [0, np.pi/4, np.pi/2, 3*np.pi/4]
glcm = graycomatrix(img_quantized, distances=distances, angles=angles,
                   levels=levels, symmetric=True, normed=True)

# 特徴量を計算
contrast = graycoprops(glcm, 'contrast')[0].mean()
homogeneity = graycoprops(glcm, 'homogeneity')[0].mean()
energy = graycoprops(glcm, 'energy')[0].mean()

# テクスチャ複雑度
texture_complexity = contrast * (1 - homogeneity) + (1 - energy) * 10
```

**特徴**:
- 学術的に最も信頼性の高いテクスチャ分析手法
- 高い値 = 複雑なテクスチャ

---

#### 7. Noise（ノイズ）- `calculate_noise()`

**目的**: ノイズレベルを推定

**アルゴリズム**: DCT高周波エネルギー法

```python
# DCT変換
img_float = np.float32(image_gray) / 255.0
H = cv2.dct(img_float)

# 高周波領域の選択（右下の領域）
threshold_ratio = 0.75 if min(h, w) < 16 else 0.9
high_freq_h = int(h * threshold_ratio)
high_freq_w = int(w * threshold_ratio)

# 高周波成分の合計（ノイズレベル）
noise_level = np.sum(np.abs(H[high_freq_h:, high_freq_w:]))
noise_level = noise_level / (h * w)  # サイズ正規化
```

**特徴**:
- 高周波領域のエネルギーでノイズを推定
- 高い値 = ノイズが多い

---

#### 8. Edges（エッジ）- `calculate_edges()`

**目的**: エッジ密度を測定

**アルゴリズム**: Sobel勾配ベース

```python
# Sobel勾配計算
sobel_x = cv2.Sobel(image_gray, cv2.CV_64F, 1, 0, ksize=3)
sobel_y = cv2.Sobel(image_gray, cv2.CV_64F, 0, 1, ksize=3)

# 勾配の大きさ
gradient_magnitude = np.sqrt(sobel_x**2 + sobel_y**2)

# エッジ密度（パーセンテージ）
edge_density = (gradient_magnitude.mean() / 255.0) * 100
```

**特徴**:
- 高い値 = エッジが多い（詳細な画像）
- 低い値 = エッジが少ない（平坦な画像）

---

#### 9. Frequency Ratios（周波数比）- `calculate_frequency_ratios()`

**目的**: 低周波・高周波エネルギー比を計算

**アルゴリズム**: FFT（高速フーリエ変換）

```python
# FFT計算
f_transform = np.fft.fft2(image_gray)
f_shift = np.fft.fftshift(f_transform)
magnitude = np.abs(f_shift)

# 中心から半径r以内を低周波とする
center_h, center_w = h // 2, w // 2
radius = min(center_h, center_w) // 3

# 円形マスクで低周波領域を定義
y, x = np.ogrid[:h, :w]
mask = (x - center_w)**2 + (y - center_h)**2 <= radius**2

low_freq_energy = np.sum(magnitude[mask])
high_freq_energy = np.sum(magnitude[~mask])
total_energy = low_freq_energy + high_freq_energy

low_freq_ratio = low_freq_energy / total_energy
high_freq_ratio = high_freq_energy / total_energy
```

**特徴**:
- 低周波比が高い = 平坦・ボケた画像
- 高周波比が高い = 詳細・シャープな画像

---

### 計算時の注意事項

#### ブロックサイズへの対応

すべてのメトリクス計算関数は**あらゆるサイズのブロック**に対応しています：

- **大きいブロック**（64x64, 128x128等）: 標準アルゴリズムを使用
- **小さいブロック**（8x8, 16x16等）: 適応的に調整（カーネルサイズ、量子化レベル等）
- **非常に小さいブロック**（<4x4）: 簡易的な代替手法（標準偏差ベース等）

詳細は `import_ground_truth_data.py` の各関数の実装を参照してください。

#### エラー処理

各関数には例外処理とフォールバック処理が実装されています：
- GLCM計算失敗時 → Sobelベースに切り替え
- FFT計算失敗時 → 標準偏差ベースに切り替え
- 空ブロック → 0.0またはNaNを返す

#### 必須ライブラリ

```python
import cv2                          # OpenCV (画像処理)
import numpy as np                  # NumPy (数値計算)
from scipy import ndimage           # SciPy (画像処理)
from skimage.feature import graycomatrix, graycoprops  # scikit-image (GLCM)
```

---

## データインポート処理（詳細）

### 実行コマンド

```bash
python import_ground_truth_data.py \
  --root_dir /path/to/detailed_YYYYMMDD_HHMMSS \
  --db_path ground_truth_analysis.db \
  --original_images_dir /path/to/images_base \
  --processed_images_dir /path/to/processed_images
```

### 処理内容

1. **グローバルメトリクスの登録**
   - `analysis_results.json`から読み込み
   - `global_comparison_metrics`テーブルに保存

2. **ローカルメトリクスの計算・登録**
   - `p6_local_quality_data.csv`からブロック位置を読み込み
   - 元画像・処理済み画像から各ブロックを切り出し
   - 以下のメトリクスを計算（元画像・処理済み画像の両方）:
     - エントロピー（entropy）
     - アーティファクト（artifact_block）
     - コントラスト（contrast）
     - シャープネス（sharpness）
     - テクスチャ（texture）
     - ノイズ（noise）
     - エッジ（edges）
     - リンギング（artifact_ringing）
     - 低周波比（low_freq_ratio）
     - 高周波比（high_freq_ratio）
   - `local_comparison_metrics`テーブルに保存

### データベーススキーマ

#### `global_comparison_metrics`テーブル

```sql
CREATE TABLE global_comparison_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model_id TEXT NOT NULL,
    image_id TEXT NOT NULL,
    original_image_path TEXT,
    processed_image_path TEXT,
    timestamp TEXT,
    ssim_vs_original REAL,
    ms_ssim_vs_original REAL,
    psnr_vs_original REAL,
    -- ... 全グローバルメトリクス ...
    UNIQUE(model_id, image_id)
);
```

#### `local_comparison_metrics`テーブル

```sql
CREATE TABLE local_comparison_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model_id TEXT NOT NULL,
    image_id TEXT NOT NULL,
    row INTEGER NOT NULL,
    col INTEGER NOT NULL,
    local_ssim REAL NOT NULL,
    pixel_y_start INTEGER,
    pixel_x_start INTEGER,
    pixel_y_end INTEGER,
    pixel_x_end INTEGER,
    entropy_original_block REAL,
    entropy_processed_block REAL,
    artifact_block_original_block REAL,
    artifact_block_processed_block REAL,
    contrast_original_block REAL,
    contrast_processed_block REAL,
    sharpness_original_block REAL,
    sharpness_processed_block REAL,
    texture_original_block REAL,
    texture_processed_block REAL,
    noise_original_block REAL,
    noise_processed_block REAL,
    edges_original_block REAL,
    edges_processed_block REAL,
    artifact_ringing_original_block REAL,
    artifact_ringing_processed_block REAL,
    low_freq_ratio_original_block REAL,
    low_freq_ratio_processed_block REAL,
    high_freq_ratio_original_block REAL,
    high_freq_ratio_processed_block REAL,
    FOREIGN KEY (model_id, image_id)
        REFERENCES global_comparison_metrics(model_id, image_id)
);
```

## LFV検出の前提条件

LFV分析を実行するには、以下のデータが必須です：

### 最小限の要件（CSV出力のみ）

- `local_ssim` ≥ 0.95（高いSSIM）
- ブロック単位のメトリクス（`*_original_block`, `*_processed_block`）
  - これらは`import_ground_truth_data.py`が自動計算するため、画像ファイルが必要

### 推奨される要件（完全分析）

- すべてのグローバルメトリクス
- すべてのローカルメトリクス
- 元画像・処理済み画像ファイル

## 別アプリケーションの実装ガイドライン

### 出力すべきデータ

1. **`analysis_results.json`の生成**
   - 画像全体の品質メトリクスを計算
   - JSON形式で保存（上記フォーマットに従う）

2. **`p6_local_quality_data.csv`の生成**
   - 画像をブロック分割（64x64または128x128推奨）
   - 各ブロックのSSIMを計算
   - CSV形式で保存（上記フォーマットに従う）

3. **画像ファイルの配置**
   - 元画像: `images_base/`ディレクトリ
   - 処理済み画像: 画像IDディレクトリまたは指定ディレクトリ
   - パスを`analysis_results.json`に記録

### 品質チェックリスト

- [ ] ディレクトリ名が`detailed_*`で始まる
- [ ] `analysis_results.json`が存在し、有効なJSON形式
- [ ] `original_path`と`image2_path`が正しく設定されている
- [ ] `ssim.img2_vs_original`が存在する
- [ ] `p6_local_quality_data.csv`が存在し、有効なCSV形式
- [ ] 必須カラム（row, col, local_ssim, pixel_*）が存在する
- [ ] 画像ファイルが読み込み可能
- [ ] 元画像と処理済み画像のサイズが一致

## トラブルシューティング

### エラー: "JSON or CSV file not found"
- `analysis_results.json`または`p6_local_quality_data.csv`が存在しない
- ディレクトリ構造を確認

### エラー: "Could not find original/processed image"
- 画像パスが正しくない
- `--original_images_dir`、`--processed_images_dir`を明示的に指定

### エラー: "SQLite error during insertion"
- データ型が不正（文字列が数値フィールドに入っているなど）
- NULL値が必須フィールドに入っている
- JSONの構造を確認

## 参考情報

- データベース作成: `import_ground_truth_data.py`
- LFV検出: `extract_lfv_blocks_db.py`
- 閾値の根拠: `LFV_THRESHOLD_RATIONALE.md`
- 分析ガイド: `GROUND_TRUTH_ANALYSIS_GUIDE.md`

## バージョン情報

- 作成日: 2025-11-19
- バージョン: 1.0
- LFV分析システム対応バージョン: 1.0（SSIM ≥ 0.95、データドリブン閾値）
