import sqlite3
import pandas as pd
import json
import argparse
from pathlib import Path
import re
import os
import cv2
import numpy as np
from scipy import ndimage
from skimage.feature import graycomatrix, graycoprops
import hashlib
from datetime import datetime

def calculate_sha256(file_path):
    """ファイルのSHA-256ハッシュ値を計算"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def save_db_checksum(db_path):
    """DBのSHA-256チェックサムを保存"""
    if not os.path.exists(db_path):
        print(f"Warning: DB file not found for checksum calculation: {db_path}")
        return

    db_dir = os.path.dirname(db_path)
    db_filename = os.path.basename(db_path)
    checksums_path = os.path.join(db_dir, 'db_checksum.txt')

    print(f"\n{'='*60}")
    print("Calculating SHA-256 checksum for database...")
    print(f"{'='*60}")

    hash_value = calculate_sha256(db_path)

    with open(checksums_path, 'w', encoding='utf-8') as f:
        f.write("SHA-256 Checksum for Database Integrity Verification\n")
        f.write("=" * 60 + "\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"SHA256({db_filename}) = {hash_value}\n")

    print(f"✓ SHA256({db_filename}) = {hash_value}")
    print(f"✓ Checksum saved to: {checksums_path}")
    print(f"{'='*60}\n")

    return checksums_path

def create_db_manifest(db_path, root_dir, original_images_dir, processed_images_dir, import_stats):
    """
    完璧なDBマニフェストファイルを作成

    Parameters:
    -----------
    db_path : str
        データベースファイルパス
    root_dir : str
        ルートディレクトリ
    original_images_dir : str
        元画像ディレクトリ
    processed_images_dir : str
        処理後画像ディレクトリ
    import_stats : dict
        インポート統計情報
    """
    import platform
    import sys
    import glob

    if not os.path.exists(db_path):
        print(f"Warning: DB file not found for manifest creation: {db_path}")
        return

    db_dir = os.path.dirname(db_path) or '.'
    db_filename = os.path.basename(db_path)
    manifest_path = os.path.join(db_dir, 'ground_truth_manifest.txt')

    print(f"\n{'='*80}")
    print("Creating comprehensive database manifest...")
    print(f"{'='*80}")

    # DBハッシュとメタデータ
    db_hash = calculate_sha256(db_path)
    db_size = os.path.getsize(db_path)

    # 元データファイルのハッシュ収集
    print("Calculating hashes for source files (this may take a while)...")

    source_files = {
        'original_images': [],
        'processed_images': [],
        'json_files': [],
        'csv_files': []
    }

    # 元画像
    if original_images_dir and os.path.exists(original_images_dir):
        pngs = sorted(glob.glob(os.path.join(original_images_dir, '*.png')))
        for i, png in enumerate(pngs):
            if i % 100 == 0 and i > 0:
                print(f"  Original images: {i}/{len(pngs)}...")
            source_files['original_images'].append({
                'path': os.path.relpath(png, db_dir),
                'hash': calculate_sha256(png)
            })

    # 処理後画像
    if processed_images_dir and os.path.exists(processed_images_dir):
        pngs = sorted(glob.glob(os.path.join(processed_images_dir, '*.png')))
        for i, png in enumerate(pngs):
            if i % 100 == 0 and i > 0:
                print(f"  Processed images: {i}/{len(pngs)}...")
            source_files['processed_images'].append({
                'path': os.path.relpath(png, db_dir),
                'hash': calculate_sha256(png)
            })

    # JSON/CSVファイル
    root_path = Path(root_dir)
    file_count = 0
    for model_dir in root_path.glob('*'):
        if model_dir.is_dir() and model_dir.name != 'images_base':
            for image_dir in model_dir.glob('*'):
                if image_dir.is_dir():
                    json_file = image_dir / 'analysis_results.json'
                    if json_file.exists():
                        if file_count % 100 == 0 and file_count > 0:
                            print(f"  Analysis files: {file_count}...")
                        source_files['json_files'].append({
                            'path': os.path.relpath(str(json_file), db_dir),
                            'hash': calculate_sha256(str(json_file))
                        })
                        file_count += 1

                    csv_file = image_dir / 'p6_local_quality_data.csv'
                    if csv_file.exists():
                        source_files['csv_files'].append({
                            'path': os.path.relpath(str(csv_file), db_dir),
                            'hash': calculate_sha256(str(csv_file))
                        })

    print(f"Hash calculation complete!")

    # マニフェストファイル作成
    with open(manifest_path, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("GROUND TRUTH DATABASE MANIFEST\n")
        f.write("Complete Record for Data Integrity and Reproducibility\n")
        f.write("=" * 80 + "\n\n")

        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        # === DATABASE FILE ===
        f.write("=" * 80 + "\n")
        f.write("DATABASE FILE\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Filename: {db_filename}\n")
        f.write(f"Size: {db_size:,} bytes ({db_size / (1024**3):.2f} GB)\n")
        f.write(f"SHA-256: {db_hash}\n\n")

        # === IMPORT STATISTICS ===
        f.write("=" * 80 + "\n")
        f.write("IMPORT STATISTICS\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Models: {import_stats.get('model_count', 0)}\n")
        f.write(f"Images: {import_stats.get('image_count', 0)}\n")
        f.write(f"Global Records: {import_stats.get('global_records', 0)}\n")
        f.write(f"Local Block Records: {import_stats.get('local_records', 0)}\n\n")

        # === SOURCE DATA HASHES ===
        f.write("=" * 80 + "\n")
        f.write("SOURCE DATA FILE HASHES (SHA-256)\n")
        f.write("=" * 80 + "\n\n")

        # 元画像
        f.write(f"[ORIGINAL IMAGES] Count: {len(source_files['original_images'])}\n")
        f.write("-" * 80 + "\n")
        for item in source_files['original_images'][:10]:  # 最初の10件を表示
            f.write(f"{item['hash']}  {item['path']}\n")
        if len(source_files['original_images']) > 10:
            f.write(f"... and {len(source_files['original_images']) - 10} more files\n")
        f.write("\n")

        # 処理後画像
        f.write(f"[PROCESSED IMAGES] Count: {len(source_files['processed_images'])}\n")
        f.write("-" * 80 + "\n")
        for item in source_files['processed_images'][:10]:
            f.write(f"{item['hash']}  {item['path']}\n")
        if len(source_files['processed_images']) > 10:
            f.write(f"... and {len(source_files['processed_images']) - 10} more files\n")
        f.write("\n")

        # JSON
        f.write(f"[ANALYSIS JSON FILES] Count: {len(source_files['json_files'])}\n")
        f.write("-" * 80 + "\n")
        for item in source_files['json_files'][:10]:
            f.write(f"{item['hash']}  {item['path']}\n")
        if len(source_files['json_files']) > 10:
            f.write(f"... and {len(source_files['json_files']) - 10} more files\n")
        f.write("\n")

        # CSV
        f.write(f"[ANALYSIS CSV FILES] Count: {len(source_files['csv_files'])}\n")
        f.write("-" * 80 + "\n")
        for item in source_files['csv_files'][:10]:
            f.write(f"{item['hash']}  {item['path']}\n")
        if len(source_files['csv_files']) > 10:
            f.write(f"... and {len(source_files['csv_files']) - 10} more files\n")
        f.write("\n")

        # === SYSTEM INFORMATION ===
        f.write("=" * 80 + "\n")
        f.write("SYSTEM INFORMATION\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Python Version: {sys.version.split()[0]}\n")
        f.write(f"Platform: {platform.system()} {platform.release()}\n")
        f.write(f"Machine: {platform.machine()}\n\n")

        # === IMPORT PARAMETERS ===
        f.write("=" * 80 + "\n")
        f.write("IMPORT PARAMETERS\n")
        f.write("=" * 80 + "\n\n")

        # パスを汎用表記に置き換え（プライバシー保護）
        root_dir_name = os.path.basename(root_dir) if root_dir else 'N/A'
        original_dir_name = os.path.basename(original_images_dir) if original_images_dir else 'Auto-detected'
        processed_dir_name = os.path.basename(processed_images_dir) if processed_images_dir else 'Auto-detected'

        f.write(f"Root Directory: [REDACTED]/{root_dir_name}\n")
        f.write(f"Original Images Dir: [REDACTED]/{original_dir_name}\n")
        f.write(f"Processed Images Dir: [REDACTED]/{processed_dir_name}\n")
        f.write(f"SQLite PRAGMA cache_size: -2000000 (2GB)\n\n")

        # === VERIFICATION INSTRUCTIONS ===
        f.write("=" * 80 + "\n")
        f.write("VERIFICATION INSTRUCTIONS\n")
        f.write("=" * 80 + "\n\n")
        f.write("To verify database integrity:\n")
        f.write("1. Calculate SHA-256 hash of ground_truth_analysis.db\n")
        f.write("2. Compare with the hash listed in 'DATABASE FILE' section\n")
        f.write("3. Use verify_checksums.py for CSV output verification\n\n")
        f.write("To verify complete reproducibility:\n")
        f.write("1. Verify all source data file hashes match\n")
        f.write("2. Re-run import with same parameters\n")
        f.write("3. Compare resulting database hash\n\n")

    print(f"✓ Manifest created: {manifest_path}")
    print(f"  - Database: {db_filename} ({db_size / (1024**3):.2f} GB)")
    print(f"  - Original images: {len(source_files['original_images'])} files")
    print(f"  - Processed images: {len(source_files['processed_images'])} files")
    print(f"  - JSON files: {len(source_files['json_files'])} files")
    print(f"  - CSV files: {len(source_files['csv_files'])} files")
    print(f"{'='*80}\n")

    return manifest_path

def create_db_and_tables(db_path):
    """Creates the SQLite database and tables if they don't exist."""
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Create global_comparison_metrics table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS global_comparison_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                model_id TEXT NOT NULL,
                image_id TEXT NOT NULL,
                original_image_path TEXT,
                processed_image_path TEXT,
                timestamp TEXT,

                -- Metrics comparing processed vs original
                ssim_vs_original REAL,
                ms_ssim_vs_original REAL,
                psnr_vs_original REAL,
                mae_vs_original REAL,
                lpips_vs_original REAL,
                clip_similarity_vs_original REAL,
                delta_e_vs_original REAL,

                -- Metrics for original image (img1)
                sharpness_original REAL,
                contrast_original REAL,
                entropy_original REAL,
                noise_original REAL,
                artifact_block_original REAL,
                artifact_ringing_original REAL,
                edges_density_original REAL,
                high_freq_ratio_original REAL,
                texture_complexity_original REAL,
                total_score_original REAL,

                -- Metrics for processed image (img2)
                sharpness_processed REAL,
                contrast_processed REAL,
                entropy_processed REAL,
                noise_processed REAL,
                artifact_block_processed REAL,
                artifact_ringing_processed REAL,
                edges_density_processed REAL,
                high_freq_ratio_processed REAL,
                texture_complexity_processed REAL,
                total_score_processed REAL,

                -- Difference/Ratio metrics (already in JSON or easily calculable)
                sharpness_difference_pct REAL,
                contrast_difference_pct REAL,
                edges_difference_pct REAL,
                noise_ratio REAL,
                artifact_ratio REAL,
                texture_preservation_ratio REAL,
                entropy_preservation_ratio REAL,

                -- Other info
                mae_img1_diff_ratio REAL,
                mae_img2_diff_ratio REAL,
                mae_img1_text_mae REAL,
                mae_img2_text_mae REAL,
                text_region_ratio REAL,
                clip_is_document BOOLEAN,
                histogram_correlation REAL,
                local_quality_mean_ssim REAL,
                local_quality_min_ssim REAL,
                local_quality_max_ssim REAL,
                local_quality_std_ssim REAL,

                -- Color distribution (LAB L_mean, L_std, a_mean, a_std, b_mean, b_std for original and processed)
                lab_L_mean_original REAL,
                lab_L_std_original REAL,
                lab_a_mean_original REAL,
                lab_a_std_original REAL,
                lab_b_mean_original REAL,
                lab_b_std_original REAL,
                lab_L_mean_processed REAL,
                lab_L_std_processed REAL,
                lab_a_mean_processed REAL,
                lab_a_std_processed REAL,
                lab_b_mean_processed REAL,
                lab_b_std_processed REAL,

                UNIQUE(model_id, image_id)
            )
        """)

        # Create local_comparison_metrics table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS local_comparison_metrics (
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
                FOREIGN KEY (model_id, image_id) REFERENCES global_comparison_metrics(model_id, image_id)
            )
        """)
        conn.commit()
        print(f"Database and tables created/verified at {db_path}")
    except sqlite3.Error as e:
        print(f"SQLite error during table creation: {e}")
    finally:
        if conn:
            conn.close()

