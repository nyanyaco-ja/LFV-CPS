import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import os
import argparse
from pathlib import Path
import numpy as np

# --- Configuration ---
# Define the dimensions of the SSIM heatmap. Assumes 128x128 blocks.
HEATMAP_DIMS = (128, 128)
# The SSIM tier to focus on for spatial distribution plots.
# 'Poor' is often the most informative for analyzing failures.
PRIMARY_TIER_TO_VISUALIZE = "Poor"

def visualize_spatial_distribution(csv_path, output_dir):
    """
    Visualizes the aggregated spatial distribution of SSIM tiers.
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    try:
        df = pd.read_csv(csv_path)
    except FileNotFoundError:
        print(f"Error: The file was not found at {csv_path}")
        return

    if df.empty:
        print("The input CSV is empty. No plots to generate.")
        return

    # --- 1. Generate Spatial Heatmap for the Primary Tier for Each Model ---
    print(f"--- Generating spatial heatmaps for the '{PRIMARY_TIER_TO_VISUALIZE}' tier ---")
    
    # Filter for the primary tier
    df_tier = df[df['ssim_tier'] == PRIMARY_TIER_TO_VISUALIZE]

    if df_tier.empty:
        print(f"No data found for the '{PRIMARY_TIER_TO_VISUALIZE}' tier. Skipping these plots.")
    else:
        model_groups = df_tier.groupby(['model_id', 'processing_type'])
        
        for (model, proc_type), df_group in model_groups:
            heatmap_data = np.full(HEATMAP_DIMS, 0.0)
            for _, row in df_group.iterrows():
                heatmap_data[int(row['row']), int(row['col'])] = row['patch_count']

            plt.figure(figsize=(12, 10))
            sns.heatmap(heatmap_data, annot=False, cmap="inferno", cbar_kws={'label': 'Patch Count'})
            plt.title(f"Spatial Distribution of '{PRIMARY_TIER_TO_VISUALIZE}' Patches\nModel: {model}, Type: {proc_type}")
            plt.xlabel("Column")
            plt.ylabel("Row")

            filename = f"dist_{PRIMARY_TIER_TO_VISUALIZE}_{model}_{proc_type}.png"
            filepath = output_path / filename
            plt.savefig(filepath, dpi=150)
            plt.close()
            print(f"  - Saved: {filepath}")

def main():
    parser = argparse.ArgumentParser(description="Visualize SSIM hierarchical spatial distribution.")
    parser.add_argument('--csv_path', required=True, help='Path to the ssim_hierarchical_distribution.csv file.')
    parser.add_argument('--output_dir', required=True, help='Directory to save the generated plots.')
    args = parser.parse_args()

    visualize_spatial_distribution(args.csv_path, args.output_dir)

if __name__ == "__main__":
    main()
