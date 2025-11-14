import argparse
import os
import datetime
import pandas as pd
import statsmodels.api as sm
import numpy as np
from scipy.stats import chisquare
from database import get_db_connection
from pdp_analyzer import generate_pdp_plots

# --- Constants: Image size (must be configured) ---
IMAGE_WIDTH = 1024
IMAGE_HEIGHT = 1024

def _generate_and_save_diagnostic_plots(model, prefix_path, r_squared, plot_type, factors_used=None, refine_p_threshold=None):
    """Generates and saves QQ plot and Residuals vs Fitted plot."""
    if model is None:
        return

    # Make sure matplotlib is imported
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 6)) # Slightly larger figure for bottom title/factors

    if plot_type == "QQ":
        sm.qqplot(model.resid, line='s', ax=ax)
        main_title = f'{os.path.basename(prefix_path)} QQ Plot'
    elif plot_type == "Residuals vs Fitted":
        ax.scatter(model.fittedvalues, model.resid)
        ax.axhline(y=0, color='r', linestyle='--')
        ax.set_xlabel('Fitted values')
        ax.set_ylabel('Residuals')
        main_title = f'{os.path.basename(prefix_path)} Residuals vs Fitted'
    else:
        main_title = f'{os.path.basename(prefix_path)} Plot'

    # R^2 value in the title
    r_squared_text = f'R^2: {r_squared:.4f}'

    # Combine title and R^2
    full_title = f'{main_title} ({r_squared_text})'

    # Add factors used as a subtitle/annotation
    factors_text = ""
    if factors_used:
        factors_text = "Factors: " + ", ".join(factors_used)
        # Truncate if too long for title, or put in separate annotation
        if len(factors_text) > 100: # Arbitrary limit
            factors_text = "Factors: " + ", ".join(factors_used[:5]) + f", ... ({len(factors_used)} total)"

    # Place title at the bottom using fig.suptitle
    if refine_p_threshold is not None:
        full_title += f'\nRefinement P-threshold: {refine_p_threshold}'
    fig.suptitle(f'{full_title}\n{factors_text}', y=0.03, va='bottom', ha='center', fontsize=10) # Changed y from 0.01 to 0.03
    
    plt.tight_layout(rect=[0, 0.08, 1, 1]) # Changed bottom rect from 0.05 to 0.08 # Adjust layout to make space for suptitle
    plt.savefig(f'{prefix_path}_{plot_type.lower().replace(" ", "_")}.png') # Save with specific plot type in filename
    plt.close()

def _run_regression(y, X, model_name="Linear"):
    """Helper function to run OLS regression and return formatted results."""
    if X.empty or y.empty:
        print(f"  > Warning: Data for {model_name} regression is empty.")
        return None, None, None, None # Consistently return 4 Nones

    # sklearnの警告を避けるため、整数型を浮動小数点数型に変換
    for col in X.select_dtypes(include='integer').columns:
        X[col] = X[col].astype(float)

    # Drop columns with all NaN values from X before regression
    X = X.dropna(axis=1, how='all')
    # Drop rows with NaN values from X or y
    combined = pd.concat([y, X], axis=1).dropna()
    if combined.empty:
        print(f"  > Warning: Data for {model_name} regression is empty after dropping NaNs.")
        return None, None, None, None # Consistently return 4 Nones

    y = combined.iloc[:, 0].astype(float) # Ensure y is float before regression
    X = combined.iloc[:, 1:]

    y = y.astype(float) # Ensure y is float before regression

    # Convert categorical columns in X to dummy variables (one-hot encode)
    # statsmodels.OLS expects numerical data.
    # pd.get_dummies will convert 'category' dtype columns into numerical columns.
    X = pd.get_dummies(X, drop_first=True) # drop_first=True to avoid multicollinearity

    if X.shape[1] == 0: # No independent variables left after get_dummies
        print(f"  > Warning: No independent variables left for {model_name} regression after one-hot encoding.")
        return None, None, None, None

    print(f"DEBUG (in _run_regression): Final dtypes of y for {model_name}:")
    print(y.dtypes)
    print(f"DEBUG (in _run_regression): Final dtypes of X for {model_name}:")
    print(X.dtypes)
    print(f"DEBUG (in _run_regression): NaNs in y for {model_name}: {y.isnull().any()}")
    print(f"DEBUG (in _run_regression): NaNs in X for {model_name}: {X.isnull().any().any()}")

    try:
        model = sm.OLS(y, X).fit()
    except Exception as e:
        print(f"  > Error running {model_name} regression: {e}")
        return None, None, None, None # Consistently return 4 Nones

    summary_df = model.summary2().tables[1]
    # model_stats_df = model.summary2().tables[0] # Not directly used here, but model object has r_squared

    # Rename columns for clarity
    summary_df = summary_df.rename(columns={'Coef.': 'Coefficient', 'Std.Err.': 'Std_Error', 't': 't_value', 'P>|t|': 'p_value'})
    
    # Extract R-squared and Adjusted R-squared from model object
    r_squared = model.rsquared
    adj_r_squared = model.rsquared_adj

    return summary_df, {'r_squared': r_squared, 'adj_r_squared': adj_r_squared}, model, X.columns.tolist()

