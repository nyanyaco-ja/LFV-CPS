# データ完全性検証ガイド

## 概要

LFV分析システムでは、学術データの完全性を保証するため、**SHA-256ハッシュ値**を使用してCSVファイルの改ざん検証を行います。

## SHA-256チェックサムとは

SHA-256（Secure Hash Algorithm 256-bit）は暗号学的ハッシュ関数の一種で、以下の特性があります：

- **一方向性**: ハッシュ値からファイル内容を復元することは不可能
- **衝突耐性**: 異なるファイルから同じハッシュ値が生成される確率は極めて低い
- **改変検知**: ファイルが1ビットでも変更されると、ハッシュ値は完全に変わる

## チェックサムファイルの生成

LFV分析結果のCSVファイルとデータベースファイルを生成すると、自動的にチェックサムファイルが作成されます。

### 1. Ground Truth DBインポート時

```bash
python import_ground_truth_data.py --root_dir detailed_xxx --db_path ground_truth_analysis.db
```

**生成されるファイル:**
- `ground_truth_analysis.db` - グラウンドトゥルースデータベース
- `db_checksum.txt` - SHA-256チェックサム（簡易版）
- `ground_truth_manifest.txt` - **完全なマニフェストファイル（推奨）**

**マニフェストファイルの内容：**
- データベースのSHA-256ハッシュとメタデータ
- 全ての元データファイル（PNG、JSON、CSV）のハッシュ値
- インポート統計情報
- システム情報とパラメータ
- 検証手順

### 2. LFVブロック抽出時

```bash
python extract_lfv_blocks_db.py --db_path ground_truth_analysis.db --output_dir output
```

**生成されるファイル:**
- `lfv_blocks.csv` - LFVブロック詳細
- `lfv_summary.csv` - LFVサマリー
- `checksums.txt` - SHA-256チェックサム
- `analysis_script_manifest.txt` - スクリプトハッシュ記録

### 3. Perfect SSIM抽出時

```bash
python extract_perfect_ssim_blocks_db.py --db_path ground_truth_analysis.db --lfv_csv lfv_blocks.csv --output_dir output
```

**生成されるファイル:**
- `perfect_ssim_lfv_blocks.csv` - SSIM=1.0のLFVブロック
- `perfect_ssim_non_lfv_blocks.csv` - SSIM=1.0の非LFVブロック
- `perfect_ssim_summary.csv` - サマリー
- `perfect_ssim_comparison_report.md` - 比較レポート
- `checksums_perfect_ssim.txt` - SHA-256チェックサム
- `analysis_script_manifest.txt` - スクリプトハッシュ記録

### 4. Delta統計分析時

```bash
python analyze_delta_statistics.py --db_path ground_truth_analysis.db --ssim_threshold 0.95 --output_dir output
```

**生成されるファイル:**
- `delta_thresholds_ssim0.95_YYYYMMDD_HHMMSS.csv` - 推奨閾値
- `delta_statistics_report_ssim0.95_YYYYMMDD_HHMMSS.txt` - 詳細レポート
- `checksums_delta_statistics.txt` - SHA-256チェックサム
- `analysis_script_manifest.txt` - スクリプトハッシュ記録

### 5. 破綻モード（Catastrophic Failure）抽出時

```bash
python extract_catastrophic_blocks_db.py --db_path ground_truth_analysis.db --output_dir output
```

**生成されるファイル:**
- `catastrophic_blocks.csv` - 破綻モードブロック詳細（SSIM ≤ 0.01）
- `catastrophic_summary.csv` - サマリー統計
- `catastrophic_by_image.csv` - 画像別集計
- `checksums_catastrophic.txt` - SHA-256チェックサム
- `analysis_script_manifest.txt` - スクリプトハッシュ記録

**破綻モードの定義:**
- SSIM ≤ 0.01（構造的類似度が極端に低い）
- 処理により画像構造が完全に崩壊したブロック
- LFV（高SSIM+劣化）とは対極の現象

### 6. 空間分布分析時

```bash
python analyze_spatial_distribution_db.py --db_path ground_truth_analysis.db --output_dir output
```

**生成されるファイル:**
- `spatial_distribution_analysis.csv` - 画像別・境界/中心別の集計（軽量）
- `spatial_distribution_detailed.csv` - 全ブロック詳細（オプション、約20GB）
- `checksums_spatial_distribution.txt` - SHA-256チェックサム
- `analysis_script_manifest.txt` - スクリプトハッシュ記録

**詳細CSV生成（オプション）:**
```bash
python analyze_spatial_distribution_db.py --db_path ground_truth_analysis.db --output_dir output --export_detailed_csv
```

### 7. 破綻モード主要因子分析（FDC分析）

```bash
python analyze_catastrophic_failure_factors.py --catastrophic_csv catastrophic_blocks.csv --output_dir output
```

