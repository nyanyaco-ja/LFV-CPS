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

def visualize_spatial_distribution(csv_path, output_dir, skip_comparison_plot=False):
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

    # --- 2. Generate Comparison Plot for the Primary Tier Across All Models ---
    if not skip_comparison_plot:
        print(f"\n--- Generating comparison plot for the '{PRIMARY_TIER_TO_VISUALIZE}' tier ---")
        
        if not df_tier.empty:
            # Get unique models and processing types
            models = df_tier['model_id'].unique()
            proc_types = df_tier['processing_type'].unique()
            
            # Create a grid of plots
            num_cols = len(proc_types)
            num_rows = len(models)
            
            if num_rows == 0 or num_cols == 0:
                print("Not enough models or processing types to generate a comparison plot.")
                return
                
            fig, axes = plt.subplots(num_rows, num_cols, figsize=(6 * num_cols, 5 * num_rows), squeeze=False)
            fig.suptitle(f"Comparison of Spatial Distribution for '{PRIMARY_TIER_TO_VISUALIZE}' Patches", fontsize=16, y=1.02)

            for r, model in enumerate(models):
                for c, proc_type in enumerate(proc_types):
                    ax = axes[r, c]
                    
                    df_subset = df_tier[(df_tier['model_id'] == model) & (df_tier['processing_type'] == proc_type)]
                    
                    heatmap_data = np.full(HEATMAP_DIMS, 0.0)
                    if not df_subset.empty:
                        for _, row in df_subset.iterrows():
                            heatmap_data[int(row['row']), int(row['col'])] = row['patch_count']

                    sns.heatmap(heatmap_data, ax=ax, cbar=False, cmap="inferno")
                    ax.set_title(f"Model: {model}\nType: {proc_type}")
                    ax.set_xlabel("")
                    ax.set_ylabel("")
                    ax.set_xticks([])
                    ax.set_yticks([])

            plt.tight_layout(rect=[0, 0, 1, 1])
            comp_filename = f"comparison_{PRIMARY_TIER_TO_VISUALIZE}_distribution.png"
            comp_filepath = output_path / comp_filename
            plt.savefig(comp_filepath, dpi=200)
            plt.close()
            print(f"  - Saved comparison plot: {comp_filepath}")
    else:
        print(f"Skipping generation of comparison plot as requested.")

def main():
    parser = argparse.ArgumentParser(description="Visualize SSIM hierarchical spatial distribution.")
    parser.add_argument('--csv_path', required=True, help='Path to the ssim_hierarchical_distribution.csv file.')
    parser.add_argument('--output_dir', required=True, help='Directory to save the generated plots.')
    parser.add_argument('--skip_comparison_plot', action='store_true', help='If set, skips the generation of the comparison plot.')
    args = parser.parse_args()

    visualize_spatial_distribution(args.csv_path, args.output_dir, args.skip_comparison_plot)

if __name__ == "__main__":
    main()
