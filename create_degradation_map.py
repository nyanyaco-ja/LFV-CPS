import sqlite3
import pandas as pd
import numpy as np
import os
import argparse
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns

# Define the dimensions of the SSIM heatmap. Assumes 128x128 blocks.
HEATMAP_DIMS = (128, 128)

# Define SSIM thresholds for hierarchical classification.
# The labels correspond to the range *above* the threshold.
# For example, a value of 0.95 falls into the 'Excellent' category.
SSIM_HIERARCHY = {
    "Excellent": 0.95,
    "Good": 0.90,
    "Moderate": 0.85,
    "Poor": 0.0, # All values above 0.0 fall into at least this category
}

def get_ssim_tier(ssim_value):
    """Assigns an SSIM value to a predefined tier."""
    # Iterate from highest quality to lowest
    for tier, threshold in sorted(SSIM_HIERARCHY.items(), key=lambda item: item[1], reverse=True):
        if ssim_value >= threshold:
            return tier
    return "Unknown" # Should not happen with the 'Poor' category at 0.0

def create_degradation_map(db_path, output_dir):
    """
    Generates structural degradation maps (heatmaps) and associated CSV data.
    """
    output_path = Path(output_dir)
    heatmap_dir = output_path / "degradation_heatmaps"
    heatmap_dir.mkdir(parents=True, exist_ok=True)

    conn = None
    try:
        conn = sqlite3.connect(db_path)
        query = "SELECT condition_name, model_id, image_id, row, col, local_ssim FROM local_analysis"
        df_local = pd.read_sql_query(query, conn)

        if df_local.empty:
            print("No data found in 'local_analysis' table.")
            return

        # Add SSIM tier to each block
        df_local['ssim_tier'] = df_local['local_ssim'].apply(get_ssim_tier)

        # --- 1. Aggregate spatial distribution by SSIM tier for each model and processing type ---
        print("Aggregating spatial distribution by SSIM tier...")
        # We group by model, processing_type, ssim_tier, and spatial location (row, col)
        # and count how many patches fall into that bucket across all images.
        spatial_degradation_summary = df_local.groupby(
            ['model_id', 'ssim_tier', 'row', 'col']
        ).size().reset_index(name='patch_count')

        # Save the aggregated data to CSV
        output_csv_path = output_path / 'structural_degradation_summary.csv'
        spatial_degradation_summary.to_csv(output_csv_path, index=False)
        print(f"Aggregated spatial degradation summary saved to {output_csv_path}")

        # --- 2. Generate and Save Structural Degradation Heatmaps ---
        print("Generating structural degradation heatmaps...")
        
        # Filter for 'Poor' and 'Moderate' tiers for degradation focus
        degradation_tiers = ['Poor', 'Moderate']
        df_degradation = df_local[df_local['ssim_tier'].isin(degradation_tiers)]

        # Group by model and ssim_tier for heatmaps
        degradation_groups = df_degradation.groupby(['model_id', 'ssim_tier'])
        
        for (model, ssim_tier), df_group in degradation_groups:
            # Create a heatmap for the count of degradation patches
            heatmap_data = np.zeros(HEATMAP_DIMS)
            for _, row_data in df_group.iterrows():
                heatmap_data[int(row_data['row']), int(row_data['col'])] += 1 # Count occurrences

            plt.figure(figsize=(12, 10))
            sns.heatmap(heatmap_data, annot=False, cmap="hot_r", cbar_kws={'label': 'Count of Degradation Patches'})
            plt.title(f"Structural Degradation Map\nModel: {model}, Tier: {ssim_tier}")
            plt.xlabel("Column")
            plt.ylabel("Row")

            filename = f"degradation_map_{model}_{ssim_tier}.png"
            filepath = heatmap_dir / filename
            plt.savefig(filepath, dpi=150)
            plt.close()

        print(f"Saved degradation heatmaps to {heatmap_dir}")

    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if conn:
            conn.close()

def main():
    parser = argparse.ArgumentParser(description="Generate structural degradation maps and associated CSV data.")
    parser.add_argument('--db_path', default='lfv_analysis.db', help='Path to the SQLite database file.')
    parser.add_argument('--output_dir', required=True, help='Directory to save the output CSV and heatmaps.')
    args = parser.parse_args()

    create_degradation_map(args.db_path, args.output_dir)

if __name__ == "__main__":
    main()
