import argparse
import os
import pandas as pd
import statsmodels.api as sm
import numpy as np
import datetime
import glob
import sys

# Import necessary functions from other scripts
# Assuming these scripts are in the same directory or accessible via PYTHONPATH
from database import get_db_connection
from pdp_analyzer import generate_pdp_plots
from pdp_threshold_analyzer import analyze_pdp_results
from final_analyzer import _run_regression, _add_quadratic_terms, _generate_and_save_diagnostic_plots, _log_debug_info

# --- Constants: Image size (must be configured) ---
IMAGE_WIDTH = 1024
IMAGE_HEIGHT = 1024

def run_comprehensive_multivariate_analysis(base_analysis_dir, db_path, refine_p_threshold=0.05):
    """
    Runs comprehensive multivariate analysis based on strong correlations identified in correlation_summary.csv.
    """
    print(f"Starting comprehensive multivariate analysis for base directory: {base_analysis_dir}")

    # 1. Find correlation_summary.csv
    correlation_summary_path = os.path.join(base_analysis_dir, 'spatial_insight_plots', 'correlation_summary.csv')
    if not os.path.exists(correlation_summary_path):
        print(f"Error: correlation_summary.csv not found at {correlation_summary_path}. Please run '6. Visualize Spatial Insights' first.")
        return

    # 2. Load correlation_summary.csv
    df_correlations = pd.read_csv(correlation_summary_path)
    print(f"Loaded correlation summary with {len(df_correlations)} entries.")

    # 3. Load the full merged dataset (similar to final_analyzer.py)
    print(f"Connecting to database for global data: {db_path}")
    conn = get_db_connection(db_path)
    df_global = pd.read_sql_query("SELECT * FROM global_analysis", conn)
    df_global['image_id'] = df_global['image_id'].astype(str) # Ensure type consistency
    conn.close()

    # Assuming local_summary.csv is generated in the base_analysis_dir from step 2
    # We need to find the actual local_summary.csv that was used to generate the global_analysis data.
    # For now, let's assume it's in the base_analysis_dir.
    # A more robust solution might involve storing the path to local_summary.csv in the DB or a config file.
    local_summary_path = os.path.join(base_analysis_dir, 'local_summary.csv')
    if not os.path.exists(local_summary_path):
        print(f"Error: local_summary.csv not found at {local_summary_path}. Cannot merge data.")
        return

    print(f"Reading local summary data from: {local_summary_path}")
    key_dtypes = {
        'condition_name': str, 'model_id': str, 'image_id': str, 'processing_type': str
    }
    df_local_summary = pd.read_csv(local_summary_path, dtype=key_dtypes)

    print("Merging local and global data...")
    df_merged = pd.merge(df_local_summary, df_global, on=['condition_name', 'model_id', 'image_id', 'processing_type'])

    # Pre-calculate columns for analyses (distance_from_center and region)
    center_x, center_y = IMAGE_WIDTH / 2, IMAGE_HEIGHT / 2
    distances = np.sqrt((df_merged['X1_col'] - center_x)**2 + (df_merged['X1_row'] - center_y)**2)
    df_merged['distance_from_center'] = distances
    max_distance = np.sqrt((IMAGE_HEIGHT / 2)**2 + (IMAGE_WIDTH / 2)**2)
    bins = [0, max_distance * 0.33, max_distance * 0.66, max_distance]
    df_merged['region'] = pd.cut(distances, bins=bins, labels=['center', 'middle', 'outer'], include_lowest=True)


    # 4. Identify Objective Variables (target_feature)
    # Filter for strong correlations (R^2 >= 0.5)
    strong_correlations = df_correlations[df_correlations['r_squared'] >= 0.5]
    if strong_correlations.empty:
        print("No strong correlations (R^2 >= 0.5) found in correlation_summary.csv. Skipping comprehensive analysis.")
        return

    # Get unique target features (feature_2) and their corresponding feature_1 (spatial metric)
    # We need to analyze each target_feature against all other features, not just feature_1
    # The feature_1 is just what it was strongly correlated with in the spatial analysis.
    objective_variables_info = strong_correlations[['feature_1', 'feature_2']].drop_duplicates().to_dict('records')
    
    print(f"Identified {len(objective_variables_info)} unique strong correlations (R^2 >= 0.5) for comprehensive analysis.")
    for ov in objective_variables_info:
        print(f"  - Target: {ov['feature_2']} (correlated with {ov['feature_1']})")

    # 5. Iterate and Analyze
    unique_models = df_merged['model_id'].unique()

    for model_id in unique_models:
        print(f"\n--- Analyzing Model: {model_id} ---")
        df_model_specific = df_merged[df_merged['model_id'] == model_id].copy()

        for ov in objective_variables_info:
            target_feature = ov['feature_2']
            print(f"\n  > Analyzing Target Feature: {target_feature} for Model: {model_id}")

            # Create model-specific and target-specific output directory
            model_target_output_dir = os.path.join(base_analysis_dir, f"model_{model_id}", f"model_{target_feature}")
            os.makedirs(model_target_output_dir, exist_ok=True)
            print(f"    Output will be saved in: {model_target_output_dir}/")

            # Prepare y and X for regression
            y = df_model_specific[target_feature]
            
            # Columns to exclude from X (identifiers, target itself, and other specific columns)
            cols_to_exclude = [
                'id', 'condition_name', 'model_id', 'image_id', 'processing_type',
                'X1_row', 'X1_col', 'total_score', # General identifiers/non-features
                target_feature # The current target variable
            ]
            # Dynamically add 'Z_Shallow_Pct' or 'distance_from_center' if they are not the target
            if target_feature != 'Z_Shallow_Pct' and 'Z_Shallow_Pct' in df_model_specific.columns:
                cols_to_exclude.append('Z_Shallow_Pct')
            if target_feature != 'distance_from_center' and 'distance_from_center' in df_model_specific.columns:
                cols_to_exclude.append('distance_from_center')
            if target_feature != 'region' and 'region' in df_model_specific.columns:
                cols_to_exclude.append('region')

            X_base = df_model_specific.drop(columns=cols_to_exclude, errors='ignore')
            X_base = sm.add_constant(X_base) # Add constant for regression

            # --- Run Linear Regression ---
            print(f"    Running Linear Regression for {target_feature}...")
            linear_summary_df, linear_model_stats, linear_model, linear_factors_used = \
                _run_regression(y, X_base.copy(), f"{target_feature}_Linear")
            
            if linear_model is not None:
                linear_summary_df.to_csv(os.path.join(model_target_output_dir, f"{target_feature}_linear_regression_details.csv"), index=True)
                pd.DataFrame({
                    'residuals': linear_model.resid,
                    'fitted_values': linear_model.fittedvalues
                }).to_csv(os.path.join(model_target_output_dir, f'{target_feature}_linear_residuals_fitted.csv'), index=False)
                _generate_and_save_diagnostic_plots(
                    linear_model,
                    os.path.join(model_target_output_dir, f"{target_feature}_linear"),
                    linear_model_stats['r_squared'],
                    "Residuals vs Fitted",
                    linear_factors_used
                )
                _generate_and_save_diagnostic_plots(
                    linear_model,
                    os.path.join(model_target_output_dir, f"{target_feature}_linear"),
                    linear_model_stats['r_squared'],
                    "QQ",
                    linear_factors_used
                )
                print(f"    Linear Regression for {target_feature} completed. R^2: {linear_model_stats['r_squared']:.4f}")

            # --- Run Non-linear Regression (with quadratic terms) ---
            print(f"    Running Non-linear Regression (Quadratic) for {target_feature}...")
            X_nonlinear = _add_quadratic_terms(X_base.drop(columns=['const'], errors='ignore'))
            X_nonlinear = sm.add_constant(X_nonlinear) # Add constant back after adding quadratic terms
            
            nonlinear_summary_df, nonlinear_model_stats, nonlinear_model, nonlinear_factors_used = \
                _run_regression(y, X_nonlinear.copy(), f"{target_feature}_Nonlinear")

            if nonlinear_model is not None:
                nonlinear_summary_df.to_csv(os.path.join(model_target_output_dir, f"{target_feature}_nonlinear_regression_details.csv"), index=True)
                pd.DataFrame({
                    'residuals': nonlinear_model.resid,
                    'fitted_values': nonlinear_model.fittedvalues
                }).to_csv(os.path.join(model_target_output_dir, f'{target_feature}_nonlinear_residuals_fitted.csv'), index=False)
                _generate_and_save_diagnostic_plots(
                    nonlinear_model,
                    os.path.join(model_target_output_dir, f"{target_feature}_nonlinear"),
                    nonlinear_model_stats['r_squared'],
                    "Residuals vs Fitted",
                    nonlinear_factors_used
                )
                _generate_and_save_diagnostic_plots(
                    nonlinear_model,
                    os.path.join(model_target_output_dir, f"{target_feature}_nonlinear"),
                    nonlinear_model_stats['r_squared'],
                    "QQ",
                    nonlinear_factors_used
                )
                print(f"    Non-linear Regression for {target_feature} completed. R^2: {nonlinear_model_stats['r_squared']:.4f}")

                # --- Generate PDPs for the Non-linear Model ---
                print(f"    Generating PDPs for {target_feature} (Non-linear Model)...")
                generate_pdp_plots(
                    nonlinear_model,
                    X_nonlinear, # Use the X_data that was used for the nonlinear model
                    nonlinear_factors_used, # Use the factors that were actually used in the model
                    model_target_output_dir,
                    model_id,
                    plot_type=f"{target_feature}_Nonlinear",
                    save_html=False # HTML output is now optional
                )
                print(f"    PDP generation for {target_feature} completed.")

                # --- Run PDP Threshold Analysis ---
                print(f"    Running PDP Threshold Analysis for {target_feature}...")
                pdp_input_dir = os.path.join(model_target_output_dir, "pdp_plots")
                pdp_output_dir = os.path.join(model_target_output_dir, "threshold_results")
                os.makedirs(pdp_output_dir, exist_ok=True)
                analyze_pdp_results(pdp_input_dir, pdp_output_dir)
                print(f"    PDP Threshold Analysis for {target_feature} completed.")
            else:
                print(f"    Skipping PDP and Threshold Analysis for {target_feature} as non-linear model was not successfully built.")

    print("\nComprehensive multivariate analysis finished.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run comprehensive multivariate analysis based on strong correlations.")
    parser.add_argument('--base_analysis_dir', required=True, help='Path to the base analysis results directory (e.g., analysis_results_YYYYMMDD_HHMMSS).')
    parser.add_argument('--db_path', default='lfv_analysis.db', help='Path to the SQLite database file.')
    parser.add_argument('--refine_p_threshold', type=float, default=0.05, help='P-value threshold for selecting significant factors in refined models.')
    args = parser.parse_args()

    # Ensure the base_analysis_dir is an absolute path
    if not os.path.isabs(args.base_analysis_dir):
        args.base_analysis_dir = os.path.abspath(args.base_analysis_dir)

    run_comprehensive_multivariate_analysis(args.base_analysis_dir, args.db_path, args.refine_p_threshold)
