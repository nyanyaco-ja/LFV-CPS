"""
SSIM = 1.0（完全一致）ブロックの完全抽出と比較スクリプト（SQLiteベース）

目的:
- SSIM = 1.0のブロックを全て抽出（SQLiteから直接）
- 劣化因子の値も全て含める
- LFVブロック（劣化あり）と非LFVブロック（劣化なし）を比較
- 究極の逆説的破綻の証拠を提示
- メモリ効率的：20GB CSVファイル不要
"""

import sqlite3
import pandas as pd
import argparse
import os
import hashlib

def calculate_sha256(file_path):
    """ファイルのSHA-256ハッシュ値を計算"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def save_checksums(output_dir, file_list):
    """チェックサムファイルを保存"""
    checksums_path = os.path.join(output_dir, 'checksums_perfect_ssim.txt')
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

def extract_perfect_ssim_blocks_db(db_path, lfv_csv, output_dir):
    """
    SSIM = 1.0のブロックを全て抽出し、LFV/非LFVで分類（SQLiteベース）

    Parameters:
    -----------
    db_path : str
        ground_truth_analysis.db のパス
    lfv_csv : str
        lfv_blocks.csvのパス（LFV判定に使用）
    output_dir : str
        出力ディレクトリ
    """
    # Record analysis script before starting (for reproducibility)
    os.makedirs(output_dir, exist_ok=True)
    save_script_manifest(output_dir, __file__)

    print("=" * 80)
    print("SSIM = 1.0 (Perfect Match) Block Extraction (SQLite-based)")
    print("=" * 80)
    print()

    try:
        conn = sqlite3.connect(db_path)

        # Check if table exists
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='local_comparison_metrics';")
        if cursor.fetchone() is None:
            print("Error: 'local_comparison_metrics' table not found in the database.")
            return

        # LFVブロックのIDセットを作成
        print("Loading LFV block IDs...")
        df_lfv = pd.read_csv(lfv_csv)
        lfv_ids = set(zip(df_lfv['model_id'], df_lfv['image_id'], df_lfv['row'], df_lfv['col']))
        print(f"LFV blocks loaded: {len(df_lfv):,}")
        print()

        # Total blocks count
        cursor.execute("SELECT COUNT(*) FROM local_comparison_metrics")
        total_blocks = cursor.fetchone()[0]
        print(f"Total blocks in database: {total_blocks:,}")

        # SSIM = 1.0 blocks count
        cursor.execute("SELECT COUNT(*) FROM local_comparison_metrics WHERE local_ssim = 1.0")
        perfect_count = cursor.fetchone()[0]
        print(f"SSIM = 1.0 blocks found: {perfect_count:,}")

        # Fallback thresholds
        ssim_threshold = 1.0
        if perfect_count == 0:
            print("\nNo blocks with SSIM = 1.0 found.")
            print("Trying SSIM >= 0.9999...")
            cursor.execute("SELECT COUNT(*) FROM local_comparison_metrics WHERE local_ssim >= 0.9999")
            perfect_count = cursor.fetchone()[0]
            print(f"SSIM >= 0.9999 blocks found: {perfect_count:,}")
            ssim_threshold = 0.9999

            if perfect_count == 0:
                print("\nNo blocks with SSIM >= 0.9999 found.")
                print("Trying SSIM >= 0.999...")
                cursor.execute("SELECT COUNT(*) FROM local_comparison_metrics WHERE local_ssim >= 0.999")
                perfect_count = cursor.fetchone()[0]
                print(f"SSIM >= 0.999 blocks found: {perfect_count:,}")
                ssim_threshold = 0.999

        if perfect_count == 0:
            print("\nNo high SSIM blocks found. Exiting.")
            conn.close()
            return

        # Build query for perfect SSIM blocks with deltas and spatial classification
        perfect_query = f"""
        WITH image_bounds AS (
            SELECT
                model_id,
                image_id,
                MAX(row) as max_row,
                MAX(col) as max_col
            FROM local_comparison_metrics
            GROUP BY model_id, image_id
        ),
        blocks_with_deltas AS (
            SELECT
                lcm.model_id,
                lcm.image_id,
                lcm.row,
                lcm.col,
                lcm.local_ssim,
                lcm.pixel_y_start,
                lcm.pixel_x_start,
                lcm.pixel_y_end,
                lcm.pixel_x_end,
                -- Calculate deltas
                (lcm.entropy_processed_block - lcm.entropy_original_block) as delta_entropy,
                (lcm.artifact_block_processed_block - lcm.artifact_block_original_block) as delta_artifact_block,
                (lcm.contrast_processed_block - lcm.contrast_original_block) as delta_contrast,
                (lcm.sharpness_processed_block - lcm.sharpness_original_block) as delta_sharpness,
                (lcm.texture_processed_block - lcm.texture_original_block) as delta_texture,
                (lcm.noise_processed_block - lcm.noise_original_block) as delta_noise,
                (lcm.edges_processed_block - lcm.edges_original_block) as delta_edges,
                (lcm.artifact_ringing_processed_block - lcm.artifact_ringing_original_block) as delta_artifact_ringing,
                (lcm.low_freq_ratio_processed_block - lcm.low_freq_ratio_original_block) as delta_low_freq_ratio,
                (lcm.high_freq_ratio_processed_block - lcm.high_freq_ratio_original_block) as delta_high_freq_ratio,
                -- Keep original values
                lcm.entropy_original_block,
                lcm.artifact_block_original_block,
                lcm.contrast_original_block,
                lcm.sharpness_original_block,
                lcm.texture_original_block,
                lcm.noise_original_block,
                lcm.edges_original_block,
                lcm.artifact_ringing_original_block,
                lcm.low_freq_ratio_original_block,
                lcm.high_freq_ratio_original_block,
                -- Block type classification (2-block margin: rows/cols 0,1 and 126,127)
                CASE
                    WHEN lcm.row <= 1 OR lcm.row >= ib.max_row - 1 OR lcm.col <= 1 OR lcm.col >= ib.max_col - 1
                    THEN 'boundary'
                    ELSE 'center'
                END as block_type
            FROM local_comparison_metrics lcm
            INNER JOIN image_bounds ib ON lcm.model_id = ib.model_id AND lcm.image_id = ib.image_id
            WHERE lcm.local_ssim {'= 1.0' if ssim_threshold == 1.0 else f'>= {ssim_threshold}'}
        )
        SELECT *
        FROM blocks_with_deltas
        """

        print(f"\nExtracting SSIM {'>=' if ssim_threshold != 1.0 else '='} {ssim_threshold} blocks from database...")
        print("(Processing in chunks for memory efficiency)\\n")

        # Process in chunks
        chunk_size = 100000
        perfect_blocks_list = []

        for chunk in pd.read_sql_query(perfect_query, conn, chunksize=chunk_size):
            perfect_blocks_list.append(chunk)
            print(f"Processed {sum(len(c) for c in perfect_blocks_list):,} blocks...")

        if not perfect_blocks_list:
            print("No perfect SSIM blocks found.")
            conn.close()
            return

        perfect_ssim = pd.concat(perfect_blocks_list, ignore_index=True)

        # LFV判定
        print("\nClassifying blocks as LFV or non-LFV...")
        perfect_ssim['is_lfv'] = perfect_ssim.apply(
            lambda row: (row['model_id'], row['image_id'], row['row'], row['col']) in lfv_ids,
            axis=1
        )

        lfv_perfect = perfect_ssim[perfect_ssim['is_lfv']].copy()
        non_lfv_perfect = perfect_ssim[~perfect_ssim['is_lfv']].copy()

        print()
        print("=" * 80)
        print("Classification Results")
        print("=" * 80)
        print(f"Perfect SSIM blocks (LFV):     {len(lfv_perfect):>6,} ← 究極の逆説")
        print(f"Perfect SSIM blocks (non-LFV): {len(non_lfv_perfect):>6,} ← 正常")
        print()

        os.makedirs(output_dir, exist_ok=True)

        # === LFVの完全一致ブロック（究極の逆説） ===
        if len(lfv_perfect) > 0:
            print("=" * 80)
            print("【究極の逆説】SSIM = 1.0 なのに劣化しているブロック")
            print("=" * 80)
            print()

            # 劣化理由を特定
            def identify_degradation(row):
                reasons = []

                # Delta基準
                if row['delta_artifact_block'] > 5.0:
                    reasons.append(f'ΔArtifact:{row["delta_artifact_block"]:.2f}')
                if row['delta_artifact_ringing'] > 2.5:
                    reasons.append(f'ΔRinging:{row["delta_artifact_ringing"]:.2f}')
                if row['delta_texture'] > 3.0:
                    reasons.append(f'ΔTexture:{row["delta_texture"]:.2f}')
                if row['delta_sharpness'] < -100:
                    reasons.append(f'ΔSharpness:{row["delta_sharpness"]:.2f}')
                if row['delta_edges'] < -5.0:
                    reasons.append(f'ΔEdges:{row["delta_edges"]:.2f}')
                if row['delta_noise'] > 0.05:
                    reasons.append(f'ΔNoise:{row["delta_noise"]:.4f}')

                # Absolute基準
                if row['artifact_block_original_block'] > 15.0:
                    reasons.append(f'AbsArtifact:{row["artifact_block_original_block"]:.2f}')
                if row['noise_original_block'] > 0.15:
                    reasons.append(f'AbsNoise:{row["noise_original_block"]:.4f}')
                if row['artifact_ringing_original_block'] > 8.0:
                    reasons.append(f'AbsRinging:{row["artifact_ringing_original_block"]:.2f}')

                return ' | '.join(reasons) if reasons else 'Unknown'

            lfv_perfect['degradation_reasons'] = lfv_perfect.apply(identify_degradation, axis=1)

            # サンプル表示
            print("Top 20 examples:")
            print()
            for idx, row in lfv_perfect.head(20).iterrows():
                print(f"Image: {row['image_id']}, Row: {row['row']:>3}, Col: {row['col']:>3}, Type: {row['block_type']}")
                print(f"  SSIM: {row['local_ssim']:.10f}")
                print(f"  劣化理由: {row['degradation_reasons']}")
                print()

            # CSV保存
            lfv_perfect_path = os.path.join(output_dir, 'perfect_ssim_lfv_blocks.csv')
            lfv_perfect.to_csv(lfv_perfect_path, index=False)
            print(f"✓ Saved: {lfv_perfect_path}")
            print()

            # 統計サマリー
            print("Degradation Factor Statistics (Perfect SSIM + LFV):")
            print("-" * 80)

            stats = {
                'ΔArtifact > 5.0': (lfv_perfect['delta_artifact_block'] > 5.0).sum(),
                'ΔRinging > 2.5': (lfv_perfect['delta_artifact_ringing'] > 2.5).sum(),
                'ΔTexture > 3.0': (lfv_perfect['delta_texture'] > 3.0).sum(),
                'ΔSharpness < -100': (lfv_perfect['delta_sharpness'] < -100).sum(),
                'ΔEdges < -5.0': (lfv_perfect['delta_edges'] < -5.0).sum(),
                'ΔNoise > 0.05': (lfv_perfect['delta_noise'] > 0.05).sum(),
                'AbsArtifact > 15.0': (lfv_perfect['artifact_block_original_block'] > 15.0).sum(),
                'AbsNoise > 0.15': (lfv_perfect['noise_original_block'] > 0.15).sum(),
                'AbsRinging > 8.0': (lfv_perfect['artifact_ringing_original_block'] > 8.0).sum(),
            }

            for factor, count in stats.items():
                percentage = count / len(lfv_perfect) * 100 if len(lfv_perfect) > 0 else 0
                print(f"  {factor:25s}: {count:>6,} ({percentage:>5.1f}%)")
            print()

            # 空間分布
            if 'block_type' in lfv_perfect.columns:
                boundary_count = (lfv_perfect['block_type'] == 'boundary').sum()
                center_count = (lfv_perfect['block_type'] == 'center').sum()
                print("Spatial Distribution (Perfect SSIM + LFV):")
                print("-" * 80)
                print(f"  Boundary: {boundary_count:>6,} ({boundary_count/len(lfv_perfect)*100:>5.1f}%)")
                print(f"  Center:   {center_count:>6,} ({center_count/len(lfv_perfect)*100:>5.1f}%)")
                print()

        # === 非LFVの完全一致ブロック（正常） ===
        if len(non_lfv_perfect) > 0:
            non_lfv_perfect_path = os.path.join(output_dir, 'perfect_ssim_non_lfv_blocks.csv')
            non_lfv_perfect.to_csv(non_lfv_perfect_path, index=False)
            print(f"✓ Saved: {non_lfv_perfect_path}")
            print()

        # === 比較レポート生成 ===
        report_path = os.path.join(output_dir, 'perfect_ssim_comparison_report.md')

        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("# Perfect SSIM (1.0) Blocks - Comparison Report\\n\\n")

            f.write("## Summary\\n\\n")
            f.write(f"- Total blocks with SSIM {'>=' if ssim_threshold != 1.0 else '='} {ssim_threshold}: {len(perfect_ssim):,}\\n")
            f.write(f"- **LFV blocks (Paradoxical Failure)**: {len(lfv_perfect):,}\\n")
            f.write(f"- Non-LFV blocks (Normal): {len(non_lfv_perfect):,}\\n\\n")

            if len(lfv_perfect) > 0:
                f.write("## 【究極の逆説】Perfect SSIM but Degraded\\n\\n")
                f.write("These blocks have SSIM = 1.0 (perfect structural match) but are detected as LFV due to local metric degradation.\\n\\n")

                f.write("### Top 50 Examples\\n\\n")
                f.write("| Image ID | Row | Col | Block Type | SSIM | Degradation Reasons |\\n")
                f.write("|----------|----:|----:|------------|-----:|---------------------|\\n")

                for _, row in lfv_perfect.head(50).iterrows():
                    f.write(f"| {row['image_id']} | {row['row']} | {row['col']} | {row['block_type']} | {row['local_ssim']:.10f} | {row['degradation_reasons']} |\\n")

                f.write("\\n### Degradation Factor Breakdown\\n\\n")
                f.write("| Factor | Count | Percentage |\\n")
                f.write("|--------|------:|-----------:|\\n")

                for factor, count in stats.items():
                    percentage = count / len(lfv_perfect) * 100 if len(lfv_perfect) > 0 else 0
                    f.write(f"| {factor} | {count:,} | {percentage:.1f}% |\\n")

                f.write("\\n")

                # Spatial distribution in report
                if 'block_type' in lfv_perfect.columns:
                    f.write("### Spatial Distribution\\n\\n")
                    f.write("| Region | Count | Percentage |\\n")
                    f.write("|--------|------:|-----------:|\\n")
                    boundary_count = (lfv_perfect['block_type'] == 'boundary').sum()
                    center_count = (lfv_perfect['block_type'] == 'center').sum()
                    f.write(f"| Boundary | {boundary_count:,} | {boundary_count/len(lfv_perfect)*100:.1f}% |\\n")
                    f.write(f"| Center | {center_count:,} | {center_count/len(lfv_perfect)*100:.1f}% |\\n")
                    f.write("\\n")

            f.write("## Conclusion\\n\\n")

            if len(lfv_perfect) > 0:
                f.write(f"**{len(lfv_perfect):,} blocks demonstrate the ultimate paradoxical failure:**\\n\\n")
                f.write("- SSIM = 1.0 (Perfect structural similarity)\\n")
                f.write("- Yet local metrics show degradation\\n")
                f.write("- This is the strongest evidence for LFV theory\\n\\n")
                f.write("**This proves that SSIM alone cannot detect local quality failures.**\\n")
            else:
                f.write("No blocks with SSIM = 1.0 were detected as LFV.\\n")
                f.write("This may indicate that the current thresholds need adjustment.\\n")

        print(f"✓ Saved: {report_path}")
        print()

        # === サマリーCSV ===
        summary_path = os.path.join(output_dir, 'perfect_ssim_summary.csv')
        summary_data = {
            'metric': [
                'ssim_threshold',
                'total_perfect_ssim_blocks',
                'lfv_blocks',
                'non_lfv_blocks',
                'lfv_rate_percent',
                'boundary_lfv_blocks',
                'center_lfv_blocks'
            ],
            'value': [
                ssim_threshold,
                len(perfect_ssim),
                len(lfv_perfect),
                len(non_lfv_perfect),
                len(lfv_perfect) / len(perfect_ssim) * 100 if len(perfect_ssim) > 0 else 0,
                (lfv_perfect['block_type'] == 'boundary').sum() if len(lfv_perfect) > 0 else 0,
                (lfv_perfect['block_type'] == 'center').sum() if len(lfv_perfect) > 0 else 0
            ]
        }
        pd.DataFrame(summary_data).to_csv(summary_path, index=False)
        print(f"✓ Saved: {summary_path}")
        print()

        # Calculate and save SHA-256 checksums for data integrity
        print("=" * 80)
        print("Calculating SHA-256 checksums for data integrity...")
        print("=" * 80)
        output_files = [
            os.path.join(output_dir, 'perfect_ssim_lfv_blocks.csv'),
            os.path.join(output_dir, 'perfect_ssim_non_lfv_blocks.csv'),
            os.path.join(output_dir, 'perfect_ssim_summary.csv'),
            report_path
        ]
        save_checksums(output_dir, output_files)

        print("=" * 80)
        print("Extraction completed!")
        print("=" * 80)
        print()

    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if conn:
            conn.close()
            print("Database connection closed.")

def main():
    parser = argparse.ArgumentParser(
        description="Extract and compare perfect SSIM (1.0) blocks directly from SQLite database (memory efficient, no CSV intermediate)."
    )
    parser.add_argument('--db_path', default='ground_truth_analysis.db',
                       help='Path to the SQLite database file.')
    parser.add_argument('--lfv_csv', default='lfv_blocks.csv',
                       help='Path to lfv_blocks.csv (for LFV classification)')
    parser.add_argument('--output_dir', default='.',
                       help='Output directory')

    args = parser.parse_args()

    extract_perfect_ssim_blocks_db(args.db_path, args.lfv_csv, args.output_dir)

if __name__ == "__main__":
    main()
