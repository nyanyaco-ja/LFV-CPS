import argparse
import pandas as pd
import os
import matplotlib.pyplot as plt
import numpy as np
import glob

def get_base_feature_name(feature_name):
    """Removes '_sq' suffix from a feature name if present."""
    if feature_name.endswith('_sq'):
        return feature_name[:-3] # Remove '_sq'
    return feature_name

def rank_features(base_analysis_dir, output_csv, p_value_threshold=None):
    """
    Loads the PDP threshold summary, calculates ranking metrics including RPD, and saves a ranked table.
    Optionally filters features based on p-value from regression details.
    """
    threshold_summary_path = os.path.join(base_analysis_dir, 'threshold_results', 'pdp_threshold_summary.csv')
    pdp_plots_dir = os.path.join(base_analysis_dir, 'pdp_plots')

    try:
        df = pd.read_csv(threshold_summary_path)
    except FileNotFoundError:
        print(f"Error: PDP threshold summary CSV not found at {threshold_summary_path}")
        return
    except Exception as e:
        print(f"Error reading input CSV: {e}")
        return

    if df.empty:
        print("No data found in the input CSV for ranking.")
        return

    # --- Optional: Filter features by p-value ---
    if p_value_threshold is not None:
        print(f"Filtering features with p-value threshold: {p_value_threshold}")
        regression_details_path = os.path.join(base_analysis_dir, 'Z_nonlinear_regression_details.csv')
        try:
            regression_df = pd.read_csv(regression_details_path)
            # Filter out 'const' if present, as it's not a feature for ranking
            regression_df = regression_df[regression_df['Unnamed: 0'] != 'const']
            
            # Assuming 'p_value' is the p-value column in regression details
            significant_features_df = regression_df[regression_df['p_value'] < p_value_threshold]
            significant_feature_names = significant_features_df['Unnamed: 0'].tolist()
            
            # Map features in df to their base names for filtering
            df['base_feature'] = df['feature'].apply(get_base_feature_name)
            df = df[df['base_feature'].isin(significant_feature_names)]
            df = df.drop(columns=['base_feature']) # Drop the temporary column
            
            if df.empty:
                print(f"No significant features found below p-value threshold {p_value_threshold}. Aborting ranking.")
                return
            else:
                print(f"Ranking {len(df)} significant features.")

        except FileNotFoundError:
            print(f"Warning: Regression details CSV not found at {regression_details_path}. Skipping p-value filtering.")
        except KeyError:
            print(f"Warning: 'P>|t|' or 'feature' column not found in regression details CSV. Skipping p-value filtering.")
        except Exception as e:
            print(f"Error during p-value filtering: {e}. Skipping p-value filtering.")

    # --- Calculate Range of Partial Dependence (RPD) ---
    model_id = os.path.basename(os.path.normpath(base_analysis_dir)).replace('model_', '')
    rpd_data = []
    for feature in df['feature']:
        pdp_csv_path = os.path.join(pdp_plots_dir, f'pdp_{model_id}_Z_Nonlinear_{feature}.csv')
        try:
            pdp_df = pd.read_csv(pdp_csv_path)
            rpd = pdp_df['y_value'].max() - pdp_df['y_value'].min()
            rpd_data.append({'feature': feature, 'rpd': rpd})
        except FileNotFoundError:
            print(f"Warning: PDP CSV for feature '{feature}' not found at {pdp_csv_path}. Skipping RPD calculation for this feature.")
            rpd_data.append({'feature': feature, 'rpd': np.nan})
        except Exception as e:
            print(f"Error reading PDP CSV for '{feature}': {e}")
            rpd_data.append({'feature': feature, 'rpd': np.nan})
    
    rpd_df = pd.DataFrame(rpd_data)
    df = df.merge(rpd_df, on='feature', how='left')

    # Calculate ranking metrics
    df['abs_slope_at_threshold'] = df['slope_at_threshold'].abs()
    df['abs_slope_change'] = df['slope_change'].abs()
    df['abs_rpd'] = df['rpd'].abs() # Use absolute RPD for ranking

    # Rank features
    df_ranked_by_slope_change = df.sort_values(by='abs_slope_change', ascending=False).reset_index(drop=True)
    df_ranked_by_slope_change['rank_by_slope_change'] = df_ranked_by_slope_change.index + 1

    df_ranked_by_slope_at_threshold = df.sort_values(by='abs_slope_at_threshold', ascending=False).reset_index(drop=True)
    df_ranked_by_slope_at_threshold['rank_by_slope_at_threshold'] = df_ranked_by_slope_at_threshold.index + 1

    df_ranked_by_rpd = df.sort_values(by='abs_rpd', ascending=False).reset_index(drop=True)
    df_ranked_by_rpd['rank_by_rpd'] = df_ranked_by_rpd.index + 1

    # Merge rankings into a single table
    ranking_df = df[['feature', 'threshold_x_value', 'slope_at_threshold', 'slope_change', 'rpd']].copy()
    ranking_df = ranking_df.merge(df_ranked_by_slope_change[['feature', 'rank_by_slope_change']], on='feature', how='left')
    ranking_df = ranking_df.merge(df_ranked_by_slope_at_threshold[['feature', 'rank_by_slope_at_threshold']], on='feature', how='left')
    ranking_df = ranking_df.merge(df_ranked_by_rpd[['feature', 'rank_by_rpd']], on='feature', how='left')

    # Sort by primary ranking (e.g., by slope change)
    ranking_df = ranking_df.sort_values(by='rank_by_slope_change').reset_index(drop=True)

    # --- Format numbers for display and CSV output ---
    # Create a display DataFrame for printing and PNG
    display_df = ranking_df.copy()
    display_df['threshold_x_value'] = display_df['threshold_x_value'].map('{:.2f}'.format)
    display_df['slope_at_threshold'] = display_df['slope_at_threshold'].map('{:.2f}'.format)
    display_df['slope_change'] = display_df['slope_change'].map('{:.4g}'.format) # 4 significant digits
    display_df['rpd'] = display_df['rpd'].map('{:.2f}'.format) # RPD to 2 decimal places
    
    # Save the ranking table to CSV with specified float format
    try:
        # Use float_format for the original ranking_df when saving to CSV
        # For CSV, we'll use a more general float format to retain precision while being readable
        ranking_df.to_csv(output_csv, index=False, float_format='%.4g') 
        print(f"Feature ranking table saved to {output_csv}")
    except Exception as e:
        print(f"Error saving ranking table to CSV: {e}")

    # --- Generate PNG table ---
    try:
        fig, ax = plt.subplots(figsize=(12, len(display_df) * 0.4 + 1)) # Adjust figure size dynamically
        ax.axis('off') # Hide axes

        # Create the table
        table = ax.table(cellText=display_df.values, 
                         colLabels=display_df.columns, 
                         loc='center', 
                         cellLoc='center')
        
        table.auto_set_font_size(False)
        table.set_fontsize(10)
        table.scale(1.2, 1.2) # Adjust scale for better fit

        plt.title("Feature Ranking Table", loc='center', pad=20)
        plt.tight_layout()
        
        png_output_path = output_csv.replace('.csv', '.png')
        plt.savefig(png_output_path, bbox_inches='tight', dpi=300)
        plt.close()
        print(f"Feature ranking table PNG saved to {png_output_path}")
    except Exception as e:
        print(f"Error generating ranking table PNG: {e}")

    print("\n--- Feature Ranking Table ---")
    print(display_df.to_string()) # Print the formatted table to console
    print("\nInterpretation:")
    print(" - 'rank_by_slope_change': Rank based on how abruptly the feature's influence changes (higher is more abrupt).")
    print(" - 'rank_by_slope_at_threshold': Rank based on the strength of the feature's influence at the detected threshold.")
    print(" - 'rank_by_rpd': Rank based on the overall range of the feature's influence on the predicted value (higher is stronger overall influence).")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a ranking table for features based on PDP threshold analysis.")
    parser.add_argument('--base_analysis_dir', required=True, help='Path to the base analysis results directory (e.g., analysis_results_YYYYMMDD_HHMMSS/model_model3/).')
    parser.add_argument('--output_csv', required=True, help='Path to save the generated feature ranking CSV table.')
    parser.add_argument('--p_value_threshold', type=float, default=None, help='P-value threshold for filtering features. Only features with p-value less than this threshold will be included in the ranking.')
    args = parser.parse_args()

    rank_features(args.base_analysis_dir, args.output_csv, args.p_value_threshold)