def _add_quadratic_terms(X_df):
    """Add quadratic terms for all numeric columns in X_df."""
    X_quad = X_df.copy()
    for col in X_df.select_dtypes(include=np.number).columns:
        X_quad[f'{col}_sq'] = X_quad[col]**2
    return X_quad

def _log_debug_info(message, output_dir, filename="debug_log.txt"):
    """Writes a debug message to a specified log file within the output directory."""
    # Ensure output_dir is an absolute path
    if not os.path.isabs(output_dir):
        output_dir = os.path.abspath(output_dir)

    # Construct the full path for the debug log file
    log_dir = os.path.join(output_dir, "debug_logs")
    os.makedirs(log_dir, exist_ok=True) # Create debug_logs directory if it doesn't exist
    file_path = os.path.join(log_dir, filename)

    with open(file_path, "a") as f:
        f.write(f"{datetime.datetime.now()}: {message}\n")

def find_significant_factors(df_merged, refine_p_threshold=0.05, output_dir=None):
    """Analysis A: Identify significant factors for Z using multiple regression (Linear and Non-linear)."""
    print("Finding significant factors for quality degradation (Z)...")
    
    if df_merged.empty:
        print("  > Warning: Data for Z regression analysis is empty.")
        return None

    X_base = df_merged.drop(columns=[
        'id', 'condition_name', 'model_id', 'image_id', 'processing_type',
        'original_path', 'upscaled_path', 'original_format', 'upscaled_format', # Exclude path and format strings
        'original_width', 'original_height', 'upscaled_width', 'upscaled_height', # Exclude resolution features
        'Z_Shallow_Pct', 'X1_row', 'X1_col', 'region', 'distance_from_center',
        'total_score' # total_scoreを除外
    ], errors='ignore')
    X_base = sm.add_constant(X_base)

    # Dependent variable for Z-law analysis
    y = df_merged['Z_Shallow_Pct']

    # --- Linear Model ---
    print("  > Running Linear Regression for Z...")
    linear_summary_df, linear_model_stats, linear_model_Z, linear_factors_used = _run_regression(y, X_base.copy(), "Z_Linear")

    # --- Non-linear Model (with quadratic terms) ---
    print("  > Running Non-linear Regression (Quadratic) for Z...")
    X_nonlinear = _add_quadratic_terms(X_base.drop(columns=['const'], errors='ignore'))
    X_nonlinear = sm.add_constant(X_nonlinear) # Add constant back after adding quadratic terms
    nonlinear_summary_df, nonlinear_model_stats, nonlinear_model_Z, nonlinear_factors_used = _run_regression(y, X_nonlinear.copy(), "Z_Nonlinear")

    if nonlinear_summary_df is not None:
        current_refine_p_threshold = refine_p_threshold # Use the passed threshold initially

        # Identify significant factors (p_value < current_refine_p_threshold)
        _log_debug_info(f"  > Debug (Nonlinear): nonlinear_summary_df before filtering:\n{nonlinear_summary_df}", output_dir)
        _log_debug_info(f"  > Debug (Nonlinear): current_refine_p_threshold: {current_refine_p_threshold}", output_dir)
        filtered_summary = nonlinear_summary_df[nonlinear_summary_df.index != 'const']
        _log_debug_info(f"  > Debug (Nonlinear): filtered_summary (excluding const):\n{filtered_summary}", output_dir)
        non_const_significant_factors = filtered_summary[filtered_summary['p_value'] < current_refine_p_threshold].index.tolist()
        _log_debug_info(f"  > Debug (Nonlinear): non_const_significant_factors (p < {current_refine_p_threshold}): {non_const_significant_factors}", output_dir)
        
        # Always include 'const' if it was part of the original model and is significant or desired
        final_significant_factors = []
        if 'const' in X_nonlinear.columns:
            if 'const' in nonlinear_summary_df.index and nonlinear_summary_df.loc['const', 'p_value'] < 0.05:
                final_significant_factors.append('const')
            elif 'const' not in nonlinear_summary_df.index:
                final_significant_factors.append('const')
        
        final_significant_factors.extend(non_const_significant_factors)
        _log_debug_info(f"  > Debug (Nonlinear): final_significant_factors after extend: {final_significant_factors}", output_dir)
        _log_debug_info(f"  > Debug (Nonlinear): len(final_significant_factors): {len(final_significant_factors)}", output_dir)

        # Retry logic: If not enough factors, try with a higher p-value threshold
        if len(final_significant_factors) <= 1: # Not enough factors with current threshold
            _log_debug_info(f"  > Warning: Not enough significant factors found with p-value < {current_refine_p_threshold}. Retrying with p-value < 0.10.", output_dir)
            print(f"  > Warning: Not enough significant factors found with p-value < {current_refine_p_threshold}. Retrying with p-value < 0.10.") # Keep original print for user visibility
            fallback_threshold = 0.10
            non_const_significant_factors = nonlinear_summary_df[nonlinear_summary_df.index != 'const'][nonlinear_summary_df['p_value'] < fallback_threshold].index.tolist()
            
            final_significant_factors = [] # Re-initialize for fallback
            if 'const' in X_nonlinear.columns:
                if 'const' in nonlinear_summary_df.index and nonlinear_summary_df.loc['const', 'p_value'] < 0.05:
                    final_significant_factors.append('const')
                elif 'const' not in nonlinear_summary_df.index:
                    final_significant_factors.append('const')
            final_significant_factors.extend(non_const_significant_factors)

            _log_debug_info(f"  > Debug (Nonlinear Retry): non_const_significant_factors (p < {fallback_threshold}): {non_const_significant_factors}", output_dir)
            _log_debug_info(f"  > Debug (Nonlinear Retry): final_significant_factors after re-init and extend: {final_significant_factors}", output_dir)
            _log_debug_info(f"  > Debug (Nonlinear Retry): len(final_significant_factors): {len(final_significant_factors)}", output_dir)
            if len(final_significant_factors) > 1:
                current_refine_p_threshold = fallback_threshold # Update threshold to reflect actual usage
            else:
                _log_debug_info("  > Still not enough significant factors found even with p-value < 0.10. Refined model will not be built.", output_dir)
                print("  > Still not enough significant factors found even with p-value < 0.10. Refined model will not be built.") # Keep original print for user visibility
                # refined_nonlinear_factors_used will remain None, and no model will be built.

