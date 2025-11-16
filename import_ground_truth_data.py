import sqlite3
import pandas as pd
import json
import argparse
from pathlib import Path
import re
import os
import cv2
import numpy as np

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
    data = {
        'model_id': model_id,
        'image_id': image_id,
        'original_image_path': json_data.get('original_path'),
        'processed_image_path': json_data.get('image2_path'),
        'timestamp': json_data.get('timestamp'),

        'ssim_vs_original': json_data.get('ssim', {}).get('img2_vs_original'),
        'ms_ssim_vs_original': json_data.get('ms_ssim'),
        'psnr_vs_original': json_data.get('psnr', {}).get('img2_vs_original'),
        'mae_vs_original': json_data.get('mae', {}).get('img2_vs_original'),
        'lpips_vs_original': json_data.get('lpips'),
        'clip_similarity_vs_original': json_data.get('clip_similarity', {}).get('img2_vs_original'),
        'delta_e_vs_original': json_data.get('color_distribution', {}).get('delta_e', {}).get('img2_vs_original'),

        'sharpness_original': json_data.get('sharpness', {}).get('img1'),
        'contrast_original': json_data.get('contrast', {}).get('img1'),
        'entropy_original': json_data.get('entropy', {}).get('img1'),
        'noise_original': json_data.get('noise', {}).get('img1'),
        'artifact_block_original': json_data.get('artifacts', {}).get('img1_block_noise'),
        'artifact_ringing_original': json_data.get('artifacts', {}).get('img1_ringing'),
        'edges_density_original': json_data.get('edges', {}).get('img1_density'),
        'high_freq_ratio_original': json_data.get('frequency_analysis', {}).get('img1', {}).get('high_freq_ratio'),
        'texture_complexity_original': json_data.get('texture', {}).get('img1', {}).get('texture_complexity'),
        'total_score_original': json_data.get('total_score', {}).get('img1'),

        'sharpness_processed': json_data.get('sharpness', {}).get('img2'),
        'contrast_processed': json_data.get('contrast', {}).get('img2'),
        'entropy_processed': json_data.get('entropy', {}).get('img2'),
        'noise_processed': json_data.get('noise', {}).get('img2'),
        'artifact_block_processed': json_data.get('artifacts', {}).get('img2_block_noise'),
        'artifact_ringing_processed': json_data.get('artifacts', {}).get('img2_ringing'),
        'edges_density_processed': json_data.get('edges', {}).get('img2_density'),
        'high_freq_ratio_processed': json_data.get('frequency_analysis', {}).get('img2', {}).get('high_freq_ratio'),
        'texture_complexity_processed': json_data.get('texture', {}).get('img2', {}).get('texture_complexity'),
        'total_score_processed': json_data.get('total_score', {}).get('img2'),

        'sharpness_difference_pct': json_data.get('sharpness', {}).get('difference_pct'),
        'contrast_difference_pct': json_data.get('contrast', {}).get('difference_pct'),
        'edges_difference_pct': json_data.get('edges', {}).get('difference_pct'),
        'noise_ratio': json_data.get('noise', {}).get('noise_ratio'),
        'artifact_ratio': json_data.get('artifacts', {}).get('artifact_ratio'),
        'texture_preservation_ratio': json_data.get('texture', {}).get('preservation_ratio'),
        'entropy_preservation_ratio': json_data.get('entropy', {}).get('preservation_ratio'),

        'mae_img1_diff_ratio': json_data.get('mae', {}).get('img1_diff_ratio'),
        'mae_img2_diff_ratio': json_data.get('mae', {}).get('img2_diff_ratio'),
        'mae_img1_text_mae': json_data.get('mae', {}).get('img1_text_mae'),
        'mae_img2_text_mae': json_data.get('mae', {}).get('img2_text_mae'),
        'text_region_ratio': json_data.get('mae', {}).get('text_region_ratio'),
        'clip_is_document': json_data.get('clip_similarity', {}).get('is_document'),
        'histogram_correlation': json_data.get('histogram_correlation'),
        'local_quality_mean_ssim': json_data.get('local_quality', {}).get('mean_ssim'),
        'local_quality_min_ssim': json_data.get('local_quality', {}).get('min_ssim'),
        'local_quality_max_ssim': json_data.get('local_quality', {}).get('max_ssim'),
        'local_quality_std_ssim': json_data.get('local_quality', {}).get('std_ssim'),

        'lab_L_mean_original': json_data.get('color_distribution', {}).get('img1', {}).get('LAB', {}).get('L_mean'),
        'lab_L_std_original': json_data.get('color_distribution', {}).get('img1', {}).get('LAB', {}).get('L_std'),
        'lab_a_mean_original': json_data.get('color_distribution', {}).get('img1', {}).get('LAB', {}).get('a_mean'),
        'lab_a_std_original': json_data.get('color_distribution', {}).get('img1', {}).get('LAB', {}).get('a_std'),
        'lab_b_mean_original': json_data.get('color_distribution', {}).get('img1', {}).get('LAB', {}).get('b_mean'),
        'lab_b_std_original': json_data.get('color_distribution', {}).get('img1', {}).get('LAB', {}).get('b_std'),
        'lab_L_mean_processed': json_data.get('color_distribution', {}).get('img2', {}).get('LAB', {}).get('L_mean'),
        'lab_L_std_processed': json_data.get('color_distribution', {}).get('img2', {}).get('LAB', {}).get('L_std'),
        'lab_a_mean_processed': json_data.get('color_distribution', {}).get('img2', {}).get('LAB', {}).get('a_mean'),
        'lab_a_std_processed': json_data.get('color_distribution', {}).get('img2', {}).get('LAB', {}).get('a_std'),
        'lab_b_mean_processed': json_data.get('color_distribution', {}).get('img2', {}).get('LAB', {}).get('b_mean'),
        'lab_b_std_processed': json_data.get('color_distribution', {}).get('img2', {}).get('LAB', {}).get('b_std'),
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
               'sharpness_original_block', 'sharpness_processed_block']
    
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

    return block_noise, ringing

