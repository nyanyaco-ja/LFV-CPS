import sqlite3
import pandas as pd
import numpy as np
import os
from datetime import datetime
from pathlib import Path
import argparse

# --- Configuration for Spatial Metrics ---
# Define a threshold for "low SSIM" to identify problematic blocks.
# Example: SSIM values below this are considered "low quality".
# User can adjust this.
LOW_SSIM_THRESHOLD = 0.95 

# Define how to categorize blocks into central vs. peripheral.
# This assumes a square image and divides it into a central square and a peripheral frame.
# User can adjust this.
# Example: CENTRAL_REGION_RATIO = 0.5 means the central 50% of the image (width and height)
# will be considered central.
CENTRAL_REGION_RATIO = 0.5 

def calculate_spatial_metrics(df_local, low_ssim_threshold, central_region_ratio):
    """
    Calculate spatial metrics for a single image's local SSIM data.
    
    Args:
        df_local (pd.DataFrame): DataFrame containing local SSIM data for one image.
                                 Expected columns: 'row', 'col', 'local_ssim'.
        low_ssim_threshold (float): SSIM value below which a block is considered low quality.
        central_region_ratio (float): Ratio to define the central region (e.g., 0.5 for central 50%).
                                      Assumes square blocks and image.
    Returns:
        dict: A dictionary of calculated spatial metrics.
    """
    metrics = {}

    # Determine image dimensions (assuming blocks are 1x1 for simplicity in row/col)
    max_row = df_local['row'].max()
    max_col = df_local['col'].max()
    
    # Calculate image center (approximate)
    center_row = max_row / 2
    center_col = max_col / 2

    # Identify low quality blocks
    low_quality_blocks = df_local[df_local['local_ssim'] < low_ssim_threshold]
    
    metrics['low_quality_block_count'] = len(low_quality_blocks)
    metrics['low_quality_block_ratio'] = len(df_local) / len(df_local) if len(df_local) > 0 else 0 # Fix: Should be len(low_quality_blocks) / len(df_local)
    if len(df_local) > 0:
        metrics['low_quality_block_ratio'] = len(low_quality_blocks) / len(df_local)
    else:
        metrics['low_quality_block_ratio'] = 0


    if not low_quality_blocks.empty:
        # Centroid of low quality blocks
        metrics['low_quality_centroid_row'] = low_quality_blocks['row'].mean()
        metrics['low_quality_centroid_col'] = low_quality_blocks['col'].mean()
        
        # Distance of centroid from image center
        metrics['low_quality_centroid_dist_from_center'] = np.sqrt(
            (metrics['low_quality_centroid_row'] - center_row)**2 + 
            (metrics['low_quality_centroid_col'] - center_col)**2
        )
        
        # Spread of low quality blocks (e.g., standard deviation of distances from centroid)
        distances_from_centroid = np.sqrt(
            (low_quality_blocks['row'] - metrics['low_quality_centroid_row'])**2 +
            (low_quality_blocks['col'] - metrics['low_quality_centroid_col'])**2
        )
        metrics['low_quality_spread'] = distances_from_centroid.std()
    else:
        metrics['low_quality_centroid_row'] = np.nan
        metrics['low_quality_centroid_col'] = np.nan
        metrics['low_quality_centroid_dist_from_center'] = np.nan
        metrics['low_quality_spread'] = np.nan

    # Central vs. Peripheral analysis
    central_row_min = center_row - (max_row * central_region_ratio / 2)
    central_row_max = center_row + (max_row * central_region_ratio / 2)
    central_col_min = center_col - (max_col * central_region_ratio / 2)
    central_col_max = center_col + (max_col * central_region_ratio / 2)

    central_blocks = df_local[
        (df_local['row'] >= central_row_min) & (df_local['row'] <= central_row_max) &
        (df_local['col'] >= central_col_min) & (df_local['col'] <= central_col_max)
    ]
    peripheral_blocks = df_local[
        ~((df_local['row'] >= central_row_min) & (df_local['row'] <= central_row_max) &
          (df_local['col'] >= central_col_min) & (df_local['col'] <= central_col_max))
    ]

    metrics['avg_ssim_central'] = central_blocks['local_ssim'].mean() if not central_blocks.empty else np.nan
    metrics['avg_ssim_peripheral'] = peripheral_blocks['local_ssim'].mean() if not peripheral_blocks.empty else np.nan
    metrics['ssim_central_vs_peripheral_diff'] = metrics['avg_ssim_central'] - metrics['avg_ssim_peripheral']


    return metrics

def main():
    parser = argparse.ArgumentParser(description="Calculate spatial metrics from local SSIM data in SQLite DB.")
    parser.add_argument('--db_path', default='lfv_analysis.db', help='Path to the SQLite database file.')
    parser.add_argument('--output_dir', required=True, help='Directory to save the output CSV file.')
    
    args = parser.parse_args()

    conn = None
    try:
        conn = sqlite3.connect(args.db_path)
        
        output_dir_path = Path(args.output_dir)
        output_dir_path.mkdir(parents=True, exist_ok=True) # Ensure output directory exists
        output_csv_path = output_dir_path / 'spatial_metrics_summary.csv'

        # Fetch all local analysis data
        query = "SELECT condition_name, model_id, image_id, processing_type, row, col, local_ssim FROM local_analysis"
        df_all_local = pd.read_sql_query(query, conn)
        
        if df_all_local.empty:
            print("No data found in 'local_analysis' table.")
            return

        # Group by image and calculate spatial metrics
        results = []
        for (condition, model, image, proc_type), df_group in df_all_local.groupby(
            ['condition_name', 'model_id', 'image_id', 'processing_type']
        ):
            image_metrics = {
                'condition_name': condition,
                'model_id': model,
                'image_id': image,
                'processing_type': proc_type
            }
            
            calculated_metrics = calculate_spatial_metrics(df_group, LOW_SSIM_THRESHOLD, CENTRAL_REGION_RATIO)
            image_metrics.update(calculated_metrics)
            results.append(image_metrics)
        
        df_results = pd.DataFrame(results)
        
        # Save results to CSV
        df_results.to_csv(output_csv_path, index=False)
        print(f"Spatial metrics calculated and saved to {output_csv_path}")

    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    main()