# For Z-law, we don't have a separate 'refined' model, but we can still use the selected factors
# For now, we just return the original nonlinear model and its factors
# The 'refined' concept is more for spatial bias where we rebuild the model

    return {
        'linear_summary': linear_summary_df, 'linear_stats': linear_model_stats, 'linear_model': linear_model_Z, 'linear_factors_used': linear_factors_used,
        'nonlinear_summary': nonlinear_summary_df, 'nonlinear_stats': nonlinear_model_stats, 'nonlinear_model': nonlinear_model_Z, 'nonlinear_factors_used': nonlinear_factors_used,
        'actual_refine_p_threshold': current_refine_p_threshold, # Return the actual threshold used for plotting
        'X_nonlinear_data': X_nonlinear
    }

def test_spatial_bias(df_merged, image_width, image_height):
    """Analysis B: Evaluate spatial bias of X1 coordinates using Chi-squared test."""
    print("Testing for spatial bias in X1 coordinates...")
    if df_merged.empty:
        print("  > Warning: X1 data is empty, skipping spatial bias test.")
        return None

    # The 'region' column should already be calculated in main
    observed_counts = df_merged['region'].value_counts().sort_index()
    
    # Expected counts based on area ratio
    center_x, center_y = image_width / 2, image_height / 2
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
    # Ensure observed_counts and expected_counts have the same index and are non-negative
    # Handle cases where a region might have 0 observed counts but non-zero expected
    combined_index = observed_counts.index.union(expected_counts.index)
    f_obs = observed_counts.reindex(combined_index, fill_value=0)
    f_exp = expected_counts.reindex(combined_index, fill_value=0)

    # Filter out categories where expected count is zero to avoid division by zero in chi-square
    valid_indices = f_exp > 0
    f_obs = f_obs[valid_indices]
    f_exp = f_exp[valid_indices]

    if f_obs.empty or f_exp.empty or len(f_obs) < 2: # Chi-square needs at least 2 categories
        print("  > Warning: Not enough valid data for Chi-squared test after filtering.")
        return None

    chi2, p_value = chisquare(f_obs=f_obs, f_exp=f_exp)
    
    print(f"  > Chi-squared: {chi2:.4f}, p-value: {p_value:.4g}")
    
    return {"chi2_statistic": chi2, "p_value": p_value, "observed": observed_counts.to_dict(), "expected": expected_counts.to_dict()}