**生成されるファイル:**
- `catastrophic_fdc_by_block.csv` - ブロック別FDC詳細
- `catastrophic_fdc_summary.csv` - 因子別統計サマリー
- `catastrophic_dominant_factors.csv` - 支配因子分布
- `catastrophic_fdc_report.md` - 包括的レポート
- `checksums_catastrophic_fdc.txt` - SHA-256チェックサム
- `analysis_script_manifest.txt` - スクリプトハッシュ記録

**FDC（失敗支配係数）の定義:**
```
FDC_i = |Delta_i| / Σ|Delta_j|
```
- 各劣化因子の絶対値の寄与度（0～1）
- 中心ブロックのみを対象（境界効果を除外）
- 主要な失敗要因を客観的に特定

### 8. 破綻モード崩壊閾値分析（Threshold Analysis）

```bash
python analyze_catastrophic_thresholds.py --db_path ground_truth_analysis.db --output_dir output
```

**生成されるファイル:**
- `catastrophic_thresholds_summary.csv` - 全因子の最適閾値サマリー
- `catastrophic_thresholds_report.md` - 工学的証明レポート
- `checksums_catastrophic_thresholds.txt` - SHA-256チェックサム
- `analysis_script_manifest.txt` - スクリプトハッシュ記録

**分析内容:**
- **DB直接アクセス**: 約20GBのCSV生成不要、メモリ効率的
- **中心ブロックのみ**: 境界効果を除外した純粋な処理失敗を分析
- **ROC曲線分析**: 全10因子の最適閾値を計算
- **Youden Index**: 感度 + 特異度 - 1 による最適化
- **統計的検定**: Mann-Whitney U検定（p値）
- **AUCランキング**: 判別性能の定量評価
- **崩壊トリガー特定**: SSIM ≤ 0.01を引き起こす具体的閾値

**工学的証明:**
- ΔSharpness等の具体的な崩壊閾値を提示
- 処理パラメータ最適化の指針
- 破綻予測の判定基準

**メリット:**
- 20GBの`spatial_distribution_detailed.csv`生成不要
- メモリ使用量を大幅削減
- 実行時間が数分→数秒に短縮

## チェックサムファイルの形式

### 簡易版（`db_checksum.txt`, `checksums.txt`）

```
SHA-256 Checksums for Data Integrity Verification
============================================================
Generated: 2025-11-24 12:34:56
============================================================

SHA256(lfv_blocks.csv) = a1b2c3d4e5f6...
SHA256(lfv_summary.csv) = 1a2b3c4d5e6f...
```

### 完全版（`ground_truth_manifest.txt`）

完全なマニフェストファイルには以下の情報が含まれます：

```
================================================================================
GROUND TRUTH DATABASE MANIFEST
Complete Record for Data Integrity and Reproducibility
================================================================================

Generated: 2025-11-24 12:34:56

================================================================================
DATABASE FILE
================================================================================

Filename: ground_truth_analysis.db
Size: 7,500,000,000 bytes (6.99 GB)
SHA-256: a1b2c3d4e5f6...

================================================================================
IMPORT STATISTICS
================================================================================

Models: 1
Images: 1817
Global Records: 1817
Local Block Records: 1,123,456

================================================================================
SOURCE DATA FILE HASHES (SHA-256)
================================================================================

[ORIGINAL IMAGES] Count: 1817
--------------------------------------------------------------------------------
1a2b3c4d...  images_base/00000001_000.png
2b3c4d5e...  images_base/00000002_000.png
... and 1815 more files

[PROCESSED IMAGES] Count: 1817
--------------------------------------------------------------------------------
3c4d5e6f...  00000001_000_LR_bicubic_x0.50.png
... and 1816 more files

[ANALYSIS JSON FILES] Count: 1817
[ANALYSIS CSV FILES] Count: 1817
...

================================================================================
SYSTEM INFORMATION
================================================================================

Python Version: 3.11.5
Platform: Windows 10
Machine: AMD64

================================================================================
IMPORT PARAMETERS
================================================================================

Root Directory: [REDACTED]/detailed_20251115_060653
Original Images Dir: [REDACTED]/images_base
Processed Images Dir: [REDACTED]/detailed_20251115_060653
SQLite PRAGMA cache_size: -2000000 (2GB)

================================================================================
VERIFICATION INSTRUCTIONS
================================================================================

To verify database integrity:
1. Calculate SHA-256 hash of ground_truth_analysis.db
2. Compare with the hash listed in 'DATABASE FILE' section
3. Use verify_checksums.py for CSV output verification

To verify complete reproducibility:
1. Verify all source data file hashes match
2. Re-run import with same parameters
3. Compare resulting database hash
```

## 分析スクリプトのハッシュ記録

### 概要

再現性を保証するため、全ての分析スクリプトは実行前に自身のSHA-256ハッシュ値を記録します。

### スクリプトマニフェストファイル（`analysis_script_manifest.txt`）

