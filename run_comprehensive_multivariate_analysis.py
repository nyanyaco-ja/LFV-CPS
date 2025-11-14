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
    # Instead of merging local and global data, load integrated_analysis_results.csv directly
    # as it should contain all necessary features, including derived ones like avg_ssim_peripheral.
    integrated_analysis_results_path = os.path.join(base_analysis_dir, 'integrated_analysis_results.csv')
    if not os.path.exists(integrated_analysis_results_path):
        print(f"Error: integrated_analysis_results.csv not found at {integrated_analysis_results_path}. Please run '5. Run Spatial Analysis' first.")
        return

    print(f"Loading integrated analysis results from: {integrated_analysis_results_path}")
    df_merged = pd.read_csv(integrated_analysis_results_path)

    # Ensure 'image_id' is string type for consistency if it's used for merging later or in other contexts
    if 'image_id' in df_merged.columns:
        df_merged['image_id'] = df_merged['image_id'].astype(str)

    # Ensure 'region' is categorical for statsmodels to handle it correctly
    if 'region' in df_merged.columns:
        df_merged['region'] = df_merged['region'].astype('category')

    # Remove 'total_score' column as requested by the user
    if 'total_score' in df_merged.columns:
        df_merged = df_merged.drop(columns=['total_score'])
        print("Removed 'total_score' column from df_merged as requested.")

    # Pre-calculate columns for analyses (distance_from_center and region)
    # These should already be in integrated_analysis_results.csv if '5. Run Spatial Analysis' was run.
    # If they are not present, it indicates an issue in the preceding spatial analysis step.
    if 'distance_from_center' not in df_merged.columns or 'region' not in df_merged.columns:
        print(f"Error: 'distance_from_center' or 'region' not found in {integrated_analysis_results_path}.")
        print("Please ensure that '5. Run Spatial Analysis' was executed successfully and generated these columns in the integrated_analysis_results.csv.")
        return

    print(f"DEBUG: Columns in df_merged after loading integrated_analysis_results.csv: {df_merged.columns.tolist()}")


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
    
    # Filter objective_variables_info to only include target features that are present in df_merged.columns
    initial_target_features = [ov['feature_2'] for ov in objective_variables_info]
    available_columns = df_merged.columns.tolist()
    
    filtered_objective_variables_info = []
    for ov in objective_variables_info:
        if ov['feature_2'] in available_columns:
            filtered_objective_variables_info.append(ov)
        else:
            print(f"Warning: Target feature '{ov['feature_2']}' from correlation_summary.csv not found in merged data. Skipping.")

    if not filtered_objective_variables_info:
        print("No valid target features found in merged data after filtering. Skipping comprehensive analysis.")
        return

    print(f"Identified {len(filtered_objective_variables_info)} unique strong correlations (R^2 >= 0.5) for comprehensive analysis.")
    for ov in filtered_objective_variables_info:
        print(f"  - Target: {ov['feature_2']} (correlated with {ov['feature_1']})")

    # 5. Iterate and Analyze
    unique_models = df_merged['model_id'].unique()

    for model_id in unique_models:
        print(f"\n--- Analyzing Model: {model_id} ---")
        df_model_specific = df_merged[df_merged['model_id'] == model_id].copy()
        print(f"DEBUG: Columns in df_model_specific for model {model_id}: {df_model_specific.columns.tolist()}")

        for ov in filtered_objective_variables_info:
            target_feature = ov['feature_2']
            print(f"\n  > Analyzing Target Feature: {target_feature} for Model: {model_id}")

            # The check below is now redundant due to filtering above, but kept for safety/clarity
            if target_feature not in df_model_specific.columns:
                print(f"ERROR: Target feature '{target_feature}' not found in df_model_specific columns. This should not happen after filtering. Available columns: {df_model_specific.columns.tolist()}")
                continue # Skip this target feature and move to the next

            # Create model-specific and target-specific output directory
            model_target_output_dir = os.path.join(base_analysis_dir, f"model_{model_id}", f"model_{target_feature}")
            os.makedirs(model_target_output_dir, exist_ok=True)
            print(f"    Output will be saved in: {model_target_output_dir}/")

            # Check if analysis for this target feature and model has already been performed
            # We can check for the existence of a key output file, e.g., linear_regression_details.csv
            check_file = os.path.join(model_target_output_dir, f"{target_feature}_linear_regression_details.csv")
            if os.path.exists(check_file):
                print(f"    Analysis for {target_feature} (Model {model_id}) already exists. Skipping.")
                continue # Skip to the next target feature

            # Prepare y and X for regression
            y = df_model_specific[target_feature].astype(float) # Ensure target is numeric
            
            # Columns to exclude from X (identifiers, target itself, and other specific columns)
            cols_to_exclude = [
                'id', 'condition_name', 'model_id', 'image_id', 'processing_type',
                'total_score', # General identifiers/non-features
                target_feature # The current target variable
            ]
            
            X_base = df_model_specific.drop(columns=cols_to_exclude, errors='ignore')
            
            # Filter X_base to include only numeric or categorical columns
            # statsmodels can handle categorical columns if they are of dtype 'category'
            X_base = X_base.select_dtypes(include=[np.number, 'category'])
            
            # If 'region' is in X_base and is categorical, statsmodels will handle it.
            # If it's numeric, it will be included by np.number.
            
            X_base = sm.add_constant(X_base) # Add constant for regression

            print(f"DEBUG: dtypes of y for {target_feature}:")
            print(y.dtypes)
            print(f"DEBUG: dtypes of X_base for {target_feature}:")
            print(X_base.dtypes)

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
