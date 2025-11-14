import sqlite3
import pandas as pd
import numpy as np
import os
import argparse
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns

# --- Configuration ---
# Define SSIM thresholds for hierarchical classification.
# The labels correspond to the range *above* the threshold.
# For example, a value of 0.98 falls into the 'Excellent' category.
SSIM_HIERARCHY = {
    "Excellent": 0.95,
    "Good": 0.90,
    "Moderate": 0.85,
    "Poor": 0.0, # All values above 0.0 fall into at least this category
}

# Define the dimensions of the SSIM heatmap. Assumes 128x128 blocks.
HEATMAP_DIMS = (128, 128)

def get_ssim_tier(ssim_value):
    """Assigns an SSIM value to a predefined tier."""
    # Iterate from highest quality to lowest
    for tier, threshold in sorted(SSIM_HIERARCHY.items(), key=lambda item: item[1], reverse=True):
        if ssim_value >= threshold:
            return tier
    return "Unknown" # Should not happen with the 'Poor' category at 0.0

def analyze_and_visualize(db_path, output_dir):
    """
    Analyzes SSIM hierarchical distribution and generates heatmaps.
    """
    output_path = Path(output_dir)
    heatmap_dir = output_path / "ssim_heatmaps"
    heatmap_dir.mkdir(parents=True, exist_ok=True)

    conn = None
    try:
        conn = sqlite3.connect(db_path)
        query = "SELECT condition_name, model_id, image_id, processing_type, row, col, local_ssim FROM local_analysis"
        df_all_local = pd.read_sql_query(query, conn)

        if df_all_local.empty:
            print("No data found in 'local_analysis' table.")
            return

        # Add SSIM tier to each block
        df_all_local['ssim_tier'] = df_all_local['local_ssim'].apply(get_ssim_tier)

        # --- 1. Generate and Save SSIM Heatmaps for each image ---
        print("Generating SSIM heatmaps for each image...")
        image_groups = df_all_local.groupby(['condition_name', 'model_id', 'image_id', 'processing_type'])
        
        for (condition, model, image, proc_type), df_group in image_groups:
            heatmap_data = np.full(HEATMAP_DIMS, np.nan)
            for _, row in df_group.iterrows():
                heatmap_data[int(row['row']), int(row['col'])] = row['local_ssim']

            plt.figure(figsize=(12, 10))
            sns.heatmap(heatmap_data, annot=False, cmap="viridis", vmin=0.5, vmax=1.0)
            plt.title(f"SSIM Heatmap\nModel: {model}, Image: {image}, Type: {proc_type}")
            plt.xlabel("Column")
            plt.ylabel("Row")

            filename = f"heatmap_{model}_{image}_{proc_type}.png"
            filepath = heatmap_dir / filename
            plt.savefig(filepath, dpi=150)
            plt.close()

        print(f"Saved {len(image_groups)} heatmaps to {heatmap_dir}")


        # --- 2. Aggregate spatial distribution by SSIM tier for each model ---
        print("Aggregating spatial distribution by SSIM tier...")
        # We group by model, processing_type, ssim_tier, and spatial location (row, col)
        # and count how many patches fall into that bucket across all images.
        spatial_distribution = df_all_local.groupby(
            ['model_id', 'processing_type', 'ssim_tier', 'row', 'col']
        ).size().reset_index(name='patch_count')

        # Ensure processing_type is consistently formatted as a string
        spatial_distribution['processing_type'] = spatial_distribution['processing_type'].astype(str)

        # Save the aggregated data
        output_csv_path = output_path / 'ssim_hierarchical_distribution.csv'
        spatial_distribution.to_csv(output_csv_path, index=False)
        print(f"Aggregated spatial distribution data saved to {output_csv_path}")

    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if conn:
            conn.close()

def main():
    parser = argparse.ArgumentParser(description="Analyze SSIM hierarchical spatial distribution.")
    parser.add_argument('--db_path', default='lfv_analysis.db', help='Path to the SQLite database file.')
    parser.add_argument('--output_dir', required=True, help='Directory to save the output CSV and heatmaps.')
    args = parser.parse_args()

    analyze_and_visualize(args.db_path, args.output_dir)

if __name__ == "__main__":
    main()
