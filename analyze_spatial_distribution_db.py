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
    checksums_path = os.path.join(output_dir, 'checksums_spatial_distribution.txt')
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

def analyze_spatial_distribution_db(db_path, output_dir, export_detailed_csv=False):
    """
    Analyzes the spatial distribution of difference metrics by classifying
    blocks as 'boundary' or 'center' directly from SQLite database.

    Parameters:
    -----------
    db_path : str
        Path to the SQLite database
    output_dir : str
        Output directory
    export_detailed_csv : bool
        If True, also export spatial_distribution_detailed.csv (large file, ~20GB)
        If False (default), only export aggregated summary (recommended)
    """
    # Record analysis script before starting (for reproducibility)
    os.makedirs(output_dir, exist_ok=True)
    save_script_manifest(output_dir, __file__)

    print(f"Connecting to database at {db_path}...")

    if export_detailed_csv:
        print("⚠️  Detailed CSV export enabled (this will create a large file ~20GB)")

    try:
        conn = sqlite3.connect(db_path)

        # Check if table exists
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='local_comparison_metrics';")
        if cursor.fetchone() is None:
            print("Error: 'local_comparison_metrics' table not found in the database.")
            return

        print("Calculating difference metrics and spatial distribution...")

        # SQL query that calculates deltas on-the-fly and adds spatial classification
        # We use a subquery to calculate max row/col for each image group
        query = """
        WITH image_bounds AS (
            SELECT
                model_id,
                image_id,
                MAX(row) as max_row,
                MAX(col) as max_col
            FROM local_comparison_metrics
            GROUP BY model_id, image_id
        ),
        metrics_with_classification AS (
            SELECT
                lcm.model_id,
                lcm.image_id,
                lcm.row,
                lcm.col,
                lcm.local_ssim,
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
                -- Classify block type (2-block margin: rows/cols 0,1 and 126,127)
                CASE
                    WHEN lcm.row <= 1 OR lcm.row >= ib.max_row - 1 OR lcm.col <= 1 OR lcm.col >= ib.max_col - 1
                    THEN 'boundary'
                    ELSE 'center'
                END as block_type,
                -- Keep original block values for reference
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
                lcm.pixel_y_start,
                lcm.pixel_x_start,
                lcm.pixel_y_end,
                lcm.pixel_x_end
            FROM local_comparison_metrics lcm
            INNER JOIN image_bounds ib ON lcm.model_id = ib.model_id AND lcm.image_id = ib.image_id
        )
        SELECT * FROM metrics_with_classification
        """

        print("Processing data in chunks to save memory...")
        os.makedirs(output_dir, exist_ok=True)

        # Process in chunks
        chunk_size = 100000
        detailed_csv_path = os.path.join(output_dir, 'spatial_distribution_detailed.csv')

        first_chunk = True
        total_rows = 0
        boundary_count = 0
        center_count = 0

        if export_detailed_csv:
            # Export detailed CSV (large file)
            for chunk in pd.read_sql_query(query, conn, chunksize=chunk_size):
                # Save detailed data
                chunk.to_csv(detailed_csv_path, mode='w' if first_chunk else 'a',
                            header=first_chunk, index=False)
                first_chunk = False

                total_rows += len(chunk)
                boundary_count += (chunk['block_type'] == 'boundary').sum()
                center_count += (chunk['block_type'] == 'center').sum()

                print(f"Processed {total_rows:,} rows...")

            print(f"\nTotal blocks: {total_rows:,}, Boundary: {boundary_count:,}, Center: {center_count:,}")
            print(f"✓ Detailed block-level data saved to: {detailed_csv_path}")
        else:
            # Only count blocks without saving detailed CSV (memory efficient)
            print("Counting blocks (detailed CSV export skipped)...")
            for chunk in pd.read_sql_query(query, conn, chunksize=chunk_size):
                total_rows += len(chunk)
                boundary_count += (chunk['block_type'] == 'boundary').sum()
                center_count += (chunk['block_type'] == 'center').sum()

                print(f"Processed {total_rows:,} rows...")

            print(f"\nTotal blocks: {total_rows:,}, Boundary: {boundary_count:,}, Center: {center_count:,}")
            print(f"ℹ️  Detailed CSV export skipped (use --export_detailed_csv flag if needed)")

        # Now calculate aggregated statistics (mean of deltas by block_type)
        print("\nCalculating aggregated statistics by block type...")

        agg_query = """
        WITH image_bounds AS (
            SELECT
                model_id,
                image_id,
                MAX(row) as max_row,
                MAX(col) as max_col
            FROM local_comparison_metrics
            GROUP BY model_id, image_id
        ),
        metrics_with_classification AS (
            SELECT
                lcm.model_id,
                lcm.image_id,
                CASE
                    WHEN lcm.row <= 1 OR lcm.row >= ib.max_row - 1 OR lcm.col <= 1 OR lcm.col >= ib.max_col - 1
                    THEN 'boundary'
                    ELSE 'center'
                END as block_type,
                (lcm.entropy_processed_block - lcm.entropy_original_block) as delta_entropy,
                (lcm.artifact_block_processed_block - lcm.artifact_block_original_block) as delta_artifact_block,
                (lcm.contrast_processed_block - lcm.contrast_original_block) as delta_contrast,
                (lcm.sharpness_processed_block - lcm.sharpness_original_block) as delta_sharpness,
                (lcm.texture_processed_block - lcm.texture_original_block) as delta_texture,
                (lcm.noise_processed_block - lcm.noise_original_block) as delta_noise,
                (lcm.edges_processed_block - lcm.edges_original_block) as delta_edges,
                (lcm.artifact_ringing_processed_block - lcm.artifact_ringing_original_block) as delta_artifact_ringing,
                (lcm.low_freq_ratio_processed_block - lcm.low_freq_ratio_original_block) as delta_low_freq_ratio,
                (lcm.high_freq_ratio_processed_block - lcm.high_freq_ratio_original_block) as delta_high_freq_ratio
            FROM local_comparison_metrics lcm
            INNER JOIN image_bounds ib ON lcm.model_id = ib.model_id AND lcm.image_id = ib.image_id
        )
        SELECT
            model_id,
            image_id,
            block_type,
            AVG(delta_entropy) as avg_delta_entropy,
            AVG(delta_artifact_block) as avg_delta_artifact_block,
            AVG(delta_contrast) as avg_delta_contrast,
            AVG(delta_sharpness) as avg_delta_sharpness,
            AVG(delta_texture) as avg_delta_texture,
            AVG(delta_noise) as avg_delta_noise,
            AVG(delta_edges) as avg_delta_edges,
            AVG(delta_artifact_ringing) as avg_delta_artifact_ringing,
            AVG(delta_low_freq_ratio) as avg_delta_low_freq_ratio,
            AVG(delta_high_freq_ratio) as avg_delta_high_freq_ratio,
            COUNT(*) as block_count
        FROM metrics_with_classification
        GROUP BY model_id, image_id, block_type
        ORDER BY model_id, image_id, block_type
        """

        df_agg = pd.read_sql_query(agg_query, conn)

        print("\n--- Spatial Distribution Analysis Results (Mean of Deltas) ---")
        print(df_agg.to_string())

        # Save aggregated results
        agg_csv_path = os.path.join(output_dir, 'spatial_distribution_analysis.csv')
        df_agg.to_csv(agg_csv_path, index=False)
        print(f"\n✓ Aggregated analysis results saved to: {agg_csv_path}")

        # Calculate and save SHA-256 checksums for data integrity
        print(f"\n{'='*60}")
        print("Calculating SHA-256 checksums for data integrity...")
        print(f"{'='*60}")
        output_files = [agg_csv_path]
        if export_detailed_csv and os.path.exists(detailed_csv_path):
            output_files.append(detailed_csv_path)
        save_checksums(output_dir, output_files)

        if export_detailed_csv:
            print("\n✓ Analysis complete! Both detailed and aggregated CSV files generated.")
        else:
            print("\n✓ Analysis complete! Aggregated CSV generated (detailed CSV skipped for efficiency).")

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
        description="Analyze spatial distribution of difference metrics directly from SQLite database."
    )
    parser.add_argument('--db_path', default='ground_truth_analysis.db',
                       help='Path to the SQLite database file.')
    parser.add_argument('--output_dir', default='.',
                       help='Directory to save the output analysis files.')
    parser.add_argument('--export_detailed_csv', action='store_true',
                       help='Export detailed CSV file (spatial_distribution_detailed.csv, ~20GB). By default, only aggregated summary is exported.')
    args = parser.parse_args()

    analyze_spatial_distribution_db(args.db_path, args.output_dir, args.export_detailed_csv)

if __name__ == "__main__":
    main()