def parse_json_data(json_data, model_id, image_id):
    """Parses JSON data and extracts relevant global metrics."""
    # Helper function to safely get nested values
    def safe_get(data, *keys):
        """Safely get nested dictionary values, returning None if any key is None or missing."""
        for key in keys:
            if data is None:
                return None
            data = data.get(key) if isinstance(data, dict) else None
        return data

    data = {
        'model_id': model_id,
        'image_id': image_id,
        'original_image_path': json_data.get('original_path'),
        'processed_image_path': json_data.get('image2_path'),
        'timestamp': json_data.get('timestamp'),

        'ssim_vs_original': safe_get(json_data, 'ssim', 'img2_vs_original'),
        'ms_ssim_vs_original': json_data.get('ms_ssim'),
        'psnr_vs_original': safe_get(json_data, 'psnr', 'img2_vs_original'),
        'mae_vs_original': safe_get(json_data, 'mae', 'img2_vs_original'),
        'lpips_vs_original': json_data.get('lpips'),
        'clip_similarity_vs_original': safe_get(json_data, 'clip_similarity', 'img2_vs_original'),
        'delta_e_vs_original': safe_get(json_data, 'color_distribution', 'delta_e', 'img2_vs_original'),

        'sharpness_original': safe_get(json_data, 'sharpness', 'img1'),
        'contrast_original': safe_get(json_data, 'contrast', 'img1'),
        'entropy_original': safe_get(json_data, 'entropy', 'img1'),
        'noise_original': safe_get(json_data, 'noise', 'img1'),
        'artifact_block_original': safe_get(json_data, 'artifacts', 'img1_block_noise'),
        'artifact_ringing_original': safe_get(json_data, 'artifacts', 'img1_ringing'),
        'edges_density_original': safe_get(json_data, 'edges', 'img1_density'),
        'high_freq_ratio_original': safe_get(json_data, 'frequency_analysis', 'img1', 'high_freq_ratio'),
        'texture_complexity_original': safe_get(json_data, 'texture', 'img1', 'texture_complexity'),
        'total_score_original': safe_get(json_data, 'total_score', 'img1'),

        'sharpness_processed': safe_get(json_data, 'sharpness', 'img2'),
        'contrast_processed': safe_get(json_data, 'contrast', 'img2'),
        'entropy_processed': safe_get(json_data, 'entropy', 'img2'),
        'noise_processed': safe_get(json_data, 'noise', 'img2'),
        'artifact_block_processed': safe_get(json_data, 'artifacts', 'img2_block_noise'),
        'artifact_ringing_processed': safe_get(json_data, 'artifacts', 'img2_ringing'),
        'edges_density_processed': safe_get(json_data, 'edges', 'img2_density'),
        'high_freq_ratio_processed': safe_get(json_data, 'frequency_analysis', 'img2', 'high_freq_ratio'),
        'texture_complexity_processed': safe_get(json_data, 'texture', 'img2', 'texture_complexity'),
        'total_score_processed': safe_get(json_data, 'total_score', 'img2'),

        'sharpness_difference_pct': safe_get(json_data, 'sharpness', 'difference_pct'),
        'contrast_difference_pct': safe_get(json_data, 'contrast', 'difference_pct'),
        'edges_difference_pct': safe_get(json_data, 'edges', 'difference_pct'),
        'noise_ratio': safe_get(json_data, 'noise', 'noise_ratio'),
        'artifact_ratio': safe_get(json_data, 'artifacts', 'artifact_ratio'),
        'texture_preservation_ratio': safe_get(json_data, 'texture', 'preservation_ratio'),
        'entropy_preservation_ratio': safe_get(json_data, 'entropy', 'preservation_ratio'),

        'mae_img1_diff_ratio': safe_get(json_data, 'mae', 'img1_diff_ratio'),
        'mae_img2_diff_ratio': safe_get(json_data, 'mae', 'img2_diff_ratio'),
        'mae_img1_text_mae': safe_get(json_data, 'mae', 'img1_text_mae'),
        'mae_img2_text_mae': safe_get(json_data, 'mae', 'img2_text_mae'),
        'text_region_ratio': safe_get(json_data, 'mae', 'text_region_ratio'),
        'clip_is_document': safe_get(json_data, 'clip_similarity', 'is_document'),
        'histogram_correlation': json_data.get('histogram_correlation'),
        'local_quality_mean_ssim': safe_get(json_data, 'local_quality', 'mean_ssim'),
        'local_quality_min_ssim': safe_get(json_data, 'local_quality', 'min_ssim'),
        'local_quality_max_ssim': safe_get(json_data, 'local_quality', 'max_ssim'),
        'local_quality_std_ssim': safe_get(json_data, 'local_quality', 'std_ssim'),

        'lab_L_mean_original': safe_get(json_data, 'color_distribution', 'img1', 'LAB', 'L_mean'),
        'lab_L_std_original': safe_get(json_data, 'color_distribution', 'img1', 'LAB', 'L_std'),
        'lab_a_mean_original': safe_get(json_data, 'color_distribution', 'img1', 'LAB', 'a_mean'),
        'lab_a_std_original': safe_get(json_data, 'color_distribution', 'img1', 'LAB', 'a_std'),
        'lab_b_mean_original': safe_get(json_data, 'color_distribution', 'img1', 'LAB', 'b_mean'),
        'lab_b_std_original': safe_get(json_data, 'color_distribution', 'img1', 'LAB', 'b_std'),
        'lab_L_mean_processed': safe_get(json_data, 'color_distribution', 'img2', 'LAB', 'L_mean'),
        'lab_L_std_processed': safe_get(json_data, 'color_distribution', 'img2', 'LAB', 'L_std'),
        'lab_a_mean_processed': safe_get(json_data, 'color_distribution', 'img2', 'LAB', 'a_mean'),
        'lab_a_std_processed': safe_get(json_data, 'color_distribution', 'img2', 'LAB', 'a_std'),
        'lab_b_mean_processed': safe_get(json_data, 'color_distribution', 'img2', 'LAB', 'b_mean'),
        'lab_b_std_processed': safe_get(json_data, 'color_distribution', 'img2', 'LAB', 'b_std'),
    }
    # Handle Infinity values for PSNR
    if data['psnr_vs_original'] == float('inf'):
        data['psnr_vs_original'] = None # Store as NULL in DB
    return data

