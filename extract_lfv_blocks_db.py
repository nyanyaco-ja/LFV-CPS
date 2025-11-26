"""
LFV（局所破綻）ブロック抽出スクリプト（SQLiteベース）

SQLiteデータベースから直接LFVブロックを抽出します。
中間CSVファイル（spatial_distribution_detailed.csv）は不要です。

LFVの定義:
- SSIM ≥ threshold（構造的類似度は高い）
- かつ、以下のいずれかの劣化が検出される（多因子的検出）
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
    checksums_path = os.path.join(output_dir, 'checksums.txt')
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

def extract_lfv_blocks_from_db(db_path, output_dir,
                                ssim_threshold=0.95,
                                artifact_threshold=4.38,
                                noise_threshold=0.0009,
                                texture_threshold=4.65,
                                sharpness_threshold=556.6,
                                edges_threshold=4.74):
    """
    SQLiteデータベースから直接LFVブロックを抽出（メモリ効率的）

    LFV検出: DELTA基準のみ（処理による変化）
    - 絶対値基準は削除されました（元画像の品質ではなく、処理による劣化を検出）

    Parameters:
    -----------
    db_path : str
        ground_truth_analysis.db のパス
    output_dir : str
        出力ディレクトリ
    ssim_threshold : float
        SSIM閾値（デフォルト: 0.95, 非常に高い構造的類似度）
    artifact_threshold : float
        Delta artifact閾値（デフォルト: 4.38, 99th %ile）
    noise_threshold : float
        Delta noise閾値（デフォルト: 0.0009, 99th %ile）
    texture_threshold : float
        Delta texture閾値（デフォルト: 4.65, 99th %ile）
    sharpness_threshold : float
        Delta sharpness閾値（デフォルト: 556.6, mean-3σ, 負の値で判定）
    edges_threshold : float
        Delta edges閾値（デフォルト: 4.74, mean-3σ, 負の値で判定）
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
        print(f"LFV Detection Parameters (SQLite-based, DELTA-ONLY)")
        print(f"{'='*70}")
        print(f"SSIM Threshold: ≥ {ssim_threshold}")
        print(f"\nDelta Thresholds (Processing-induced degradation):")
        print(f"  Artifact: > {artifact_threshold}")
        print(f"  Noise: > {noise_threshold}")
        print(f"  Ringing: > {artifact_threshold * 0.5}")
        print(f"  Texture: > {texture_threshold}")
        print(f"  Sharpness: < -{sharpness_threshold}")
        print(f"  Edges: < -{edges_threshold}")
        print(f"\nNote: Absolute thresholds removed (focus on processing changes)")
        print(f"{'='*70}\n")

        # Step 1: Count total blocks and high SSIM blocks
        cursor.execute("SELECT COUNT(*) FROM local_comparison_metrics")
        total_blocks = cursor.fetchone()[0]
        print(f"Total blocks in database: {total_blocks:,}")

        cursor.execute(f"SELECT COUNT(*) FROM local_comparison_metrics WHERE local_ssim >= {ssim_threshold}")
        high_ssim_blocks = cursor.fetchone()[0]
        print(f"Blocks with SSIM ≥ {ssim_threshold}: {high_ssim_blocks:,}")

        # Step 2: Build LFV detection query
        # Calculate deltas and classify as boundary/center on-the-fly
        lfv_query = f"""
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
            WHERE lcm.local_ssim >= {ssim_threshold}
        )
        SELECT *
        FROM blocks_with_deltas
        WHERE
            -- Degradation conditions (multi-factor OR, DELTA-ONLY for true LFV detection)
            -- Only checks changes caused by processing, not original image quality
            (delta_artifact_block > {artifact_threshold})
            OR (delta_noise > {noise_threshold})
            OR (delta_artifact_ringing > {artifact_threshold * 0.5})
            OR (delta_texture > {texture_threshold})
            OR (delta_sharpness < -{sharpness_threshold})
            OR (delta_edges < -{edges_threshold})
        """

        print("Extracting LFV blocks from database...")
        print("(This may take a few minutes for large datasets)\n")

        # Execute query in chunks for memory efficiency
        chunk_size = 100000
        lfv_blocks_list = []

        for chunk in pd.read_sql_query(lfv_query, conn, chunksize=chunk_size):
            lfv_blocks_list.append(chunk)
            print(f"Processed {sum(len(c) for c in lfv_blocks_list):,} LFV blocks...")

        if not lfv_blocks_list:
            print("No LFV blocks found.")
            conn.close()
            return

        lfv_blocks = pd.concat(lfv_blocks_list, ignore_index=True)

        print(f"\n{'='*60}")
        print(f"LFV Detection Results:")
        print(f"{'='*60}")
        print(f"Total Blocks:     {total_blocks:,}")
        print(f"LFV Blocks:       {len(lfv_blocks):,} ({len(lfv_blocks)/total_blocks*100:.2f}%)")
        print(f"Non-LFV Blocks:   {total_blocks - len(lfv_blocks):,} ({(total_blocks - len(lfv_blocks))/total_blocks*100:.2f}%)")

        # Spatial distribution analysis
        boundary_lfv_rate = 0
        center_lfv_rate = 0
        bias_ratio = 0

        if 'block_type' in lfv_blocks.columns:
            boundary_lfv = (lfv_blocks['block_type'] == 'boundary').sum()
            center_lfv = (lfv_blocks['block_type'] == 'center').sum()

            print(f"\nSpatial Distribution of LFV:")
            print(f"  Boundary LFV:   {boundary_lfv:,} ({boundary_lfv/len(lfv_blocks)*100:.2f}%)")
            print(f"  Center LFV:     {center_lfv:,} ({center_lfv/len(lfv_blocks)*100:.2f}%)")

            # Calculate LFV rates by region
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

            boundary_lfv_rate = boundary_lfv / boundary_total if boundary_total > 0 else 0
            center_lfv_rate = center_lfv / center_total if center_total > 0 else 0

            print(f"\nLFV Rate by Region:")
            print(f"  Boundary LFV Rate: {boundary_lfv_rate*100:.2f}% ({boundary_lfv:,}/{boundary_total:,})")
            print(f"  Center LFV Rate:   {center_lfv_rate*100:.2f}% ({center_lfv:,}/{center_total:,})")

            if center_lfv_rate > 0:
                bias_ratio = boundary_lfv_rate / center_lfv_rate
                print(f"  Boundary Bias Ratio: {bias_ratio:.2f}x")
                if bias_ratio > 1.5:
                    print(f"  → Strong boundary bias detected! (境界部に{bias_ratio:.1f}倍集中)")

        # Model/Image statistics
        if 'model_id' in lfv_blocks.columns and 'image_id' in lfv_blocks.columns:
            print(f"\nLFV Statistics by Model/Image:")
            lfv_summary_by_image = lfv_blocks.groupby(['model_id', 'image_id']).size().reset_index(name='lfv_count')

            # Get total blocks per image
            total_blocks_query = """
                SELECT model_id, image_id, COUNT(*) as total_blocks
                FROM local_comparison_metrics
                GROUP BY model_id, image_id
            """
            total_blocks_df = pd.read_sql_query(total_blocks_query, conn)

            summary = lfv_summary_by_image.merge(total_blocks_df, on=['model_id', 'image_id'])
            summary['lfv_rate'] = summary['lfv_count'] / summary['total_blocks'] * 100

            print(summary.to_string(index=False))

        # Save output files
        os.makedirs(output_dir, exist_ok=True)

        # 1. LFV blocks detail
        lfv_output_path = os.path.join(output_dir, 'lfv_blocks.csv')
        lfv_blocks.to_csv(lfv_output_path, index=False)
        print(f"\n✓ LFV blocks saved to: {lfv_output_path}")
        print(f"  Size: {len(lfv_blocks):,} rows")

        # 2. Summary statistics
        summary_output_path = os.path.join(output_dir, 'lfv_summary.csv')
        summary_data = {
            'metric': [
                'total_blocks',
                'lfv_blocks',
                'lfv_rate_percent',
                'boundary_lfv',
                'center_lfv',
                'boundary_lfv_rate_percent',
                'center_lfv_rate_percent',
                'boundary_bias_ratio',
                'ssim_threshold_geq',
                'delta_artifact_threshold',
                'delta_noise_threshold',
                'delta_texture_threshold',
                'delta_sharpness_threshold',
                'delta_edges_threshold'
            ],
            'value': [
                total_blocks,
                len(lfv_blocks),
                len(lfv_blocks)/total_blocks*100,
                (lfv_blocks['block_type'] == 'boundary').sum() if 'block_type' in lfv_blocks.columns else 0,
                (lfv_blocks['block_type'] == 'center').sum() if 'block_type' in lfv_blocks.columns else 0,
                boundary_lfv_rate*100,
                center_lfv_rate*100,
                bias_ratio,
                ssim_threshold,
                artifact_threshold,
                noise_threshold,
                texture_threshold,
                sharpness_threshold,
                edges_threshold
            ]
        }

        pd.DataFrame(summary_data).to_csv(summary_output_path, index=False)
        print(f"✓ LFV summary saved to: {summary_output_path}")

        # Calculate and save SHA-256 checksums for data integrity
        print(f"\n{'='*60}")
        print("Calculating SHA-256 checksums for data integrity...")
        print(f"{'='*60}")
        output_files = [lfv_output_path, summary_output_path]
        save_checksums(output_dir, output_files)

        print(f"\n{'='*60}")
        print("LFV extraction complete!")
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
        description="Extract LFV blocks directly from SQLite database (memory efficient, no CSV intermediate)."
    )
    parser.add_argument('--db_path', default='ground_truth_analysis.db',
                       help='Path to the SQLite database file.')
    parser.add_argument('--output_dir', default='.',
                       help='Directory to save the output files.')
    parser.add_argument('--ssim_threshold', type=float, default=0.95,
                       help='SSIM threshold (default: 0.95)')
    parser.add_argument('--artifact_threshold', type=float, default=4.38,
                       help='Delta artifact threshold (default: 4.38, 99th percentile)')
    parser.add_argument('--noise_threshold', type=float, default=0.0009,
                       help='Delta noise threshold (default: 0.0009, 99th percentile)')
    parser.add_argument('--texture_threshold', type=float, default=4.65,
                       help='Delta texture threshold (default: 4.65, 99th percentile)')
    parser.add_argument('--sharpness_threshold', type=float, default=556.6,
                       help='Delta sharpness threshold (default: 556.6, mean-3σ)')
    parser.add_argument('--edges_threshold', type=float, default=4.74,
                       help='Delta edges threshold (default: 4.74, mean-3σ)')

    args = parser.parse_args()

    extract_lfv_blocks_from_db(
        args.db_path,
        args.output_dir,
        args.ssim_threshold,
        args.artifact_threshold,
        args.noise_threshold,
        args.texture_threshold,
        args.sharpness_threshold,
        args.edges_threshold
    )

if __name__ == "__main__":
    main()