def find_spatial_bias_factors(df_merged, refine_p_threshold=0.05, output_dir=None):
    """Analysis C: Find factors causing spatial bias using multiple regression (Linear and Non-linear)."""
    print("Finding factors for spatial bias (Distance from center)...")
    
    if df_merged.empty:
        print("  > Warning: Data for spatial bias factor analysis is empty.")
        return None

    y = df_merged['distance_from_center']
    X_base = df_merged.drop(columns=[
        'id', 'condition_name', 'model_id', 'image_id', 'processing_type', 
        'original_path', 'upscaled_path', 'original_format', 'upscaled_format', # Exclude path and format strings
        'original_width', 'original_height', 'upscaled_width', 'upscaled_height', # Exclude resolution features
        'Z_Shallow_Pct', 'X1_row', 'X1_col', 'region', 'distance_from_center',
        'total_score' # total_scoreを除外
    ], errors='ignore')
    X_base = sm.add_constant(X_base)

    # --- Linear Model ---
    print("  > Running Linear Regression for Spatial Bias...")
    linear_summary_df, linear_model_stats, linear_model_spatial, linear_factors_used = _run_regression(y, X_base.copy(), "Spatial_Linear")
    _log_debug_info(f"  > Debug (Linear): linear_summary_df is None: {linear_summary_df is None}", output_dir)

    # --- Non-linear Model (with quadratic terms) ---
    print("  > Running Non-linear Regression (Quadratic) for Spatial Bias...")
    X_nonlinear = _add_quadratic_terms(X_base.drop(columns=['const'], errors='ignore'))
    X_nonlinear = sm.add_constant(X_nonlinear) # Add constant back after adding quadratic terms
    nonlinear_summary_df, nonlinear_model_stats, nonlinear_model_spatial, nonlinear_factors_used = _run_regression(y, X_nonlinear.copy(), "Spatial_Nonlinear")

    if nonlinear_summary_df is not None:
        os.makedirs(os.path.join(output_dir, "debug_logs"), exist_ok=True) # Create debug_logs directory
        nonlinear_summary_df.to_csv(os.path.join(output_dir, "debug_logs", "spatial_nonlinear_summary_debug.csv"), index=True)

    # --- NEW SECTION: Rebuild model with significant factors from the initial linear model ---
    refined_linear_summary_df = None
    refined_linear_model_stats = None
    refined_linear_model_spatial = None
    refined_linear_factors_used = None
    X_linear_selected = None

    if linear_summary_df is not None:
        # Identify significant factors (p_value < 0.05) for the linear model
        filtered_summary_linear = linear_summary_df[linear_summary_df.index != 'const']
        non_const_significant_factors_linear = filtered_summary_linear[filtered_summary_linear['p_value'] < 0.05].index.tolist()
        
        final_significant_factors_linear = []
        if 'const' in X_base.columns:
            final_significant_factors_linear.append('const') # Always include const
        final_significant_factors_linear.extend(non_const_significant_factors_linear)

        if len(final_significant_factors_linear) > 1: # Need at least 'const' and one other factor
            factors_to_use_linear = [f for f in final_significant_factors_linear if f in X_base.columns]
            if len(factors_to_use_linear) > 1:
                X_linear_selected = X_base[factors_to_use_linear].copy()
            else:
                print("  > Not enough valid significant factors to rebuild a refined Spatial Linear Model after column check.")
        else:
            print("  > Not enough significant factors to rebuild a refined Spatial Linear Model.")
    
        if X_linear_selected is not None:
            refined_linear_summary_df, refined_linear_model_stats, refined_linear_model_spatial, refined_linear_factors_used = \
                _run_regression(y, X_linear_selected, "Spatial_Linear_Refined")

        # --- NEW SECTION: Rebuild model with significant factors from the initial nonlinear model ---
        refined_nonlinear_summary_df = None
        refined_nonlinear_model_stats = None
        refined_nonlinear_model_spatial = None
        refined_nonlinear_factors_used = None # Initialize for refined model
        X_nonlinear_selected = None # Initialize X_nonlinear_selected here to resolve Pylance error

        final_significant_factors = [] # Initialize to prevent NameError
        current_refine_p_threshold = refine_p_threshold # Initialize to prevent NameError

        # Identify significant factors (p_value < current_refine_p_threshold)
        _log_debug_info(f"  > Debug (Nonlinear): nonlinear_summary_df before filtering:\n{nonlinear_summary_df}", output_dir)
        _log_debug_info(f"  > Debug (Nonlinear): current_refine_p_threshold: {current_refine_p_threshold}", output_dir)
        filtered_summary = nonlinear_summary_df[nonlinear_summary_df.index != 'const']
        _log_debug_info(f"  > Debug (Nonlinear): filtered_summary (excluding const):\n{filtered_summary}", output_dir)
        non_const_significant_factors = filtered_summary[filtered_summary['p_value'] < current_refine_p_threshold].index.tolist()
        _log_debug_info(f"  > Debug (Nonlinear): non_const_significant_factors (p < {current_refine_p_threshold}): {non_const_significant_factors}", output_dir)
        
        # Always include 'const' if it was part of the original model and is significant or desired
        final_significant_factors = []
        if 'const' in X_nonlinear.columns:
            if 'const' in nonlinear_summary_df.index and nonlinear_summary_df.loc['const', 'p_value'] < 0.05:
                final_significant_factors.append('const')
            elif 'const' not in nonlinear_summary_df.index:
                final_significant_factors.append('const')
        
        final_significant_factors.extend(non_const_significant_factors)
        _log_debug_info(f"  > Debug (Nonlinear): final_significant_factors after extend: {final_significant_factors}", output_dir)
        _log_debug_info(f"  > Debug (Nonlinear): len(final_significant_factors): {len(final_significant_factors)}", output_dir)
        # Retry logic: If not enough factors, try with a higher p-value threshold
        if len(final_significant_factors) <= 1: # Need at least 'const' and one other factor
            print(f"  > Warning: Not enough significant factors found with p-value < {current_refine_p_threshold}. Retrying with p-value < 0.10.")
            fallback_threshold = 0.10
            non_const_significant_factors = nonlinear_summary_df[nonlinear_summary_df.index != 'const'][nonlinear_summary_df['p_value'] < fallback_threshold].index.tolist()
            
            final_significant_factors = [] # Re-initialize for fallback
            if 'const' in X_nonlinear.columns:
                if 'const' in nonlinear_summary_df.index and nonlinear_summary_df.loc['const', 'p_value'] < 0.05:
                    final_significant_factors.append('const')
                elif 'const' not in nonlinear_summary_df.index:
                    final_significant_factors.append('const')
            final_significant_factors.extend(non_const_significant_factors)

            _log_debug_info(f"  > Debug (Nonlinear Retry): non_const_significant_factors (p < {fallback_threshold}): {non_const_significant_factors}", output_dir)
            _log_debug_info(f"  > Debug (Nonlinear Retry): final_significant_factors after re-init and extend: {final_significant_factors}", output_dir)
            _log_debug_info(f"  > Debug (Nonlinear Retry): len(final_significant_factors): {len(final_significant_factors)}", output_dir)
            if len(final_significant_factors) > 1:
                current_refine_p_threshold = fallback_threshold # Update threshold to reflect actual usage
            else:
                _log_debug_info("  > Still not enough significant factors found even with p-value < 0.10. Refined model will not be built.", output_dir)
                print("  > Still not enough significant factors found even with p-value < 0.10. Refined model will not be built.") # Keep original print for user visibility
                # refined_nonlinear_factors_used will remain None, and no model will be built.

        if len(final_significant_factors) > 1: # Need at least 'const' and one other factor
            if refined_nonlinear_factors_used:
                print(f"  > Rebuilding Spatial Nonlinear Model with {len(refined_nonlinear_factors_used)} significant factors: {refined_nonlinear_factors_used}")
            # Ensure all selected factors are actually in X_nonlinear.columns
            factors_to_use = [f for f in final_significant_factors if f in X_nonlinear.columns]
            if len(factors_to_use) > 1:
                X_nonlinear_selected = X_nonlinear[factors_to_use].copy()
            else:
                print("  > Not enough valid significant factors to rebuild a refined Spatial Nonlinear Model after column check.")
        else:
            print("  > Not enough significant factors to rebuild a refined Spatial Nonlinear Model.")
        
        # Only run regression if X_nonlinear_selected was successfully created
        if X_nonlinear_selected is not None:
            refined_nonlinear_summary_df, refined_nonlinear_model_stats, refined_nonlinear_model_spatial, refined_nonlinear_factors_used = \
                _run_regression(y, X_nonlinear_selected, "Spatial_Nonlinear_Refined")

        # Update refine_p_threshold to reflect the one actually used for successful refinement
        # This is passed to the plot function later
        if refined_nonlinear_model_spatial is not None:
            refine_p_threshold = current_refine_p_threshold # Pass the actual threshold used for plotting
        else:
            refine_p_threshold = None # No refined model, so no threshold to report

        return {
            'linear_summary': linear_summary_df, 'linear_stats': linear_model_stats, 'linear_model': linear_model_spatial, 'linear_factors_used': linear_factors_used,
        'refined_linear_summary': refined_linear_summary_df, 'refined_linear_stats': refined_linear_model_stats, 'refined_linear_model': refined_linear_model_spatial, 'refined_linear_factors_used': refined_linear_factors_used,
            'nonlinear_summary': nonlinear_summary_df, 'nonlinear_stats': nonlinear_model_stats, 'nonlinear_model': nonlinear_model_spatial, 'nonlinear_factors_used': nonlinear_factors_used,
            'refined_nonlinear_summary': refined_nonlinear_summary_df, 'refined_nonlinear_stats': refined_nonlinear_model_stats, 'refined_nonlinear_model': refined_nonlinear_model_spatial, 'refined_nonlinear_factors_used': refined_nonlinear_factors_used,
            'actual_refine_p_threshold': refine_p_threshold # Return the actual threshold used for plotting
}