def insert_global_metrics(conn, data):
    """Inserts global metrics into the global_comparison_metrics table."""
    columns = ', '.join(data.keys())
    placeholders = ', '.join(['?' for _ in data.keys()])
    insert_sql = f"INSERT OR REPLACE INTO global_comparison_metrics ({columns}) VALUES ({placeholders})"
    try:
        cursor = conn.cursor()
        cursor.execute(insert_sql, list(data.values()))
        conn.commit()
    except sqlite3.Error as e:
        print(f"SQLite error during global metrics insertion: {e}")
        print(f"Data causing error: {data}")
        raise

def insert_local_metrics(conn, df_local, model_id, image_id):
    """Inserts local metrics into the local_comparison_metrics table."""
    if df_local.empty:
        return

    df_local['model_id'] = model_id
    df_local['image_id'] = image_id

    # Ensure column order matches table schema
    columns = ['model_id', 'image_id', 'row', 'col', 'local_ssim',
               'pixel_y_start', 'pixel_x_start', 'pixel_y_end', 'pixel_x_end',
               'entropy_original_block', 'entropy_processed_block',
               'artifact_block_original_block', 'artifact_block_processed_block',
               'contrast_original_block', 'contrast_processed_block',
               'sharpness_original_block', 'sharpness_processed_block',
               'texture_original_block', 'texture_processed_block',
               'noise_original_block', 'noise_processed_block',
               'edges_original_block', 'edges_processed_block',
               'artifact_ringing_original_block', 'artifact_ringing_processed_block',
               'low_freq_ratio_original_block', 'low_freq_ratio_processed_block',
               'high_freq_ratio_original_block', 'high_freq_ratio_processed_block']
    
    # Filter df_local to only include columns that exist in the table schema
    df_local_filtered = df_local[[col for col in columns if col in df_local.columns]]

    # Convert DataFrame to list of tuples for executemany
    data_to_insert = [tuple(row) for row in df_local_filtered.values]

    insert_sql = f"""
        INSERT INTO local_comparison_metrics (
            {', '.join(df_local_filtered.columns)}
        ) VALUES (
            {', '.join(['?' for _ in df_local_filtered.columns])}
        )
    """
    try:
        cursor = conn.cursor()
        cursor.executemany(insert_sql, data_to_insert)
        conn.commit()
    except sqlite3.Error as e:
        print(f"SQLite error during local metrics insertion: {e}")
        print(f"Data causing error (first 5 rows): {data_to_insert[:5]}")
        raise