分析スクリプトを実行すると、出力ディレクトリに `analysis_script_manifest.txt` が自動生成されます。
このファイルには、実行された全てのスクリプトのハッシュ値とタイムスタンプが記録されます。

**対象スクリプト:**
- `extract_lfv_blocks_db.py` - LFVブロック抽出
- `extract_perfect_ssim_blocks_db.py` - Perfect SSIM抽出
- `extract_catastrophic_blocks_db.py` - 破綻モードブロック抽出
- `analyze_spatial_distribution_db.py` - 空間分布分析
- `analyze_catastrophic_failure_factors.py` - 破綻モード主要因子分析（FDC）
- `analyze_catastrophic_thresholds.py` - 破綻モード崩壊閾値分析
- `analyze_delta_statistics.py` - Delta統計分析

**マニフェストファイルの形式:**

```
================================================================================
ANALYSIS SCRIPT MANIFEST
Complete Record of Analysis Scripts for Reproducibility
================================================================================

[2025-11-26 14:30:45]
Script: extract_lfv_blocks_db.py
SHA-256: a1b2c3d4e5f6789...

[2025-11-26 14:35:12]
Script: extract_perfect_ssim_blocks_db.py
SHA-256: 9z8y7x6w5v4u3t2s...

[2025-11-26 14:40:28]
Script: analyze_spatial_distribution_db.py
SHA-256: 5e6f7g8h9i0j1k2l...

[2025-11-26 14:43:15]
Script: analyze_catastrophic_failure_factors.py
SHA-256: 6f7g8h9i0j1k2l3m...

[2025-11-26 14:45:50]
Script: analyze_delta_statistics.py
SHA-256: 1a2b3c4d5e6f7g8h...
```

### 再現性の検証

同じバージョンのスクリプトで分析を再実行すると：
1. スクリプトのハッシュ値が一致することを確認
2. 同じ入力データであれば、同じ出力が得られることを検証
3. 異なるハッシュ値の場合、スクリプトが変更されたことを検出

### 学術的な利用

**論文投稿時:**
- 分析スクリプトのハッシュ値を記載
- 使用したスクリプトのバージョンを明示
- レビュアーが同じ分析を再現可能

**データ共有時:**
- スクリプトマニフェストを含めて配布
- 受信者が正しいスクリプトバージョンを使用していることを確認

## データ完全性の検証

### GUIから実行

1. CSVファイルと同じディレクトリに `checksums.txt` があることを確認
2. ログウィンドウにハッシュ値が表示されます

### コマンドラインから検証

```bash
python verify_checksums.py --checksums_file checksums.txt
```

**出力例（検証成功）:**
```
============================================================
Data Integrity Verification
============================================================
Checksums file: checksums.txt

✓ lfv_blocks.csv: OK
✓ lfv_summary.csv: OK

============================================================
Verification Summary
============================================================
✓ Verified:  2
❌ Failed:    0
⚠️  Missing:   0

✓ All files verified successfully!
  Data integrity confirmed.
```

**出力例（検証失敗）:**
```
============================================================
Data Integrity Verification
============================================================
Checksums file: checksums.txt

✓ lfv_blocks.csv: OK
❌ lfv_summary.csv: FAILED
   Expected: a1b2c3d4e5f6...
   Actual:   9z8y7x6w5v4u...

============================================================
Verification Summary
============================================================
✓ Verified:  1
❌ Failed:    1
⚠️  Missing:   0

❌ Verification failed!
  Data may have been modified or corrupted.
```

## 学術的な利用

### 論文投稿時

1. データセットと共にチェックサムファイルを提出
2. レビュアーや読者がデータの完全性を検証可能
3. 改ざんされていないことを証明

### データ共有時

1. チェックサムファイルを含めて配布
2. 受信者がダウンロード後に検証
3. 転送エラーや改ざんを検出

### 長期保存時

1. 定期的にチェックサムを検証
2. データの劣化や破損を早期発見
3. バックアップの整合性確認

## よくある質問

### Q1: チェックサムファイルを紛失した場合は？

A: 元のデータから再生成してください。ただし、元のデータが改変されていないことを保証できません。

### Q2: チェックサムが一致しない場合は？

A: 以下の可能性があります：
- ファイルが改ざんされた
- ファイルが破損した
- 異なるバージョンのファイル

元のデータから再度CSVを生成するか、バックアップから復元してください。

### Q3: 他のハッシュ関数（MD5、SHA-1）との違いは？

A: SHA-256は以下の点で優れています：
- MD5、SHA-1は暗号学的に破られている
- SHA-256は現在も安全性が保たれている
- 学術データの完全性検証には SHA-256 以上が推奨

## 参考情報

- [NIST - Secure Hashing](https://csrc.nist.gov/projects/hash-functions)
- [SHA-256 Specification (FIPS 180-4)](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.180-4.pdf)

---

**重要**: チェックサムファイルは読み取り専用で保存し、改ざんされないようにしてください。