def analyze_spatial_data(df_merged, image_width, image_height, refine_p_threshold=0.05, output_dir=None):
    """Wrapper function to perform all spatial analysis."""
    print("Performing spatial analysis...")
    
    # Calculate distance from center and region for X1 coordinates
    df_merged['distance_from_center'] = np.sqrt(
        (df_merged['X1_row'] - image_height / 2)**2 +
        (df_merged['X1_col'] - image_width / 2)**2
    )
    
    # Define regions based on distance from center
    max_distance = np.sqrt((image_height / 2)**2 + (image_width / 2)**2)
    df_merged['region'] = pd.cut(df_merged['distance_from_center'],
                                bins=[0, max_distance * 0.33, max_distance * 0.66, max_distance],
                                labels=['center', 'middle', 'outer'],
                                include_lowest=True)

    # Analysis B: Test spatial bias
    spatial_bias_test_results = test_spatial_bias(df_merged.copy(), image_width, image_height)

    # Analysis C: Find factors for spatial bias
    spatial_bias_factors_results = find_spatial_bias_factors(df_merged.copy(), refine_p_threshold=refine_p_threshold, output_dir=output_dir)

    return {
        "spatial_bias_test": spatial_bias_test_results,
        "linear_summary_df": spatial_bias_factors_results['linear_summary'],
        "linear_model_stats": spatial_bias_factors_results['linear_stats'],
        "linear_model_spatial": spatial_bias_factors_results['linear_model'],
        "linear_factors_used": spatial_bias_factors_results['linear_factors_used'],
        "refined_linear_summary_df": spatial_bias_factors_results['refined_linear_summary'],
        "refined_linear_model_stats": spatial_bias_factors_results['refined_linear_stats'],
        "refined_linear_model_spatial": spatial_bias_factors_results['refined_linear_model'],
        "refined_linear_factors_used": spatial_bias_factors_results['refined_linear_factors_used'],
        "nonlinear_summary_df": spatial_bias_factors_results['nonlinear_summary'],
        "nonlinear_model_stats": spatial_bias_factors_results['nonlinear_stats'],
        "nonlinear_model_spatial": spatial_bias_factors_results['nonlinear_model'],
        "nonlinear_factors_used": spatial_bias_factors_results['nonlinear_factors_used'],
        "refined_nonlinear_summary_df": spatial_bias_factors_results['refined_nonlinear_summary'],
        "refined_nonlinear_model_stats": spatial_bias_factors_results['refined_nonlinear_stats'],
        "refined_nonlinear_model_spatial": spatial_bias_factors_results['refined_nonlinear_model'],
        "refined_nonlinear_factors_used": spatial_bias_factors_results['refined_nonlinear_factors_used'],
        "actual_refine_p_threshold": spatial_bias_factors_results['actual_refine_p_threshold'],
    }