def calculate_sharpness(image_gray):
    """シャープネス（鮮鋭度）計算 - ラプラシアン分散法"""
    laplacian = cv2.Laplacian(image_gray, cv2.CV_64F)
    return laplacian.var()

def calculate_contrast(image_gray):
    """コントラスト計算 - RMS対比"""
    return image_gray.std()

def calculate_entropy(image_gray):
    """エントロピー計算 - 情報量の指標"""
    hist = cv2.calcHist([image_gray], [0], None, [256], [0, 256])
    hist = hist.ravel() / hist.sum()
    hist = hist[hist > 0]
    return -np.sum(hist * np.log2(hist))

def detect_artifacts(image_gray):
    """アーティファクト検出 - ブロックノイズやリンギング"""
    h, w = image_gray.shape
    block_noise = 0

    # --- Block Noise Detection ---
    # This function is designed to work in two modes:
    # 1. If the image is larger than a typical block (e.g., > 8x8), it measures
    #    discontinuities across the 8x8 grid, which is standard for detecting
    #    JPEG-like blocking artifacts in a larger image.
    # 2. If the image is a single block itself (e.g., exactly 8x8, 16x16),
    #    it calculates a general internal discontinuity metric as a heuristic
    #    for block-level artifacts, since there are no internal 8x8 boundaries.

    # Mode 1: Standard blockiness detection for larger images
    if h > 8 or w > 8:
        # Check for discontinuities along the 8x8 grid lines
        for y in range(8, h, 8):
            diff = np.abs(image_gray[y-1, :].astype(float) - image_gray[y, :].astype(float))
            block_noise += np.mean(diff)
        for x in range(8, w, 8):
            diff = np.abs(image_gray[:, x-1].astype(float) - image_gray[:, x].astype(float))
            block_noise += np.mean(diff)
    
    # Mode 2: Heuristic for single blocks (of any size >= 2x2)
    elif h >= 2 and w >= 2:
        # Heuristic: Calculate difference across the central vertical and horizontal lines
        # to capture a measure of internal discontinuity for a single block.
        center_y = h // 2
        center_x = w // 2
        v_diff = np.abs(image_gray[center_y - 1, :].astype(float) - image_gray[center_y, :].astype(float)).mean()
        h_diff = np.abs(image_gray[:, center_x - 1].astype(float) - image_gray[:, center_x].astype(float)).mean()
        block_noise = (h_diff + v_diff) / 2
    
    # For blocks smaller than 2x2, block_noise remains 0.

    # --- Ringing Detection (same as before) ---
    edges = cv2.Canny(image_gray, 100, 200)
    kernel = np.ones((5, 5), np.uint8)
    edge_region = cv2.dilate(edges, kernel, iterations=2)

    edge_pixels = image_gray[edge_region > 0]
    ringing = np.std(edge_pixels) if len(edge_pixels) > 0 else 0

    return block_noise

