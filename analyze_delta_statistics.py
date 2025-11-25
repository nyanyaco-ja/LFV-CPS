"""
Delta統計分析スクリプト

目的:
- SSIM≥0.95の全ブロックのDelta値の統計分析
- 適切なLFV検出閾値の推定（データに基づく）
- 外れ値検出による閾値設定
"""

import sqlite3
import pandas as pd
import numpy as np
import argparse
from datetime import datetime
from pathlib import Path
import sys
from io import StringIO
import hashlib
import os

def calculate_sha256(file_path):
    """ファイルのSHA-256ハッシュ値を計算"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def save_checksums(output_dir, file_list):
    """チェックサムファイルを保存"""
    checksums_path = os.path.join(output_dir, 'checksums_delta_statistics.txt')
    with open(checksums_path, 'w', encoding='utf-8') as f:
        f.write("SHA-256 Checksums for Data Integrity Verification\n")
        f.write("=" * 60 + "\n")
        f.write(f"Generated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")

        for file_path in file_list:
            if os.path.exists(file_path):
                filename = os.path.basename(file_path)
                hash_value = calculate_sha256(file_path)
                f.write(f"SHA256({filename}) = {hash_value}\n")
                print(f"✓ SHA256({filename}) = {hash_value}")

    print(f"\n✓ Checksums saved to: {checksums_path}")
    return checksums_path

def save_script_manifest(output_dir, script_path):
    """
    分析スクリプトのハッシュ値を保存（再現性保証）

    Parameters:
    -----------
    output_dir : str
        出力ディレクトリ
    script_path : str
        実行中のスクリプトパス（通常は __file__）
    """
    manifest_path = os.path.join(output_dir, 'analysis_script_manifest.txt')

    script_name = os.path.basename(script_path)
    script_hash = calculate_sha256(script_path)

    print(f"\n{'='*60}")
    print("Recording analysis script for reproducibility...")
    print(f"{'='*60}")

    # 既存のマニフェストがあれば読み込む
    existing_entries = []
    if os.path.exists(manifest_path):
        with open(manifest_path, 'r', encoding='utf-8') as f:
            existing_entries = f.readlines()

    # 新しいエントリを追加
    with open(manifest_path, 'a', encoding='utf-8') as f:
        # 初回のみヘッダーを書き込む
        if not existing_entries:
            f.write("=" * 80 + "\n")
            f.write("ANALYSIS SCRIPT MANIFEST\n")
            f.write("Complete Record of Analysis Scripts for Reproducibility\n")
            f.write("=" * 80 + "\n\n")

        f.write(f"[{pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}]\n")
        f.write(f"Script: {script_name}\n")
        f.write(f"SHA-256: {script_hash}\n\n")

    print(f"✓ Script: {script_name}")
    print(f"✓ SHA-256: {script_hash}")
    print(f"✓ Manifest saved to: {manifest_path}")
    print(f"{'='*60}\n")

    return manifest_path

def analyze_delta_statistics(db_path, ssim_threshold=0.95):
    """
    データベースからDelta統計を分析
    """
    print(f"Connecting to database: {db_path}")
    print(f"Analyzing blocks with SSIM ≥ {ssim_threshold}")
    print("=" * 80)
    print()

    try:
        conn = sqlite3.connect(db_path)

        # Count total blocks
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM local_comparison_metrics")
        total_blocks = cursor.fetchone()[0]
        print(f"Total blocks in database: {total_blocks:,}")

        cursor.execute(f"SELECT COUNT(*) FROM local_comparison_metrics WHERE local_ssim >= {ssim_threshold}")
        high_ssim_blocks = cursor.fetchone()[0]
        print(f"Blocks with SSIM ≥ {ssim_threshold}: {high_ssim_blocks:,} ({high_ssim_blocks/total_blocks*100:.2f}%)")
        print()

        # Query for delta statistics
        query = f"""
        SELECT
            (artifact_block_processed_block - artifact_block_original_block) as delta_artifact_block,
            (noise_processed_block - noise_original_block) as delta_noise,
            (artifact_ringing_processed_block - artifact_ringing_original_block) as delta_artifact_ringing,
            (texture_processed_block - texture_original_block) as delta_texture,
            (sharpness_processed_block - sharpness_original_block) as delta_sharpness,
            (edges_processed_block - edges_original_block) as delta_edges
        FROM local_comparison_metrics
        WHERE local_ssim >= {ssim_threshold}
        """

        print(f"Loading data in chunks (this may take a few minutes)...")

        # Process in chunks
        chunk_size = 100000
        chunks = []
        for chunk in pd.read_sql_query(query, conn, chunksize=chunk_size):
            chunks.append(chunk)
            print(f"  Loaded {sum(len(c) for c in chunks):,} rows...")

        df = pd.concat(chunks, ignore_index=True)
        print(f"\nTotal rows loaded: {len(df):,}")
        print()

        # Statistical analysis
        print("=" * 80)
        print("DELTA STATISTICS ANALYSIS")
        print("=" * 80)
        print()

        metrics = {
            'delta_artifact_block': 'Artifact Block',
            'delta_noise': 'Noise',
            'delta_artifact_ringing': 'Artifact Ringing',
            'delta_texture': 'Texture',
            'delta_sharpness': 'Sharpness',
            'delta_edges': 'Edges'
        }

        results = {}

        for col, name in metrics.items():
            print(f"{name}:")
            print("-" * 80)

            data = df[col].dropna()

            # Basic statistics
            mean = data.mean()
            std = data.std()
            median = data.median()
            q25 = data.quantile(0.25)
            q75 = data.quantile(0.75)
            q95 = data.quantile(0.95)
            q99 = data.quantile(0.99)
            q999 = data.quantile(0.999)
            min_val = data.min()
            max_val = data.max()

            print(f"  Count:      {len(data):>12,}")
            print(f"  Mean:       {mean:>12.6f}")
            print(f"  Std Dev:    {std:>12.6f}")
            print(f"  Median:     {median:>12.6f}")
            print(f"  Min:        {min_val:>12.6f}")
            print(f"  Max:        {max_val:>12.6f}")
            print()
            print(f"  Percentiles:")
            print(f"    25th:     {q25:>12.6f}")
            print(f"    75th:     {q75:>12.6f}")
            print(f"    95th:     {q95:>12.6f}")
            print(f"    99th:     {q99:>12.6f}")
            print(f"    99.9th:   {q999:>12.6f}")
            print()

            # Outlier detection methods
            # Method 1: Mean + 3σ (99.7% coverage)
            threshold_3sigma = mean + 3 * std

            # Method 2: 99th percentile
            threshold_99p = q99

            # Method 3: 99.9th percentile (stricter)
            threshold_999p = q999

            # Method 4: IQR method
            iqr = q75 - q25
            threshold_iqr = q75 + 1.5 * iqr

            print(f"  Proposed Thresholds:")
            print(f"    Mean + 3σ:      {threshold_3sigma:>12.6f}  (covers 99.7%)")
            print(f"    99th percentile: {threshold_99p:>12.6f}  (1% outliers)")
            print(f"    99.9th percentile: {threshold_999p:>12.6f}  (0.1% outliers)")
            print(f"    IQR method:     {threshold_iqr:>12.6f}  (Q3 + 1.5*IQR)")
            print()

            # Count outliers with current default threshold
            current_defaults = {
                'delta_artifact_block': 5.0,
                'delta_noise': 0.05,
                'delta_artifact_ringing': 2.5,  # artifact_threshold * 0.5
                'delta_texture': 3.0,
                'delta_sharpness': -100.0,
                'delta_edges': -5.0
            }

            if col in current_defaults:
                current_threshold = current_defaults[col]
                if col in ['delta_sharpness', 'delta_edges']:
                    # For negative thresholds
                    outliers = (data < current_threshold).sum()
                else:
                    outliers = (data > current_threshold).sum()

                outlier_rate = outliers / len(data) * 100
                print(f"  Current Default Threshold: {current_threshold:>12.6f}")
                print(f"    Outliers detected: {outliers:>12,} ({outlier_rate:.4f}%)")
                print()

            results[col] = {
                'mean': mean,
                'std': std,
                'median': median,
                'q99': q99,
                'q999': q999,
                'threshold_3sigma': threshold_3sigma,
                'threshold_99p': threshold_99p,
                'threshold_999p': threshold_999p
            }

        # Recommendations
        print("=" * 80)
        print("RECOMMENDED THRESHOLDS (Based on 99th percentile)")
        print("=" * 80)
        print()
        print("Rationale: 99th percentile captures 99% of normal variation,")
        print("           detecting only the most extreme 1% as LFV.")
        print()

        recommendations = {
            'delta_artifact_block': results['delta_artifact_block']['q99'],
            'delta_noise': results['delta_noise']['q99'],
            'delta_artifact_ringing': results['delta_artifact_ringing']['q99'],
            'delta_texture': results['delta_texture']['q99'],
            'delta_sharpness': results['delta_sharpness']['median'] - 3 * results['delta_sharpness']['std'],  # Lower tail
            'delta_edges': results['delta_edges']['median'] - 3 * results['delta_edges']['std']  # Lower tail
        }

        print("Recommended GUI defaults:")
        print("-" * 80)
        for key, value in recommendations.items():
            metric_name = metrics.get(key, key)
            # Round to reasonable precision
            if 'noise' in key:
                rounded = round(value, 4)
            elif 'sharpness' in key:
                rounded = round(value, 1)
            else:
                rounded = round(value, 2)

            print(f"  {metric_name:20s}: {rounded:>10}")

        print()
        print("=" * 80)

        conn.close()

        return recommendations

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

def main():
    parser = argparse.ArgumentParser(description="Analyze delta statistics for LFV threshold determination")
    parser.add_argument('--db_path', required=True, help='Path to ground_truth_analysis.db')
    parser.add_argument('--ssim_threshold', type=float, default=0.95, help='SSIM threshold (default: 0.95)')
    parser.add_argument('--output_dir', default='.', help='Output directory for CSV results')

    args = parser.parse_args()

    # 出力ディレクトリの決定（早期に確定）
    if args.output_dir != '.':
        output_dir = Path(args.output_dir)
    else:
        db_path = Path(args.db_path)
        output_dir = db_path.parent
    output_dir.mkdir(parents=True, exist_ok=True)

    # Record analysis script before starting (for reproducibility)
    save_script_manifest(str(output_dir), __file__)

    # stdoutをキャプチャしてレポートを保存
    old_stdout = sys.stdout
    sys.stdout = captured_output = StringIO()

    recommendations = analyze_delta_statistics(args.db_path, args.ssim_threshold)

    # stdoutを元に戻す
    report_content = captured_output.getvalue()
    sys.stdout = old_stdout

    # コンソールにも出力
    print(report_content)

    if recommendations:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # CSV出力（推奨閾値）
        csv_path = output_dir / f"delta_thresholds_ssim{args.ssim_threshold}_{timestamp}.csv"
        rows = []
        for metric, value in recommendations.items():
            # 適切な丸め
            if 'noise' in metric:
                rounded = round(value, 4)
            elif 'sharpness' in metric:
                rounded = round(value, 1)
            else:
                rounded = round(value, 2)
            rows.append({
                'metric': metric,
                'recommended_threshold': rounded,
                'raw_value': value
            })

        df = pd.DataFrame(rows)
        df.to_csv(csv_path, index=False)
        print(f"\n推奨閾値を保存しました: {csv_path}")

        # TXT出力（詳細レポート）
        txt_path = output_dir / f"delta_statistics_report_ssim{args.ssim_threshold}_{timestamp}.txt"
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(report_content)
        print(f"詳細レポートを保存しました: {txt_path}")

        # Calculate and save SHA-256 checksums for data integrity
        print(f"\n{'='*60}")
        print("Calculating SHA-256 checksums for data integrity...")
        print(f"{'='*60}")
        output_files = [str(csv_path), str(txt_path)]
        save_checksums(str(output_dir), output_files)

if __name__ == "__main__":
    main()
