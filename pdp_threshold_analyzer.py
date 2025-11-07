import argparse
import os
import pandas as pd
import numpy as np
import glob

def find_threshold(df):
    """
    Finds the threshold in a PDP DataFrame where the slope changes most significantly.
    This is identified by finding the point with the maximum absolute second derivative.
    """
    if 'slope' not in df.columns or len(df) < 3:
        return None

    # Calculate the second derivative of the y_value with respect to x_value
    # This is equivalent to the rate of change of the slope.
    second_derivative = np.gradient(df['slope'], df['x_value'])
    
    # Find the index of the maximum absolute change in slope
    threshold_index = np.argmax(np.abs(second_derivative))
    
    if threshold_index > 0: # Ensure it's not the very first point
        threshold_info = df.iloc[threshold_index]
        return {
            'threshold_x_value': threshold_info['x_value'],
            'slope_at_threshold': threshold_info['slope'],
            'slope_change': second_derivative[threshold_index]
        }
    return None

def analyze_pdp_results(input_dir):
    """
    Analyzes all PDP CSV files in a given directory to find thresholds.
    """
    pdp_csv_files = glob.glob(os.path.join(input_dir, "**/pdp_plots/*.csv"), recursive=True)
    
    if not pdp_csv_files:
        print(f"No PDP CSV files found in '{input_dir}' or its subdirectories.")
        return

    print("--- PDP Threshold Analysis Report ---")
    
    all_thresholds = []

    for csv_file in pdp_csv_files:
        try:
            df = pd.read_csv(csv_file)
            feature_name = df['feature'].iloc[0]
            
            threshold_result = find_threshold(df)
            
            if threshold_result:
                all_thresholds.append({
                    'feature': feature_name,
                    'threshold_x_value': threshold_result['threshold_x_value'],
                    'slope_at_threshold': threshold_result['slope_at_threshold'],
                    'slope_change': threshold_result['slope_change']
                })
        except Exception as e:
            print(f"Could not process file {csv_file}: {e}")

    if not all_thresholds:
        print("No thresholds could be determined from the PDP data.")
        return

    # Print summary report
    report_df = pd.DataFrame(all_thresholds).sort_values(by='feature').reset_index(drop=True)
    print(report_df.to_string())
    print("\n--- End of Report ---")
    print("\nInterpretation:")
    print(" - 'threshold_x_value': The value of the feature where its influence on the prediction changes most significantly.")
    print(" - 'slope_at_threshold': The slope of the PDP curve at the threshold point.")
    print(" - 'slope_change': The magnitude of the change in slope. Larger values indicate a more abrupt change.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze PDP CSV files to find significant thresholds.")
    parser.add_argument('--input_dir', required=True, help='Path to the analysis results directory containing pdp_plots.')
    args = parser.parse_args()
    
    analyze_pdp_results(args.input_dir)
