import pandas as pd
import numpy as np
import argparse
from pathlib import Path

# --- Configuration ---
# The SSIM tier to focus on for the analysis.
PRIMARY_TIER_TO_ANALYZE = "Poor"
# Define the center of the 128x128 image grid.
# The center is between pixels 63 and 64, so we use 63.5.
IMAGE_CENTER = (63.5, 63.5)

def analyze_spatial_tendency(csv_path, output_dir):
    """
    Analyzes the spatial tendency (central vs. peripheral) of low-quality patches.
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    try:
        df = pd.read_csv(csv_path, dtype={'processing_type': str})
    except FileNotFoundError:
        print(f"Error: The input file was not found at {csv_path}")
        return

    if df.empty:
        print("The input CSV is empty. No analysis can be performed.")
        return

    # 1. Filter for the primary tier to analyze
    df_tier = df[df['ssim_tier'] == PRIMARY_TIER_TO_ANALYZE].copy()

    if df_tier.empty:
        print(f"No data found for the '{PRIMARY_TIER_TO_ANALYZE}' tier. Cannot perform tendency analysis.")
        return

    # 2. Calculate the distance from the center for each patch
    df_tier['distance_from_center'] = np.sqrt(
        (df_tier['row'] - IMAGE_CENTER[0])**2 +
        (df_tier['col'] - IMAGE_CENTER[1])**2
    )

    # 3. Calculate the weighted average distance for each model
    # We need to weight the distance of each patch by its patch_count
    def weighted_avg(group):
        weights = group['patch_count']
        distances = group['distance_from_center']
        total_patches = weights.sum()
        if total_patches == 0:
            return pd.Series({'avg_distance': np.nan, 'std_dev_distance': np.nan, 'total_poor_patches': 0})
            
        # Weighted average
        avg_distance = (distances * weights).sum() / total_patches
        
        # Weighted standard deviation
        variance = ((distances - avg_distance)**2 * weights).sum() / total_patches
        std_dev_distance = np.sqrt(variance)
        
        return pd.Series({
            'avg_distance_from_center': avg_distance,
            'std_dev_distance': std_dev_distance,
            'total_poor_patches': total_patches
        })

    print(f"Analyzing spatial tendency for the '{PRIMARY_TIER_TO_ANALYZE}' tier...")
    
    # Group by model and processing type and apply the calculation
    tendency_results = df_tier.groupby(['model_id', 'processing_type']).apply(weighted_avg).reset_index()
    
    # Sort the results for better readability
    tendency_results = tendency_results.sort_values(by='avg_distance_from_center', ascending=True)

    # Ensure processing_type is consistently formatted as a string before saving
    tendency_results['processing_type'] = tendency_results['processing_type'].astype(str)

    # 4. Save and print the results
    output_csv_path = output_path / 'spatial_tendency_summary.csv'
    tendency_results.to_csv(output_csv_path, index=False)

    print("\n--- Spatial Tendency Analysis Summary ---")
    print(f"A lower 'avg_distance_from_center' means failures are more concentrated towards the image center.")
    print(f"A higher 'avg_distance_from_center' means failures are more concentrated towards the periphery.\n")
    print(tendency_results.to_string(index=False))
    print(f"\nAnalysis summary saved to: {output_csv_path}")


def main():
    parser = argparse.ArgumentParser(description="Analyze the spatial tendency (central vs. peripheral) of SSIM failures.")
    parser.add_argument('--csv_path', required=True, help='Path to the ssim_hierarchical_distribution.csv file.')
    parser.add_argument('--output_dir', required=True, help='Directory to save the analysis summary CSV.')
    args = parser.parse_args()

    analyze_spatial_tendency(args.csv_path, args.output_dir)

if __name__ == "__main__":
    main()