def calculate_texture(image_gray):
    """テクスチャ分析 - GLCMベースの複合メトリクス（最高精度）

    GLCMは学術的に最も信頼性の高いテクスチャ分析手法です。
    複数の特徴量（コントラスト、均質性、エネルギー、相関）を統合します。
    あらゆるサイズの画像/ブロックに対応します。
    """
    if image_gray.size == 0:
        return 0.0

    h, w = image_gray.shape

    # 小さいブロック（< 4x4）の場合は標準偏差を使用
    if h < 4 or w < 4:
        return float(image_gray.std())

    # GLCMベースのテクスチャ分析
    # 距離1、4方向（0, 45, 90, 135度）で計算
    try:
        # GLCMは0-255の整数が必要
        img_uint8 = image_gray.astype(np.uint8)

        # 小さい画像の場合はレベル数を削減（計算の安定性向上）
        levels = 32 if min(h, w) < 16 else 64

        # 画像を適切なレベル数に量子化
        img_quantized = (img_uint8 / 256.0 * levels).astype(np.uint8)

        # GLCM計算（4方向の平均）
        distances = [1]
        angles = [0, np.pi/4, np.pi/2, 3*np.pi/4]
        glcm = graycomatrix(img_quantized, distances=distances, angles=angles,
                           levels=levels, symmetric=True, normed=True)

        # 複数の特徴量を計算して統合
        contrast = graycoprops(glcm, 'contrast')[0].mean()
        homogeneity = graycoprops(glcm, 'homogeneity')[0].mean()
        energy = graycoprops(glcm, 'energy')[0].mean()
        correlation = graycoprops(glcm, 'correlation')[0].mean()

        # テクスチャ複雑度 = 高コントラスト + 低均質性 + エネルギーとの関係
        # より高い値 = より複雑なテクスチャ
        texture_complexity = contrast * (1 - homogeneity) + (1 - energy) * 10

        return float(texture_complexity)

    except Exception as e:
        # GLCMが失敗した場合はSobelベースにフォールバック
        if h >= 3 and w >= 3:
            sobel_x = cv2.Sobel(image_gray, cv2.CV_64F, 1, 0, ksize=3)
            sobel_y = cv2.Sobel(image_gray, cv2.CV_64F, 0, 1, ksize=3)
            return float(np.sqrt(sobel_x**2 + sobel_y**2).mean())
        else:
            return float(image_gray.std())

def calculate_noise(image_gray):
    """ノイズ推定 - 改良型高周波エネルギー法（あらゆるサイズ対応）

    学術的に広く使用されるノイズ推定手法。
    小さいブロックでも動作するよう適応的に調整。
    """
    if image_gray.size == 0:
        return 0.0

    h, w = image_gray.shape

    # 非常に小さいブロック（< 4x4）の場合は標準偏差ベースのノイズ推定
    if h < 4 or w < 4:
        # ラプラシアンベースのノイズ推定（小さいブロック用）
        laplacian = cv2.Laplacian(image_gray.astype(np.float32), cv2.CV_64F)
        return float(np.abs(laplacian).mean())

    try:
        # 中〜大サイズ：周波数領域でのノイズ推定
        # ブロックサイズに応じて高周波領域の割合を調整
        img_float = np.float32(image_gray) / 255.0

        # DCT変換
        H = cv2.dct(img_float)

        # 適応的な高周波領域の選択
        # 小さいブロックでは高周波領域をより小さく設定
        if min(h, w) < 16:
            # 8x8などの小ブロック：右下の25%を高周波とする
            threshold_ratio = 0.75
        else:
            # 大きい画像：右下の10%を高周波とする
            threshold_ratio = 0.9

        high_freq_h = int(h * threshold_ratio)
        high_freq_w = int(w * threshold_ratio)

        # 高周波成分の絶対値の合計（ノイズレベル）
        noise_level = np.sum(np.abs(H[high_freq_h:, high_freq_w:]))

        # サイズ正規化（ブロックサイズによる比較を可能にする）
        noise_level = noise_level / (h * w)

        return float(noise_level)

    except Exception as e:
        # フォールバック：ラプラシアンベース
        laplacian = cv2.Laplacian(image_gray.astype(np.float32), cv2.CV_64F)
        return float(np.abs(laplacian).mean())