def main():
    parser = argparse.ArgumentParser(description="Perform final analysis on extracted LFV-CPS data.")
    parser.add_argument('--input_csv', default='local_summary.csv', help='Path to the input summary CSV file.')
    parser.add_argument('--db_path', default='lfv_analysis.db', help='Path to the SQLite database file for global data.')
    parser.add_argument('--output_csv', default='LFV_Proof_Summary.csv', help='Path for the final analysis summary CSV.')
    parser.add_argument('--output_dir', required=True, help='Output directory for all generated files.')
    parser.add_argument('--refine_p_threshold', type=float, default=0.05, help='P-value threshold for selecting significant factors in refined models.')
    args = parser.parse_args()

    output_dir = args.output_dir
    refine_p_threshold = args.refine_p_threshold
    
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

    # --- Debugging: Check data before merge ---
    print("\n--- DEBUG: Before Merge ---")
    print("\n[df_local_summary Info]")
    df_local_summary.info(verbose=True)
    print("\n[df_local_summary Head for Merge Keys]")
    print(df_local_summary[['condition_name', 'model_id', 'image_id', 'processing_type']].head().to_string())

    print("\n[df_global Info]")
    df_global.info(verbose=True)
    print("\n[df_global Head for Merge Keys]")
    print(df_global[['condition_name', 'model_id', 'image_id', 'processing_type']].head().to_string())
    print("\n--- END DEBUG: Before Merge ---\n")

    print("Merging local and global data...")
    df_merged = pd.merge(df_local_summary, df_global, on=['condition_name', 'model_id', 'image_id', 'processing_type'])

    # --- Dynamically determine image dimensions ---
    if 'original_width' not in df_merged.columns or 'original_height' not in df_merged.columns:
        print("Warning: 'original_width' or 'original_height' not found. Falling back to hardcoded 1024x1024.")
        image_width = 1024
        image_height = 1024
    else:
        # Assume all images have the same resolution and use the first one.
        image_width = df_merged['original_width'].iloc[0]
        image_height = df_merged['original_height'].iloc[0]
        if not (df_merged['original_width'] == image_width).all() or not (df_merged['original_height'] == image_height).all():
            print("Warning: Images have mixed resolutions. Spatial analysis might be inaccurate.")

    # Calculate distance from center and region for X1 coordinates
    df_merged['distance_from_center'] = np.sqrt(
        (df_merged['X1_row'] - image_height / 2)**2 +
        (df_merged['X1_col'] - image_width / 2)**2
    )
    
    # Define regions based on distance from center
    max_distance = np.sqrt((image_height / 2)**2 + (image_width / 2)**2)
    df_merged['region'] = pd.cut(df_merged['distance_from_center'],
                                bins=[0, max_distance * 0.33, max_distance * 0.66, max_distance],
                                labels=['center', 'middle', 'outer'],
                                include_lowest=True)

    # Save the df_merged with calculated spatial features to integrated_analysis_results.csv
    # This file is used by subsequent analysis steps (e.g., comprehensive multivariate analysis)
    integrated_analysis_results_path = os.path.join(output_dir, 'integrated_analysis_results.csv')
    df_merged.to_csv(integrated_analysis_results_path, index=False)
    print(f"Integrated analysis results (with spatial features) saved to: {integrated_analysis_results_path}")

    # --- Run Analyses per Model --- 
    all_summaries = []
    unique_models = df_merged['model_id'].unique()

    for model_id in unique_models:
        print(f"\n--- Analyzing Model: {model_id} ---")
        df_model_specific = df_merged[df_merged['model_id'] == model_id].copy()

        model_output_dir = os.path.join(output_dir, f"model_{model_id}")
        os.makedirs(model_output_dir, exist_ok=True)
        print(f"Model-specific output will be saved in: {model_output_dir}/")

        # --- Spatial Analysis ---
        print("\n--- Spatial Analysis ---")
        spatial_results = analyze_spatial_data(df_model_specific.copy(), image_width, image_height, refine_p_threshold=refine_p_threshold, output_dir=model_output_dir)

        # Save spatial results
        if spatial_results['linear_summary_df'] is not None:
            spatial_results["linear_summary_df"].to_csv(os.path.join(model_output_dir, "spatial_linear_regression_details.csv"), index=True)
            if spatial_results['linear_model_spatial'] is not None:
                pd.DataFrame({
                    'residuals': spatial_results['linear_model_spatial'].resid,
                    'fitted_values': spatial_results['linear_model_spatial'].fittedvalues
                }).to_csv(os.path.join(model_output_dir, 'spatial_linear_residuals_fitted.csv'), index=False)
                _generate_and_save_diagnostic_plots(
                    spatial_results['linear_model_spatial'],
                    os.path.join(model_output_dir, "spatial_linear"),
                    spatial_results['linear_model_stats']['r_squared'],
                    "Residuals vs Fitted", # plot_type
                    spatial_results['linear_factors_used'] # factors_used
                )

        # Save refined linear spatial results
        if spatial_results['refined_linear_summary_df'] is not None:
            spatial_results["refined_linear_summary_df"].to_csv(os.path.join(model_output_dir, "spatial_linear_refined_regression_details.csv"), index=True)
            print(f"  > Debug: refined_linear_model_spatial is None: {spatial_results['refined_linear_model_spatial'] is None}")
            if spatial_results['refined_linear_model_spatial'] is not None:
                pd.DataFrame({
                    'residuals': spatial_results['refined_linear_model_spatial'].resid,
                    'fitted_values': spatial_results['refined_linear_model_spatial'].fittedvalues
                }).to_csv(os.path.join(model_output_dir, 'spatial_linear_refined_residuals_fitted.csv'), index=False)
                _generate_and_save_diagnostic_plots(
                    spatial_results['refined_linear_model_spatial'],
                    os.path.join(model_output_dir, "spatial_linear_refined"),
                    spatial_results['refined_linear_model_stats']['r_squared'],
                    "Residuals vs Fitted", # plot_type
                    spatial_results['refined_linear_factors_used'], # factors_used
                    refine_p_threshold=0.05 # Refined linear model always uses 0.05
                )

        if spatial_results['nonlinear_summary_df'] is not None:
            spatial_results["nonlinear_summary_df"].to_csv(os.path.join(model_output_dir, "spatial_nonlinear_regression_details.csv"), index=True)
            if spatial_results['nonlinear_model_spatial'] is not None:
                pd.DataFrame({
                    'residuals': spatial_results['nonlinear_model_spatial'].resid,
                    'fitted_values': spatial_results['nonlinear_model_spatial'].fittedvalues
                }).to_csv(os.path.join(model_output_dir, 'spatial_nonlinear_residuals_fitted.csv'), index=False)
                _generate_and_save_diagnostic_plots(
                    spatial_results['nonlinear_model_spatial'],
                    os.path.join(model_output_dir, "spatial_nonlinear"),
                    spatial_results['nonlinear_model_stats']['r_squared'],
                    "Residuals vs Fitted", # plot_type
                    spatial_results['nonlinear_factors_used'] # factors_used
                )

        # Save refined nonlinear spatial results
        if spatial_results['refined_nonlinear_summary_df'] is not None:
            spatial_results["refined_nonlinear_summary_df"].to_csv(os.path.join(model_output_dir, "spatial_nonlinear_refined_regression_details.csv"), index=True)
            if spatial_results['refined_nonlinear_model_spatial'] is not None:
                pd.DataFrame({
                    'residuals': spatial_results['refined_nonlinear_model_spatial'].resid,
                    'fitted_values': spatial_results['refined_nonlinear_model_spatial'].fittedvalues
                }).to_csv(os.path.join(model_output_dir, 'spatial_nonlinear_refined_residuals_fitted.csv'), index=False)
                _generate_and_save_diagnostic_plots(
                    spatial_results['refined_nonlinear_model_spatial'],
                    os.path.join(model_output_dir, "spatial_nonlinear_refined"),
                    spatial_results['refined_nonlinear_model_stats']['r_squared'],
                    "Residuals vs Fitted", # plot_type
                    spatial_results['refined_nonlinear_factors_used'], # factors_used
                    refine_p_threshold=spatial_results['actual_refine_p_threshold'] # Use the actual threshold
                )

        # --- Z-law Analysis ---
        print("\n--- Z-law Analysis ---")
        regression_results_Z = find_significant_factors(df_model_specific.copy(), refine_p_threshold=refine_p_threshold, output_dir=model_output_dir)

        current_model_summary = {'model_id': model_id}

        # Z Regression Results
        if regression_results_Z:
            if regression_results_Z['linear_summary'] is not None:
                current_model_summary['Z_linear_r_squared'] = regression_results_Z['linear_stats']['r_squared']
                current_model_summary['Z_linear_adj_r_squared'] = regression_results_Z['linear_stats']['adj_r_squared']
                regression_results_Z['linear_summary'].to_csv(os.path.join(model_output_dir, 'Z_linear_regression_details.csv'), index=True)
                if regression_results_Z['linear_model'] is not None:
                    pd.DataFrame({
                        'residuals': regression_results_Z['linear_model'].resid,
                        'fitted_values': regression_results_Z['linear_model'].fittedvalues
                    }).to_csv(os.path.join(model_output_dir, 'Z_linear_residuals_fitted.csv'), index=False)
                    _generate_and_save_diagnostic_plots(
                        regression_results_Z['linear_model'],
                        os.path.join(model_output_dir, "Z_linear"),
                        regression_results_Z['linear_stats']['r_squared'],
                        "Residuals vs Fitted", # plot_type
                        regression_results_Z['linear_factors_used'] # factors_used
                    )

            if regression_results_Z['nonlinear_summary'] is not None:
                current_model_summary['Z_nonlinear_r_squared'] = regression_results_Z['nonlinear_stats']['r_squared']
                current_model_summary['Z_nonlinear_adj_r_squared'] = regression_results_Z['nonlinear_stats']['adj_r_squared']
                regression_results_Z['nonlinear_summary'].to_csv(os.path.join(model_output_dir, 'Z_nonlinear_regression_details.csv'), index=True)
                if regression_results_Z['nonlinear_model'] is not None:
                    _generate_and_save_diagnostic_plots(
                        regression_results_Z['nonlinear_model'],
                        os.path.join(model_output_dir, "Z_nonlinear"),
                        regression_results_Z['nonlinear_stats']['r_squared'],
                        "Residuals vs Fitted", # plot_type
                        regression_results_Z['nonlinear_factors_used'] # factors_used
                    )
                    # Generate PDPs for Z-law nonlinear model
                    generate_pdp_plots(
                        regression_results_Z['nonlinear_model'],
                        regression_results_Z['X_nonlinear_data'],
                        regression_results_Z['nonlinear_factors_used'],
                        model_output_dir,
                        model_id,
                        plot_type="Z_Nonlinear",
                        save_html=False # HTML output is now optional
                    )

        # Spatial Bias Chi-squared Results
        if spatial_results['spatial_bias_test']:
            current_model_summary['spatial_bias_chi2'] = spatial_results['spatial_bias_test']['chi2_statistic']
            current_model_summary['spatial_bias_p_value'] = spatial_results['spatial_bias_test']['p_value']

        all_summaries.append(current_model_summary)

    if not all_summaries:
        print("Analysis produced no results for any model.")
        return

    df_summary = pd.DataFrame(all_summaries)
    df_summary.to_csv(os.path.join(output_dir, args.output_csv), index=False)
    print(f"\nHigh-level analysis summary saved to: {os.path.join(output_dir, args.output_csv)}")
if __name__ == "__main__":
    main()
