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
- `db_checksum.txt` - SHA-256チェックサム

### 2. LFVブロック抽出時

```bash
python extract_lfv_blocks_db.py --db_path ground_truth_analysis.db --output_dir output
```

**生成されるファイル:**
- `lfv_blocks.csv` - LFVブロック詳細
- `lfv_summary.csv` - LFVサマリー
- `checksums.txt` - SHA-256チェックサム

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

## チェックサムファイルの形式

```
SHA-256 Checksums for Data Integrity Verification
============================================================
Generated: 2025-11-24 12:34:56
============================================================

SHA256(lfv_blocks.csv) = a1b2c3d4e5f6...
SHA256(lfv_summary.csv) = 1a2b3c4d5e6f...
```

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