def calculate_edges(image_gray):
    """エッジ検出 - Sobel勾配ベース（あらゆるサイズ対応）

    Canny検出器より小さいブロックで安定。
    勾配強度の平均を計算し、エッジ密度を推定。
    """
    if image_gray.size == 0:
        return 0.0

    h, w = image_gray.shape

    # 非常に小さいブロック（< 3x3）の場合
    if h < 3 or w < 3:
        # 単純な差分ベースのエッジ推定
        if h >= 2 and w >= 2:
            diff_h = np.abs(np.diff(image_gray.astype(float), axis=0)).mean()
            diff_w = np.abs(np.diff(image_gray.astype(float), axis=1)).mean()
            return float((diff_h + diff_w) / 2)
        else:
            return 0.0

    try:
        # Sobel勾配ベースのエッジ検出（3x3以上で使用可能）
        # Sobelフィルタ適用
        sobel_x = cv2.Sobel(image_gray, cv2.CV_64F, 1, 0, ksize=3)
        sobel_y = cv2.Sobel(image_gray, cv2.CV_64F, 0, 1, ksize=3)

        # 勾配の大きさ
        gradient_magnitude = np.sqrt(sobel_x**2 + sobel_y**2)

        # エッジ強度の平均（パーセンテージ）
        edge_density = (gradient_magnitude.mean() / 255.0) * 100

        return float(edge_density)

    except Exception as e:
        # フォールバック：差分ベース
        diff_h = np.abs(np.diff(image_gray.astype(float), axis=0)).mean()
        diff_w = np.abs(np.diff(image_gray.astype(float), axis=1)).mean()
        return float((diff_h + diff_w) / 2)

def calculate_ringing(image_gray):
    """リンギング検出 - 適応的エッジ周辺分散法（あらゆるサイズ対応）

    圧縮アーティファクトの一種であるリンギング（エッジ周辺の振動）を検出。
    ブロックサイズに応じて適応的にカーネルサイズを調整。
    """
    if image_gray.size == 0:
        return 0.0

    h, w = image_gray.shape

    # 非常に小さいブロック（< 5x5）の場合
    if h < 5 or w < 5:
        # 小ブロックでは簡易的な局所分散を使用
        # 画像全体の2次微分（ラプラシアン）の標準偏差でリンギングを推定
        if h >= 3 and w >= 3:
            laplacian = cv2.Laplacian(image_gray, cv2.CV_64F)
            return float(np.std(laplacian))
        else:
            return 0.0

    try:
        # Sobel勾配ベースのエッジ検出（Cannyより安定）
        sobel_x = cv2.Sobel(image_gray, cv2.CV_64F, 1, 0, ksize=3)
        sobel_y = cv2.Sobel(image_gray, cv2.CV_64F, 0, 1, ksize=3)
        gradient_magnitude = np.sqrt(sobel_x**2 + sobel_y**2)

        # 適応的な閾値でエッジ検出
        threshold = gradient_magnitude.mean() + gradient_magnitude.std()
        edges = (gradient_magnitude > threshold).astype(np.uint8) * 255

        # ブロックサイズに応じてカーネルサイズを調整
        if min(h, w) < 16:
            kernel_size = 3  # 小ブロック用
            iterations = 1
        else:
            kernel_size = 5  # 大きい画像用
            iterations = 2

        kernel = np.ones((kernel_size, kernel_size), np.uint8)
        edge_region = cv2.dilate(edges, kernel, iterations=iterations)

        # エッジ領域のピクセルを取得
        edge_pixels = image_gray[edge_region > 0]

        # エッジ周辺の標準偏差（リンギングの指標）
        if len(edge_pixels) > 0:
            return float(np.std(edge_pixels))
        else:
            # エッジが検出されない場合は全体の2次微分を使用
            laplacian = cv2.Laplacian(image_gray, cv2.CV_64F)
            return float(np.std(laplacian))

    except Exception as e:
        # フォールバック：ラプラシアンの標準偏差
        laplacian = cv2.Laplacian(image_gray, cv2.CV_64F)
        return float(np.std(laplacian))

def calculate_frequency_ratios(image_gray):
    """周波数領域分析 - 適応的FFT法（あらゆるサイズ対応）

    低周波/高周波エネルギー比を計算。
    ブロックサイズに応じて適応的に周波数領域を分割。
    """
    if image_gray.size == 0:
        return 0.0, 0.0  # low_freq_ratio, high_freq_ratio

    h, w = image_gray.shape

    # 非常に小さいブロック（< 4x4）の場合
    if h < 4 or w < 4:
        # FFTが意味を持たないので、簡易的な推定
        # 標準偏差が大きい = 高周波成分が多い
        std_val = image_gray.std()
        mean_val = image_gray.mean()
        if mean_val > 0:
            variation_ratio = std_val / mean_val
            # 変動が大きいほど高周波が多い
            high_freq_ratio = min(variation_ratio, 1.0)
            low_freq_ratio = 1.0 - high_freq_ratio
            return float(low_freq_ratio), float(high_freq_ratio)
        else:
            return 0.5, 0.5

    try:
        # FFT計算
        f_transform = np.fft.fft2(image_gray)
        f_shift = np.fft.fftshift(f_transform)
        magnitude = np.abs(f_shift)

        center_h, center_w = h // 2, w // 2

        # 適応的な半径設定
        # 小さいブロックでは相対的に大きめの半径を使用
        if min(h, w) < 16:
            # 8x8などの小ブロック：半径を中心から40%程度に
            radius = max(1, min(center_h, center_w) * 0.4)
        else:
            # 大きい画像：従来通り1/3
            radius = min(center_h, center_w) // 3

        # 円形マスクで低周波領域を定義
        y, x = np.ogrid[:h, :w]
        mask = (x - center_w)**2 + (y - center_h)**2 <= radius**2

        low_freq_energy = np.sum(magnitude[mask])
        high_freq_energy = np.sum(magnitude[~mask])
        total_energy = low_freq_energy + high_freq_energy

        if total_energy == 0:
            return 0.5, 0.5

        return float(low_freq_energy / total_energy), float(high_freq_energy / total_energy)

    except Exception as e:
        # フォールバック：標準偏差ベース
        std_val = image_gray.std()
        mean_val = image_gray.mean()
        if mean_val > 0:
            variation_ratio = std_val / mean_val
            high_freq_ratio = min(variation_ratio, 1.0)
            low_freq_ratio = 1.0 - high_freq_ratio
            return float(low_freq_ratio), float(high_freq_ratio)
        else:
            return 0.5, 0.5

