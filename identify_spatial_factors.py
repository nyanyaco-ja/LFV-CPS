import pandas as pd
import numpy as np
import sqlite3
import argparse
from pathlib import Path
from scipy.stats import ttest_ind, ks_2samp
import matplotlib.pyplot as plt
import seaborn as sns

# --- Configuration ---
# The quantile to use for splitting the groups. 0.3 means top 30% and bottom 30%.
GROUP_QUANTILE = 0.3

# Factors to analyze from the global_analysis table.
FACTORS_TO_ANALYZE = [
    'ssim', 'ms_ssim', 'psnr', 'lpips', 'sharpness', 'sharpness_diff_pct',
    'contrast', 'contrast_diff_pct', 'entropy', 'noise', 'edge_density',
    'edge_diff_pct', 'artifact_block', 'artifact_ringing', 'artifact_total',
    'delta_e', 'high_freq_ratio', 'texture_complexity', 'local_quality_mean',
    'local_quality_std', 'local_quality_min', 'histogram_corr', 'lab_L_mean'
]

# Significance level for p-value
P_VALUE_THRESHOLD = 0.05

def identify_factors(summary_csv_path, db_path, output_dir):
    """
    Identifies significant factors that determine the spatial tendency of failures.
    """
    output_path = Path(output_dir)
    plot_dir = output_path / "factor_analysis_plots"
    plot_dir.mkdir(parents=True, exist_ok=True)

    # 1. Group images based on spatial tendency
    try:
        df_tendency = pd.read_csv(summary_csv_path)
    except FileNotFoundError:
        print(f"Error: Summary file not found at {summary_csv_path}")
        return

    if df_tendency.empty:
        print("Tendency summary CSV is empty. Cannot perform factor analysis.")
        return

    # Define thresholds for central and peripheral groups
    central_threshold = df_tendency['avg_distance_from_center'].quantile(GROUP_QUANTILE)
    peripheral_threshold = df_tendency['avg_distance_from_center'].quantile(1 - GROUP_QUANTILE)

    central_group_df = df_tendency[df_tendency['avg_distance_from_center'] <= central_threshold]
    peripheral_group_df = df_tendency[df_tendency['avg_distance_from_center'] >= peripheral_threshold]

    print(f"Group Division (Quantile = {GROUP_QUANTILE}):")
    print(f"  - Central Group: {len(central_group_df)} images (avg_dist <= {central_threshold:.2f})")
    print(f"  - Peripheral Group: {len(peripheral_group_df)} images (avg_dist >= {peripheral_threshold:.2f})")

    # 2. Retrieve factor data from the database
    conn = sqlite3.connect(db_path)
    
    def get_factor_data(group_df):
        # Create a list of tuples (model_id, processing_type) for the WHERE clause
        identifiers = list(group_df[['model_id', 'processing_type']].itertuples(index=False, name=None))
        
        print(f"DEBUG: get_factor_data - Input group_df:\n{group_df}")
        print(f"DEBUG: get_factor_data - Identifiers: {identifiers}")

        if not identifiers:
            print("DEBUG: get_factor_data - No identifiers found, returning empty DataFrame.")
            return pd.DataFrame()
        
        # Constructing the query with multiple OR conditions
        # This is not the most efficient for very large identifier lists, but fine for this scale.
        where_clauses = " OR ".join(["(model_id = ? AND processing_type = ?)" for _ in identifiers])
        query = f"SELECT {', '.join(FACTORS_TO_ANALYZE)} FROM global_analysis WHERE {where_clauses}"
        
        # Flatten the list of tuples for query parameters
        params = [item for tpl in identifiers for item in tpl]
        
        print(f"DEBUG: get_factor_data - Constructed Query: {query}")
        print(f"DEBUG: get_factor_data - Query Parameters: {params}")
        
        result_df = pd.read_sql_query(query, conn, params=params)
        print(f"DEBUG: get_factor_data - Query Result (first 5 rows):\n{result_df.head()}")
        return result_df

    central_factors = get_factor_data(central_group_df)
    peripheral_factors = get_factor_data(peripheral_group_df)
    conn.close()

    if central_factors.empty or peripheral_factors.empty:
        print("Could not retrieve factor data for one or both groups. Aborting.")
        return

    # 3. Perform statistical tests for each factor
    analysis_results = []
    print("\n--- Performing Statistical Tests (t-test & KS-test) ---")
    for factor in FACTORS_TO_ANALYZE:
        group_c = central_factors[factor].dropna()
        group_p = peripheral_factors[factor].dropna()

        if len(group_c) < 2 or len(group_p) < 2:
            continue

        # T-test for mean difference
        t_stat, t_pvalue = ttest_ind(group_c, group_p, equal_var=False) # Welch's t-test

        # KS-test for distribution difference
        ks_stat, ks_pvalue = ks_2samp(group_c, group_p)

        analysis_results.append({
            'factor': factor,
            't_statistic': t_stat,
            't_pvalue': t_pvalue,
            'ks_statistic': ks_stat,
            'ks_pvalue': ks_pvalue,
            'mean_central': group_c.mean(),
            'mean_peripheral': group_p.mean()
        })

    df_results = pd.DataFrame(analysis_results)
    df_results['significant_t'] = df_results['t_pvalue'] < P_VALUE_THRESHOLD
    df_results['significant_ks'] = df_results['ks_pvalue'] < P_VALUE_THRESHOLD
    df_results = df_results.sort_values(by='t_pvalue', ascending=True)

    # 4. Save and print results
    output_csv_path = output_path / 'spatial_factor_analysis.csv'
    df_results.to_csv(output_csv_path, index=False)

    print("\n--- Factor Analysis Results ---")
    print(df_results.to_string())
    print(f"\nAnalysis results saved to: {output_csv_path}")

    # 5. Visualize significant factors
    significant_factors = df_results[df_results['significant_t'] | df_results['significant_ks']]
    print(f"\nFound {len(significant_factors)} significant factors. Generating plots...")

    # Combine data for plotting
    central_factors['group'] = 'Central-Leaning'
    peripheral_factors['group'] = 'Peripheral-Leaning'
    combined_factors = pd.concat([central_factors, peripheral_factors])

    for factor in significant_factors['factor']:
        plt.figure(figsize=(10, 6))
        sns.boxplot(data=combined_factors, x='group', y=factor)
        plt.title(f'Distribution of "{factor}"\n(t-pvalue: {df_results[df_results["factor"]==factor]["t_pvalue"].iloc[0]:.2g}, ks-pvalue: {df_results[df_results["factor"]==factor]["ks_pvalue"].iloc[0]:.2g})')
        plt.tight_layout()
        
        plot_path = plot_dir / f"factor_dist_{factor}.png"
        plt.savefig(plot_path)
        plt.close()
        print(f"  - Saved plot: {plot_path}")


def main():
    parser = argparse.ArgumentParser(description="Identify factors determining spatial failure tendency.")
    parser.add_argument('--summary_csv_path', required=True, help='Path to the spatial_tendency_summary.csv file.')
    parser.add_argument('--db_path', default='lfv_analysis.db', help='Path to the SQLite database file.')
    parser.add_argument('--output_dir', required=True, help='Directory to save the analysis results and plots.')
    args = parser.parse_args()

    identify_factors(args.summary_csv_path, args.db_path, args.output_dir)

if __name__ == "__main__":
    main()
