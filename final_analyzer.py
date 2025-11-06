import argparse
import pandas as pd
import statsmodels.api as sm
import numpy as np
from scipy.stats import chisquare
from database import get_db_connection

# --- Constants: Image size (must be configured) ---
IMAGE_WIDTH = 1024
IMAGE_HEIGHT = 1024

def find_significant_factors(df_merged):
    """Analysis A: Identify significant factors for Z using multiple regression."""
    print("Finding significant factors for quality degradation (Z)...")
    
    if df_merged.empty:
        print("  > Warning: Data for regression analysis is empty.")
        return None

    # Dependent variable (y) and independent variables (X)
    y = df_merged['Z_Shallow_Pct']
    # Drop identifiers and other variables not used as factors
    X = df_merged.drop(columns=[
        'id', 'condition_name', 'model_id', 'image_id', 'processing_type', 
        'Z_Shallow_Pct', 'X1_row', 'X1_col', 'region', 'distance_from_center'
    ], errors='ignore') # Use errors='ignore' as some columns might not exist yet
    X = sm.add_constant(X)
    
    # Convert data types
    X = X.astype(float)
    y = y.astype(float)

    model = sm.OLS(y, X).fit()
    
    r_squared = model.rsquared
    significant_factors = model.pvalues[model.pvalues < 0.05].to_dict()
    
    print(f"  > R-squared: {r_squared:.4f}")
    num_sig_factors = len([k for k in significant_factors if k != 'const'])
    print(f"  > Found {num_sig_factors} significant factors (p < 0.05).")
    
    return {"r_squared_Z": r_squared, "significant_factors_Z": significant_factors}

def test_spatial_bias(df_merged):
    """Analysis B: Evaluate spatial bias of X1 coordinates using Chi-squared test."""
    print("Testing for spatial bias in X1 coordinates...")
    if df_merged.empty:
        print("  > Warning: X1 data is empty, skipping spatial bias test.")
        return None

    # The 'region' column should already be calculated in main
    observed_counts = df_merged['region'].value_counts().sort_index()
    
    # Expected counts based on area ratio
    center_x, center_y = IMAGE_WIDTH / 2, IMAGE_HEIGHT / 2
    max_distance = np.sqrt(center_x**2 + center_y**2)
    total_area = np.pi * max_distance**2
    area_center = np.pi * (max_distance * 0.33)**2
    area_middle = np.pi * (max_distance * 0.66)**2 - area_center
    area_outer = total_area - (area_center + area_middle)
    
    total_points = len(df_merged)
    expected_counts = pd.Series({
        'center': total_points * (area_center / total_area),
        'middle': total_points * (area_middle / total_area),
        'outer': total_points * (area_outer / total_area)
    })

    # Chi-squared test
    chi2, p_value = chisquare(f_obs=observed_counts, f_exp=expected_counts)
    
    print(f"  > Chi-squared: {chi2:.4f}, p-value: {p_value:.4g}")
    
    return {"chi2_statistic": chi2, "p_value": p_value}

def find_spatial_bias_factors(df_merged):
    """Analysis C: Find factors causing spatial bias using multiple regression."""
    print("Finding factors for spatial bias (Distance from center)...")
    
    if df_merged.empty:
        print("  > Warning: Data for spatial bias factor analysis is empty.")
        return None

    # Dependent variable (Y) is 'distance_from_center', already calculated in main
    y = df_merged['distance_from_center']

    # Independent variables (X) are the same global factors
    X = df_merged.drop(columns=[
        'id', 'condition_name', 'model_id', 'image_id', 'processing_type', 
        'Z_Shallow_Pct', 'X1_row', 'X1_col', 'region', 'distance_from_center'
    ], errors='ignore')
    X = sm.add_constant(X)
    
    # Convert data types
    X = X.astype(float)
    y = y.astype(float)

    # Run regression analysis
    model = sm.OLS(y, X).fit()
    
    r_squared = model.rsquared
    pvalues = model.pvalues
    params = model.params
    significant_factors = pvalues[pvalues < 0.05]
    
    # Extract coefficients of significant factors
    significant_coeffs = params[significant_factors.index].to_dict()

    print(f"  > R-squared for spatial bias: {r_squared:.4f}")
    num_sig_factors = len([k for k in significant_coeffs if k != 'const'])
    print(f"  > Found {num_sig_factors} significant factors for spatial bias (p < 0.05).")
    
    return {"r_squared_spatial": r_squared, "significant_coeffs_spatial": significant_coeffs}