def import_ground_truth_data(root_dir, db_path, original_images_dir=None, processed_images_dir=None):
    """
    Traverses the directory structure, calculates block-level metrics, and imports data into the DB.

    Args:
        root_dir: Root directory containing the analysis results
        db_path: Path to the SQLite database
        original_images_dir: Directory containing original images (optional, auto-detected if not provided)
        processed_images_dir: Directory containing processed images (optional, auto-detected if not provided)
    """
    root_path = Path(root_dir)
    if not root_path.is_dir():
        print(f"Error: Root directory not found at {root_dir}")
        return

    create_db_and_tables(db_path)

    # Auto-detect image directories if not provided
    if original_images_dir is None:
        # Try images_base subdirectory
        candidate = root_path / 'images_base'
        if candidate.exists() and candidate.is_dir():
            original_images_dir = str(candidate)
            print(f"Auto-detected original images directory: {original_images_dir}")
        else:
            print(f"Warning: Could not auto-detect original images directory. Looked for: {candidate}")

    if processed_images_dir is None:
        # Try root directory for processed images
        processed_images_dir = str(root_path)
        print(f"Auto-detected processed images directory: {processed_images_dir}")

    conn = None
    try:
        conn = sqlite3.connect(db_path)

        # パフォーマンス最適化（キャッシュサイズのみ・安全）
        cursor = conn.cursor()
        cursor.execute("PRAGMA cache_size = -2000000")   # 2GBキャッシュ
        print("SQLite PRAGMA cache_size set to 2GB")

        if not root_path.name.startswith('detailed_'):
            print(f"Error: The selected directory '{root_dir}' is not a 'detailed_*' folder. Please select a directory that starts with 'detailed_'.")
            return

        current_detailed_dir = root_path

        # images_baseフォルダの存在チェック（厳密な検証）
        images_base_path = current_detailed_dir / 'images_base'
        if not images_base_path.exists() or not images_base_path.is_dir():
            print(f"Error: 元画像フォルダ 'images_base' が見つかりません: {images_base_path}")
            print(f"正しいディレクトリ構造:")
            print(f"  {current_detailed_dir.name}/")
            print(f"    images_base/          <- 元画像フォルダ（必須）")
            print(f"      00000001_000.png")
            print(f"    [モデル名]/           <- 分析結果フォルダ")
            print(f"      [画像ID]/")
            print(f"        analysis_results.json")
            print(f"        p6_local_quality_data.csv")
            print(f"    00000001_000.png      <- AI処理後画像（直下に配置）")
            return

        # Filter only directories, excluding 'images_base'
        model_dirs = [d for d in current_detailed_dir.glob('*') if d.is_dir() and d.name != 'images_base']
        if not model_dirs:
            print(f"Error: モデルディレクトリが見つかりません: {current_detailed_dir}")
            print(f"'images_base'以外のサブディレクトリ（AI処理後データ）が必要です。")
            return

        # モデルディレクトリの構造検証
        valid_model_dirs = []
        for model_dir in model_dirs:
            # モデルディレクトリ内に画像IDサブディレクトリがあるか確認
            image_dirs = [d for d in model_dir.glob('*') if d.is_dir()]
            if image_dirs:
                # 少なくとも1つのディレクトリにanalysis_results.jsonがあるか確認
                has_valid_data = any((d / 'analysis_results.json').exists() for d in image_dirs)
                if has_valid_data:
                    valid_model_dirs.append(model_dir)
                else:
                    print(f"Warning: {model_dir.name} にanalysis_results.jsonが見つかりません。スキップします。")

        if not valid_model_dirs:
            print(f"Error: 有効なモデルディレクトリが見つかりません。")
            print(f"各モデルディレクトリには画像IDサブディレクトリとanalysis_results.jsonが必要です。")
            return

        model_dirs = valid_model_dirs

        # 統計情報の収集
        import_stats = {
            'model_count': len(model_dirs),
            'image_count': 0,
            'global_records': 0,
            'local_records': 0
        }

        for model_dir in model_dirs:
            model_id = model_dir.name
            # Filter only directories
            image_dirs = [d for d in model_dir.glob('*') if d.is_dir()]
            if not image_dirs:
                print(f"No image directories found in {model_dir}")
                continue

            for image_dir in image_dirs:
                image_id = image_dir.name
                json_file = image_dir / 'analysis_results.json'
                csv_file = image_dir / 'p6_local_quality_data.csv'

                if not json_file.exists() or not csv_file.exists():
                    print(f"Warning: JSON or CSV file not found in {image_dir}, skipping.")
                    continue

                print(f"Processing {model_id}/{image_id}...")

                with open(json_file, 'r', encoding='utf-8') as f:
                    json_data = json.load(f)
                
                # Insert global metrics first
                global_metrics_data = parse_json_data(json_data, model_id, image_id)
                insert_global_metrics(conn, global_metrics_data)
                import_stats['image_count'] += 1

                # --- Start of Block-level Metric Calculation ---
                df_local_data = pd.read_csv(csv_file)

                # Get image paths from JSON data
                original_img_path_json = json_data.get('original_path')
                processed_img_path_json = json_data.get('image2_path')

                if not original_img_path_json or not processed_img_path_json:
                    print(f"Warning: Image paths not found in JSON for {image_id}, skipping block analysis.")
                    continue

                # Helper function to find image locally
                def find_image(json_path, search_dir, image_type):
                    """Find image locally, trying JSON path first, then search directory."""
                    # Try the JSON path as-is
                    if os.path.exists(json_path):
                        return json_path

                    # Extract filename from JSON path
                    filename = os.path.basename(json_path)

                    # Try in specified search directory
                    if search_dir:
                        candidate = os.path.join(search_dir, filename)
                        if os.path.exists(candidate):
                            return candidate

                    # Try in current image_dir (convert Path to string)
                    candidate = str(image_dir / filename)
                    if os.path.exists(candidate):
                        return candidate

                    print(f"Warning: Could not find {image_type} image: {json_path}")
                    print(f"  Searched in: {search_dir}, {str(image_dir)}")
                    return None

                # Find images locally
                original_img_path = find_image(original_img_path_json, original_images_dir, "original")
                processed_img_path = find_image(processed_img_path_json, processed_images_dir, "processed")

                if not original_img_path or not processed_img_path:
                    print(f"Skipping block analysis for {image_id}")
                    continue

                # Load images
                img_original = cv2.imread(original_img_path, cv2.IMREAD_GRAYSCALE)
                img_processed = cv2.imread(processed_img_path, cv2.IMREAD_GRAYSCALE)

                if img_original is None or img_processed is None:
                    print(f"Warning: Could not read images for {image_id}")
                    print(f"  Original: {original_img_path}")
                    print(f"  Processed: {processed_img_path}")
                    continue
                
                # Prepare new columns
                new_columns = {
                    'entropy_original_block': [], 'entropy_processed_block': [],
                    'artifact_block_original_block': [], 'artifact_block_processed_block': [],
                    'contrast_original_block': [], 'contrast_processed_block': [],
                    'sharpness_original_block': [], 'sharpness_processed_block': [],
                    'texture_original_block': [], 'texture_processed_block': [],
                    'noise_original_block': [], 'noise_processed_block': [],
                    'edges_original_block': [], 'edges_processed_block': [],
                    'artifact_ringing_original_block': [], 'artifact_ringing_processed_block': [],
                    'low_freq_ratio_original_block': [], 'low_freq_ratio_processed_block': [],
                    'high_freq_ratio_original_block': [], 'high_freq_ratio_processed_block': []
                }

                # Iterate over each block
                for index, row in df_local_data.iterrows():
                    y_start, y_end = int(row['pixel_y_start']), int(row['pixel_y_end'])
                    x_start, x_end = int(row['pixel_x_start']), int(row['pixel_x_end'])

                    # Crop blocks
                    block_original = img_original[y_start:y_end, x_start:x_end]
                    block_processed = img_processed[y_start:y_end, x_start:x_end]

                    if block_original.size == 0 or block_processed.size == 0:
                        # Append NaNs or default values if block is empty
                        for col_list in new_columns.values():
                            col_list.append(np.nan)
                        continue

                    # Calculate metrics for original block
                    new_columns['entropy_original_block'].append(calculate_entropy(block_original))
                    new_columns['artifact_block_original_block'].append(detect_artifacts(block_original)) # Only block_noise
                    new_columns['contrast_original_block'].append(calculate_contrast(block_original))
                    new_columns['sharpness_original_block'].append(calculate_sharpness(block_original))
                    new_columns['texture_original_block'].append(calculate_texture(block_original))
                    new_columns['noise_original_block'].append(calculate_noise(block_original))
                    new_columns['edges_original_block'].append(calculate_edges(block_original))
                    new_columns['artifact_ringing_original_block'].append(calculate_ringing(block_original))
                    low_freq_orig, high_freq_orig = calculate_frequency_ratios(block_original)
                    new_columns['low_freq_ratio_original_block'].append(low_freq_orig)
                    new_columns['high_freq_ratio_original_block'].append(high_freq_orig)

                    # Calculate metrics for processed block
                    new_columns['entropy_processed_block'].append(calculate_entropy(block_processed))
                    new_columns['artifact_block_processed_block'].append(detect_artifacts(block_processed)) # Only block_noise
                    new_columns['contrast_processed_block'].append(calculate_contrast(block_processed))
                    new_columns['sharpness_processed_block'].append(calculate_sharpness(block_processed))
                    new_columns['texture_processed_block'].append(calculate_texture(block_processed))
                    new_columns['noise_processed_block'].append(calculate_noise(block_processed))
                    new_columns['edges_processed_block'].append(calculate_edges(block_processed))
                    new_columns['artifact_ringing_processed_block'].append(calculate_ringing(block_processed))
                    low_freq_proc, high_freq_proc = calculate_frequency_ratios(block_processed)
                    new_columns['low_freq_ratio_processed_block'].append(low_freq_proc)
                    new_columns['high_freq_ratio_processed_block'].append(high_freq_proc)

                # Add new columns to the DataFrame
                for col_name, col_values in new_columns.items():
                    df_local_data[col_name] = col_values
                # --- End of Block-level Metric Calculation ---

                # Insert enriched local data
                insert_local_metrics(conn, df_local_data, model_id, image_id)

        print(f"Data import complete for {root_dir} into {db_path}")

        # Get final statistics from database
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM global_comparison_metrics")
        import_stats['global_records'] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM local_comparison_metrics")
        import_stats['local_records'] = cursor.fetchone()[0]

        # Calculate and save SHA-256 checksum for database
        save_db_checksum(db_path)

        # Create comprehensive manifest
        create_db_manifest(db_path, root_dir, original_images_dir, processed_images_dir, import_stats)

    except Exception as e:
        print(f"An error occurred during data import: {e}")
    finally:
        if conn:
            conn.close()

def main():
    parser = argparse.ArgumentParser(description="Import ground truth analysis data into a new SQLite database.")
    parser.add_argument('--root_dir', required=True, help='Root directory containing detailed_* folders.')
    parser.add_argument('--db_path', default='ground_truth_analysis.db', help='Path to the output SQLite database file.')
    parser.add_argument('--original_images_dir', default=None, help='Directory containing original images (auto-detected if not provided).')
    parser.add_argument('--processed_images_dir', default=None, help='Directory containing processed images (auto-detected if not provided).')
    args = parser.parse_args()

    import_ground_truth_data(args.root_dir, args.db_path, args.original_images_dir, args.processed_images_dir)

if __name__ == "__main__":
    main()
