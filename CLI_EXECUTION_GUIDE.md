# CLI実行ガイド

このドキュメントでは、主要な分析スクリプトのCLI実行方法を説明します。

---

## 1. Perfect SSIM ブロック抽出

SSIM=1.0（完全一致）ブロックの詳細分析を実行します。

### 実行コマンド

```bash
python extract_perfect_ssim_blocks_db.py \
  --db_path /path/to/ground_truth_analysis.db \
  --lfv_csv /path/to/lfv_blocks.csv \
  --output_dir /path/to/output
```

### 引数

| 引数 | デフォルト | 説明 |
|------|-----------|------|
| `--db_path` | `ground_truth_analysis.db` | SQLiteデータベースのパス |
| `--lfv_csv` | `lfv_blocks.csv` | LFVブロックCSVのパス |
| `--output_dir` | `.` | 出力ディレクトリ |

### 出力ファイル

- `perfect_ssim_summary.csv` - 統計サマリー
- `perfect_ssim_lfv_blocks.csv` - SSIM=1.0でLFV判定されたブロック
- `perfect_ssim_non_lfv_blocks.csv` - SSIM=1.0で非LFVのブロック
- `perfect_ssim_comparison_report.md` - 比較レポート

### 実行例

```bash
python extract_perfect_ssim_blocks_db.py \
  --db_path ground_truth_analysis_20251117_213421/1.7.1/ground_truth_analysis.db \
  --lfv_csv ground_truth_analysis_20251117_213421/1.7.1/lfv_blocks.csv \
  --output_dir ground_truth_analysis_20251117_213421/1.7.1
```

---

## 2. Delta閾値計算

SSIM≥0.95のブロックから統計的に閾値を算出します。

### 実行コマンド

```bash
python analyze_delta_statistics.py \
  --db_path /path/to/ground_truth_analysis.db \
  --ssim_threshold 0.95
```

### 引数

| 引数 | デフォルト | 説明 |
|------|-----------|------|
| `--db_path` | 必須 | SQLiteデータベースのパス |
| `--ssim_threshold` | `0.95` | SSIM閾値 |

### 出力ファイル

- `delta_thresholds_ssim0.95_*.csv` - 推奨閾値
- `delta_statistics_report_ssim0.95_*.txt` - 詳細統計レポート

### 実行例

```bash
python analyze_delta_statistics.py \
  --db_path ground_truth_analysis_20251117_213421/1.7.1/ground_truth_analysis.db
```

---

## 3. LFVブロック抽出

SQLiteデータベースからLFVブロックを抽出します。

### 実行コマンド

```bash
python extract_lfv_blocks_db.py \
  --db_path /path/to/ground_truth_analysis.db \
  --output_dir /path/to/output \
  --ssim_threshold 0.95 \
  --artifact_threshold 4.38 \
  --noise_threshold 0.0009 \
  --texture_threshold 4.65 \
  --sharpness_threshold 556.6 \
  --edges_threshold 4.74
```

### 主要引数

| 引数 | デフォルト | 説明 |
|------|-----------|------|
| `--db_path` | `ground_truth_analysis.db` | SQLiteデータベースのパス |
| `--output_dir` | `.` | 出力ディレクトリ |
| `--ssim_threshold` | `0.95` | SSIM閾値 |
| `--artifact_threshold` | `4.38` | Δartifact閾値 |
| `--noise_threshold` | `0.0009` | Δnoise閾値 |
| `--texture_threshold` | `4.65` | Δtexture閾値 |
| `--sharpness_threshold` | `556.6` | Δsharpness閾値 |
| `--edges_threshold` | `4.74` | Δedges閾値 |

### 出力ファイル

- `lfv_blocks.csv` - LFVブロックの詳細データ
- `lfv_summary.csv` - 統計サマリー

---

## 4. 境界バイアス原因分析

LFVブロックの境界部vs中央部の比較分析を実行します。

### 実行コマンド

```bash
python analyze_boundary_bias_cause.py \
  --lfv_csv /path/to/lfv_blocks.csv \
  --output_dir /path/to/output
```

### 引数

| 引数 | デフォルト | 説明 |
|------|-----------|------|
| `--lfv_csv` | 必須 | LFVブロックCSVのパス |
| `--output_dir` | `.` | 出力ディレクトリ |

### 出力ファイル

- `boundary_bias_analysis_*.csv` - 境界バイアス分析結果
- `boundary_trigger_analysis_*.csv` - トリガー因子分析結果

### 実行例

```bash
python analyze_boundary_bias_cause.py \
  --lfv_csv ground_truth_analysis_20251117_213421/1.7.1/lfv_blocks.csv \
  --output_dir ground_truth_analysis_20251117_213421/1.7.1
```

---

## 注意事項

- すべてのパスは絶対パスまたはカレントディレクトリからの相対パスで指定
- 大きなデータベース（7GB以上）の処理には数分〜数十分かかる場合があります
- GUIからも同じ機能を実行できます（グラウンドトゥルースタブ）

---

## 更新履歴

- **2025-11-22**: 初版作成（v1.7.2）