def main():
    parser = argparse.ArgumentParser(description="Perform final analysis on extracted LFV-CPS data.")
    parser.add_argument('--input_csv', default='local_summary.csv', help='Path to the input summary CSV file.')
    parser.add_argument('--db_path', default='lfv_analysis.db', help='Path to the SQLite database file for global data.')
    parser.add_argument('--output_csv', default='LFV_Proof_Summary.csv', help='Path for the final analysis summary CSV.')
    args = parser.parse_args()

    # --- Data Loading and Preparation ---
    print(f"Reading local summary data from: {args.input_csv}")
    key_dtypes = {
        'condition_name': str, 'model_id': str, 'image_id': str, 'processing_type': str
    }
    df_local_summary = pd.read_csv(args.input_csv, dtype=key_dtypes)

    print(f"Connecting to database for global data: {args.db_path}")
    conn = get_db_connection(args.db_path)
    df_global = pd.read_sql_query("SELECT * FROM global_analysis", conn)
    df_global['image_id'] = df_global['image_id'].astype(str) # Ensure type consistency
    conn.close()

    print("Merging local and global data...")
    df_merged = pd.merge(df_local_summary, df_global, on=['condition_name', 'model_id', 'image_id', 'processing_type'])

    # --- Pre-calculate columns for analyses ---
    # For spatial bias test (Analysis B)
    center_x, center_y = IMAGE_WIDTH / 2, IMAGE_HEIGHT / 2
    max_distance = np.sqrt(center_x**2 + center_y**2)
    distances = np.sqrt((df_merged['X1_col'] - center_x)**2 + (df_merged['X1_row'] - center_y)**2)
    bins = [0, max_distance * 0.33, max_distance * 0.66, max_distance]
    df_merged['region'] = pd.cut(distances, bins=bins, labels=['center', 'middle', 'outer'], include_lowest=True)

    # For spatial bias factor analysis (Analysis C)
    df_merged['distance_from_center'] = distances

    # --- Run All Analyses ---
    regression_results_Z = find_significant_factors(df_merged.copy()) # Pass copy to avoid side effects
    spatial_bias_results = test_spatial_bias(df_merged.copy())
    regression_results_spatial = find_spatial_bias_factors(df_merged.copy())

    # --- Aggregate and Save Results ---
    summary = {}
    if regression_results_Z:
        summary['Z_regression_r_squared'] = regression_results_Z['r_squared_Z']
        sig_factors_Z = {k: v for k, v in regression_results_Z['significant_factors_Z'].items() if k != 'const'}
        summary['Z_regression_significant_factors_count'] = len(sig_factors_Z)
        summary['Z_regression_significant_factors'] = str(sig_factors_Z)

    if spatial_bias_results:
        summary['spatial_bias_chi2'] = spatial_bias_results['chi2_statistic']
        summary['spatial_bias_p_value'] = spatial_bias_results['p_value']

    if regression_results_spatial:
        summary['spatial_regression_r_squared'] = regression_results_spatial['r_squared_spatial']
        sig_coeffs_spatial = {k: v for k, v in regression_results_spatial['significant_coeffs_spatial'].items() if k != 'const'}
        summary['spatial_regression_significant_factors_count'] = len(sig_coeffs_spatial)
        summary['spatial_regression_coefficients'] = str(sig_coeffs_spatial)

    if not summary:
        print("Analysis produced no results.")
        return

    df_summary = pd.DataFrame([summary])
    df_summary.to_csv(args.output_csv, index=False)
    print(f"\nAnalysis summary saved to: {args.output_csv}")

if __name__ == "__main__":
    main()