def import_ground_truth_data(root_dir, db_path):
    """
    Traverses the directory structure, calculates block-level metrics, and imports data into the DB.
    """
    root_path = Path(root_dir)
    if not root_path.is_dir():
        print(f"Error: Root directory not found at {root_dir}")
        return

    create_db_and_tables(db_path)
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        if not root_path.name.startswith('detailed_'):
            print(f"Error: The selected directory '{root_dir}' is not a 'detailed_*' folder. Please select a directory that starts with 'detailed_'.")
            return

        current_detailed_dir = root_path
        model_dirs = list(current_detailed_dir.glob('*'))
        if not model_dirs:
            print(f"No model directories found in {current_detailed_dir}")
            return

        for model_dir in model_dirs:
            model_id = model_dir.name
            image_dirs = list(model_dir.glob('*'))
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

                # --- Start of Block-level Metric Calculation ---
                df_local_data = pd.read_csv(csv_file)

                # Get image paths from JSON data
                original_img_path = json_data.get('original_path')
                processed_img_path = json_data.get('image2_path')

                if not original_img_path or not processed_img_path:
                    print(f"Warning: Image paths not found in JSON for {image_id}, skipping block analysis.")
                    continue
                
                # Construct absolute paths if they are relative
                if not os.path.isabs(original_img_path):
                    original_img_path = os.path.join(image_dir, original_img_path)
                if not os.path.isabs(processed_img_path):
                    processed_img_path = os.path.join(image_dir, processed_img_path)

                # Load images
                img_original = cv2.imread(original_img_path, cv2.IMREAD_GRAYSCALE)
                img_processed = cv2.imread(processed_img_path, cv2.IMREAD_GRAYSCALE)

                if img_original is None or img_processed is None:
                    print(f"Warning: Could not read images for {image_id}, skipping block analysis.")
                    continue
                
                # Prepare new columns
                new_columns = {
                    'entropy_original_block': [], 'entropy_processed_block': [],
                    'artifact_block_original_block': [], 'artifact_block_processed_block': [],
                    'contrast_original_block': [], 'contrast_processed_block': [],
                    'sharpness_original_block': [], 'sharpness_processed_block': []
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
                    block_noise_orig, _ = detect_artifacts(block_original)
                    new_columns['artifact_block_original_block'].append(block_noise_orig)
                    new_columns['contrast_original_block'].append(calculate_contrast(block_original))
                    new_columns['sharpness_original_block'].append(calculate_sharpness(block_original))

                    # Calculate metrics for processed block
                    new_columns['entropy_processed_block'].append(calculate_entropy(block_processed))
                    block_noise_proc, _ = detect_artifacts(block_processed)
                    new_columns['artifact_block_processed_block'].append(block_noise_proc)
                    new_columns['contrast_processed_block'].append(calculate_contrast(block_processed))
                    new_columns['sharpness_processed_block'].append(calculate_sharpness(block_processed))

                # Add new columns to the DataFrame
                for col_name, col_values in new_columns.items():
                    df_local_data[col_name] = col_values
                # --- End of Block-level Metric Calculation ---

                # Insert enriched local data
                insert_local_metrics(conn, df_local_data, model_id, image_id)
                    
        print(f"Data import complete for {root_dir} into {db_path}")

    except Exception as e:
        print(f"An error occurred during data import: {e}")
    finally:
        if conn:
            conn.close()

def main():
    parser = argparse.ArgumentParser(description="Import ground truth analysis data into a new SQLite database.")
    parser.add_argument('--root_dir', required=True, help='Root directory containing detailed_* folders.')
    parser.add_argument('--db_path', default='ground_truth_analysis.db', help='Path to the output SQLite database file.')
    args = parser.parse_args()

    import_ground_truth_data(args.root_dir, args.db_path)

if __name__ == "__main__":
    main()
