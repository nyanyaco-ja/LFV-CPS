"""
破綻モード（Catastrophic Failure）ブロック抽出スクリプト（SQLiteベース）

SQLiteデータベースから直接破綻モードブロックを抽出します。

破綻モードの定義:
- SSIM ≤ 0.01（構造的類似度が極端に低い＝完全な破綻）
- 処理により画像構造が完全に崩壊したブロック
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
    checksums_path = os.path.join(output_dir, 'checksums_catastrophic.txt')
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

def extract_catastrophic_blocks_from_db(db_path, output_dir, ssim_threshold=0.01):
    """
    SQLiteデータベースから直接破綻モードブロックを抽出（メモリ効率的）

    破綻モード検出: SSIM ≤ 0.01（構造的類似度が極端に低い）

    Parameters:
    -----------
    db_path : str
        ground_truth_analysis.db のパス
    output_dir : str
        出力ディレクトリ
    ssim_threshold : float
        SSIM閾値（デフォルト: 0.01, 極端に低い構造的類似度）
    """
    # Record analysis script before starting (for reproducibility)
    os.makedirs(output_dir, exist_ok=True)
    save_script_manifest(output_dir, __file__)

    print(f"Connecting to database at {db_path}...")

    try:
        conn = sqlite3.connect(db_path)

        # Check if table exists
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='local_comparison_metrics';")
        if cursor.fetchone() is None:
            print("Error: 'local_comparison_metrics' table not found in the database.")
            return

        print(f"\n{'='*70}")
        print(f"Catastrophic Failure Detection Parameters (SQLite-based)")
        print(f"{'='*70}")
        print(f"SSIM Threshold: ≤ {ssim_threshold} (極端に低い構造的類似度)")
        print(f"\n破綻モードの定義:")
        print(f"  - 処理により画像構造が完全に崩壊")
        print(f"  - SSIMが極端に低い値（≤ {ssim_threshold}）")
        print(f"{'='*70}\n")

        # Step 1: Count total blocks and catastrophic blocks
        cursor.execute("SELECT COUNT(*) FROM local_comparison_metrics")
        total_blocks = cursor.fetchone()[0]
        print(f"Total blocks in database: {total_blocks:,}")

        cursor.execute(f"SELECT COUNT(*) FROM local_comparison_metrics WHERE local_ssim <= {ssim_threshold}")
        catastrophic_blocks_count = cursor.fetchone()[0]
        print(f"Blocks with SSIM ≤ {ssim_threshold}: {catastrophic_blocks_count:,}")

        if catastrophic_blocks_count == 0:
            print(f"\nNo catastrophic blocks found with SSIM ≤ {ssim_threshold}")
            conn.close()
            return

        # Step 2: Build catastrophic block detection query
        catastrophic_query = f"""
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
                -- Keep original and processed values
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
                lcm.entropy_processed_block,
                lcm.artifact_block_processed_block,
                lcm.contrast_processed_block,
                lcm.sharpness_processed_block,
                lcm.texture_processed_block,
                lcm.noise_processed_block,
                lcm.edges_processed_block,
                lcm.artifact_ringing_processed_block,
                lcm.low_freq_ratio_processed_block,
                lcm.high_freq_ratio_processed_block,
                -- Block type classification (2-block margin: rows/cols 0,1 and 126,127)
                CASE
                    WHEN lcm.row <= 1 OR lcm.row >= ib.max_row - 1 OR lcm.col <= 1 OR lcm.col >= ib.max_col - 1
                    THEN 'boundary'
                    ELSE 'center'
                END as block_type
            FROM local_comparison_metrics lcm
            INNER JOIN image_bounds ib ON lcm.model_id = ib.model_id AND lcm.image_id = ib.image_id
            WHERE lcm.local_ssim <= {ssim_threshold}
        )
        SELECT *
        FROM blocks_with_deltas
        """

        print("Extracting catastrophic blocks from database...")
        print("(This may take a few minutes for large datasets)\n")

        # Execute query in chunks for memory efficiency
        chunk_size = 100000
        catastrophic_blocks_list = []

        for chunk in pd.read_sql_query(catastrophic_query, conn, chunksize=chunk_size):
            catastrophic_blocks_list.append(chunk)
            print(f"Processed {sum(len(c) for c in catastrophic_blocks_list):,} catastrophic blocks...")

        if not catastrophic_blocks_list:
            print("No catastrophic blocks found.")
            conn.close()
            return

        catastrophic_blocks = pd.concat(catastrophic_blocks_list, ignore_index=True)

        print(f"\n{'='*60}")
        print(f"Catastrophic Failure Detection Results:")
        print(f"{'='*60}")
        print(f"Total Blocks:           {total_blocks:,}")
        print(f"Catastrophic Blocks:    {len(catastrophic_blocks):,} ({len(catastrophic_blocks)/total_blocks*100:.2f}%)")
        print(f"Non-Catastrophic Blocks: {total_blocks - len(catastrophic_blocks):,} ({(total_blocks - len(catastrophic_blocks))/total_blocks*100:.2f}%)")

        # Spatial distribution analysis
        boundary_catastrophic_rate = 0
        center_catastrophic_rate = 0
        bias_ratio = 0

        if 'block_type' in catastrophic_blocks.columns:
            boundary_catastrophic = (catastrophic_blocks['block_type'] == 'boundary').sum()
            center_catastrophic = (catastrophic_blocks['block_type'] == 'center').sum()

            print(f"\nSpatial Distribution of Catastrophic Blocks:")
            print(f"  Boundary:   {boundary_catastrophic:,} ({boundary_catastrophic/len(catastrophic_blocks)*100:.2f}%)")
            print(f"  Center:     {center_catastrophic:,} ({center_catastrophic/len(catastrophic_blocks)*100:.2f}%)")

            # Calculate catastrophic rates by region
            cursor.execute("""
                WITH image_bounds AS (
                    SELECT model_id, image_id, MAX(row) as max_row, MAX(col) as max_col
                    FROM local_comparison_metrics
                    GROUP BY model_id, image_id
                )
                SELECT
                    SUM(CASE WHEN lcm.row <= 1 OR lcm.row >= ib.max_row - 1 OR lcm.col <= 1 OR lcm.col >= ib.max_col - 1 THEN 1 ELSE 0 END) as boundary_total,
                    SUM(CASE WHEN NOT (lcm.row <= 1 OR lcm.row >= ib.max_row - 1 OR lcm.col <= 1 OR lcm.col >= ib.max_col - 1) THEN 1 ELSE 0 END) as center_total
                FROM local_comparison_metrics lcm
                INNER JOIN image_bounds ib ON lcm.model_id = ib.model_id AND lcm.image_id = ib.image_id
            """)
            boundary_total, center_total = cursor.fetchone()

            boundary_catastrophic_rate = boundary_catastrophic / boundary_total if boundary_total > 0 else 0
            center_catastrophic_rate = center_catastrophic / center_total if center_total > 0 else 0

            print(f"\nCatastrophic Rate by Region:")
            print(f"  Boundary Rate: {boundary_catastrophic_rate*100:.2f}% ({boundary_catastrophic:,}/{boundary_total:,})")
            print(f"  Center Rate:   {center_catastrophic_rate*100:.2f}% ({center_catastrophic:,}/{center_total:,})")

            if center_catastrophic_rate > 0:
                bias_ratio = boundary_catastrophic_rate / center_catastrophic_rate
                print(f"  Boundary Bias Ratio: {bias_ratio:.2f}x")
                if bias_ratio > 1.5:
                    print(f"  → Strong boundary bias detected! (境界部に{bias_ratio:.1f}倍集中)")

        # SSIM distribution statistics
        print(f"\nSSIM Distribution (Catastrophic Blocks):")
        print(f"  Min SSIM:    {catastrophic_blocks['local_ssim'].min():.6f}")
        print(f"  Max SSIM:    {catastrophic_blocks['local_ssim'].max():.6f}")
        print(f"  Mean SSIM:   {catastrophic_blocks['local_ssim'].mean():.6f}")
        print(f"  Median SSIM: {catastrophic_blocks['local_ssim'].median():.6f}")

        # Model/Image statistics
        if 'model_id' in catastrophic_blocks.columns and 'image_id' in catastrophic_blocks.columns:
            print(f"\nCatastrophic Statistics by Model/Image:")
            catastrophic_summary_by_image = catastrophic_blocks.groupby(['model_id', 'image_id']).size().reset_index(name='catastrophic_count')

            # Get total blocks per image
            total_blocks_query = """
                SELECT model_id, image_id, COUNT(*) as total_blocks
                FROM local_comparison_metrics
                GROUP BY model_id, image_id
            """
            total_blocks_df = pd.read_sql_query(total_blocks_query, conn)

            summary = catastrophic_summary_by_image.merge(total_blocks_df, on=['model_id', 'image_id'])
            summary['catastrophic_rate'] = summary['catastrophic_count'] / summary['total_blocks'] * 100

            # Show top 20 images with most catastrophic blocks
            top_images = summary.nlargest(20, 'catastrophic_count')
            print("\nTop 20 images with most catastrophic blocks:")
            print(top_images.to_string(index=False))

        # Save output files
        os.makedirs(output_dir, exist_ok=True)

        # 1. Catastrophic blocks detail
        catastrophic_output_path = os.path.join(output_dir, 'catastrophic_blocks.csv')
        catastrophic_blocks.to_csv(catastrophic_output_path, index=False)
        print(f"\n✓ Catastrophic blocks saved to: {catastrophic_output_path}")
        print(f"  Size: {len(catastrophic_blocks):,} rows")

        # 2. Summary statistics
        summary_output_path = os.path.join(output_dir, 'catastrophic_summary.csv')
        summary_data = {
            'metric': [
                'total_blocks',
                'catastrophic_blocks',
                'catastrophic_rate_percent',
                'boundary_catastrophic',
                'center_catastrophic',
                'boundary_catastrophic_rate_percent',
                'center_catastrophic_rate_percent',
                'boundary_bias_ratio',
                'ssim_threshold_leq',
                'min_ssim',
                'max_ssim',
                'mean_ssim',
                'median_ssim'
            ],
            'value': [
                total_blocks,
                len(catastrophic_blocks),
                len(catastrophic_blocks)/total_blocks*100,
                (catastrophic_blocks['block_type'] == 'boundary').sum() if 'block_type' in catastrophic_blocks.columns else 0,
                (catastrophic_blocks['block_type'] == 'center').sum() if 'block_type' in catastrophic_blocks.columns else 0,
                boundary_catastrophic_rate*100,
                center_catastrophic_rate*100,
                bias_ratio,
                ssim_threshold,
                catastrophic_blocks['local_ssim'].min(),
                catastrophic_blocks['local_ssim'].max(),
                catastrophic_blocks['local_ssim'].mean(),
                catastrophic_blocks['local_ssim'].median()
            ]
        }

        pd.DataFrame(summary_data).to_csv(summary_output_path, index=False)
        print(f"✓ Catastrophic summary saved to: {summary_output_path}")

        # 3. Image-level summary
        if 'model_id' in catastrophic_blocks.columns and 'image_id' in catastrophic_blocks.columns:
            image_summary_path = os.path.join(output_dir, 'catastrophic_by_image.csv')
            summary.to_csv(image_summary_path, index=False)
            print(f"✓ Image-level summary saved to: {image_summary_path}")

        # Calculate and save SHA-256 checksums for data integrity
        print(f"\n{'='*60}")
        print("Calculating SHA-256 checksums for data integrity...")
        print(f"{'='*60}")
        output_files = [catastrophic_output_path, summary_output_path]
        if 'model_id' in catastrophic_blocks.columns and 'image_id' in catastrophic_blocks.columns:
            output_files.append(image_summary_path)
        save_checksums(output_dir, output_files)

        print(f"\n{'='*60}")
        print("Catastrophic block extraction complete!")
        print("No intermediate CSV files were used (memory efficient).")
        print(f"{'='*60}")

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
        description="Extract catastrophic failure blocks directly from SQLite database (memory efficient, no CSV intermediate)."
    )
    parser.add_argument('--db_path', default='ground_truth_analysis.db',
                       help='Path to the SQLite database file.')
    parser.add_argument('--output_dir', default='.',
                       help='Directory to save the output files.')
    parser.add_argument('--ssim_threshold', type=float, default=0.01,
                       help='SSIM threshold (default: 0.01, catastrophic failure)')

    args = parser.parse_args()

    extract_catastrophic_blocks_from_db(
        args.db_path,
        args.output_dir,
        args.ssim_threshold
    )

if __name__ == "__main__":
    main()
