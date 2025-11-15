import sqlite3
import pandas as pd
import numpy as np
import argparse
from pathlib import Path

def analyze_ssim_factor_trends(db_path, output_csv_path):
    """
    Analyzes how other factors change as local_ssim decreases and saves the trends to a CSV.
    """
    conn = None
    try:
        conn = sqlite3.connect(db_path)

        # Load local_analysis data
        query_local = "SELECT condition_name, model_id, image_id, row, col, local_ssim FROM local_analysis"
        df_local = pd.read_sql_query(query_local, conn)

        if df_local.empty:
            print("No data found in 'local_analysis' table.")
            return

        # Load global_analysis data
        query_global = """
        SELECT condition_name, model_id, image_id,
               ssim, ms_ssim, psnr, lpips, sharpness, sharpness_diff_pct,
               contrast, contrast_diff_pct, entropy, noise, edge_density, edge_diff_pct,
               artifact_block, artifact_ringing, artifact_total, delta_e,
               high_freq_ratio, texture_complexity, local_quality_mean,
               local_quality_std, local_quality_min, histogram_corr, lab_L_mean, total_score
        FROM global_analysis
        """
        df_global = pd.read_sql_query(query_global, conn)

        if df_global.empty:
            print("No data found in 'global_analysis' table.")
            return

        # Merge local and global analysis data
        # Use a common set of columns for merging
        merge_cols = ['condition_name', 'model_id', 'image_id']
        df_merged = pd.merge(df_local, df_global, on=merge_cols, how='left')

        # Create custom bins and labels
        # Bins from 0.0 up to 1.0, with 0.01 steps from 0.90 to 1.0
        ssim_bins_edges = [0.0] + list(np.arange(0.80, 1.0, 0.01)) + [1.0]
        
        # Create labels for the intervals
        ssim_labels_intervals = []
        for i in range(len(ssim_bins_edges) - 1):
            ssim_labels_intervals.append(f"{ssim_bins_edges[i]:.2f}-{ssim_bins_edges[i+1]:.2f}")
        
        # --- DEBUGGING: Print generated bins and labels ---
        print("--- DEBUG: Binning Information ---")
        print("Bin Edges:", ssim_bins_edges)
        print("Bin Labels:", ssim_labels_intervals)
        print("------------------------------------")
        
        # First, create the cut with intervals
        df_merged['ssim_bin_temp'] = pd.cut(df_merged['local_ssim'], bins=ssim_bins_edges, labels=ssim_labels_intervals, right=False, include_lowest=True)
        
        # --- DEBUGGING: Print value counts after binning ---
        print("--- DEBUG: Value Counts per Bin ---")
        print(df_merged['ssim_bin_temp'].value_counts().sort_index())
        print("-----------------------------------")
        
        # Create a temporary column for the final bin labels
        df_merged['final_ssim_bin_label'] = df_merged['ssim_bin_temp'].astype(str) # Convert to string to allow "1.00" assignment
        df_merged.loc[df_merged['local_ssim'] == 1.0, 'final_ssim_bin_label'] = "1.00"

        # Define the complete ordered list of categories
        # This list should include all interval labels and "1.00"
        all_possible_labels = [label for label in ssim_labels_intervals if label is not None] + ["1.00"]
        
        # Sort the categories in descending order of SSIM
        # This custom sort key handles both interval strings and "1.00"
        def sort_key(label):
            if label == "1.00":
                return 1.0
            elif '-' in label:
                return float(label.split('-')[0])
            else: # Handle potential NaN or other unexpected values
                return -1.0 # Assign a low value for sorting purposes

        ordered_categories = sorted(all_possible_labels, key=sort_key, reverse=True)
        
        # Convert 'final_ssim_bin_label' to a Categorical type with the defined order
        df_merged['ssim_bin'] = pd.Categorical(df_merged['final_ssim_bin_label'], categories=ordered_categories, ordered=True)
        
        # Drop the temporary column
        df_merged = df_merged.drop(columns=['ssim_bin_temp', 'final_ssim_bin_label'])


        # Identify numerical columns from global_analysis for aggregation
        # Exclude identifiers and paths
        numerical_cols_global = [
            'ssim', 'ms_ssim', 'psnr', 'lpips', 'sharpness', 'sharpness_diff_pct',
            'contrast', 'contrast_diff_pct', 'entropy', 'noise', 'edge_density', 'edge_diff_pct',
            'artifact_block', 'artifact_ringing', 'artifact_total', 'delta_e',
            'high_freq_ratio', 'texture_complexity', 'local_quality_mean',
            'local_quality_std', 'local_quality_min', 'histogram_corr', 'lab_L_mean', 'total_score'
        ]
        
        # Filter to only include columns that actually exist in df_merged
        numerical_cols_global = [col for col in numerical_cols_global if col in df_merged.columns]

        # Group and aggregate
        grouped_data = df_merged.groupby(['model_id', 'ssim_bin'], observed=False).agg(
            patch_count=('local_ssim', 'count'),
            avg_row=('row', 'mean'),
            avg_col=('col', 'mean'),
            avg_local_ssim=('local_ssim', 'mean'),
            **{f'avg_{col}': (col, 'mean') for col in numerical_cols_global}
        ).reset_index()

        # Sort by ssim_bin (which is categorical and ordered)
        grouped_data = grouped_data.sort_values(by=['model_id', 'ssim_bin'], ascending=[True, False])


        # Save to CSV
        output_path = Path(output_csv_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        grouped_data.to_csv(output_path, index=False)
        print(f"SSIM factor trends saved to {output_path}")

    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if conn:
            conn.close()

def main():
    parser = argparse.ArgumentParser(description="Analyze how other factors change as local_ssim decreases.")
    parser.add_argument('--db_path', default='lfv_analysis.db', help='Path to the SQLite database file.')
    parser.add_argument('--output_csv', default='hierarchical_analysis_results/ssim_factor_trends.csv', help='Path to save the output CSV file.')
    args = parser.parse_args()

    analyze_ssim_factor_trends(args.db_path, args.output_csv)

if __name__ == "__main__":
    main()
