import argparse
import os
import pandas as pd
import numpy as np
import glob
import matplotlib.pyplot as plt

def find_threshold(df):
    """
    Finds the threshold in a PDP DataFrame where the slope changes most significantly.
    This is identified by finding the point with the maximum absolute second derivative.
    Returns the threshold info and the second derivative array.
    """
    if 'slope' not in df.columns or len(df) < 3:
        return None, None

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
        }, second_derivative
    return None, None

def analyze_pdp_results(input_dir, output_dir):
    """
    Analyzes all PDP CSV files in a given directory to find thresholds and saves a summary.
    Also generates visualization PNGs for each threshold.
    """
    pdp_csv_files = glob.glob(os.path.join(input_dir, "**", "*.csv"), recursive=True)
    
    if not pdp_csv_files:
        print(f"No PDP CSV files found in '{input_dir}'.")
        return

    print("--- PDP Threshold Analysis Report ---")
    
    all_thresholds = []

    for csv_file in pdp_csv_files:
        try:
            df = pd.read_csv(csv_file)
            feature_name = df['feature'].iloc[0]
            
            threshold_result, second_derivative = find_threshold(df)
            
            if threshold_result:
                all_thresholds.append({
                    'feature': feature_name,
                    'threshold_x_value': threshold_result['threshold_x_value'],
                    'slope_at_threshold': threshold_result['slope_at_threshold'],
                    'slope_change': threshold_result['slope_change']
                })

                # --- Generate Visualization PNG ---
                fig, ax1 = plt.subplots(figsize=(10, 6))

                # Plot Slope on primary axis
                ax1.plot(df['x_value'], df['slope'], color='blue', label='Slope')
                ax1.set_xlabel(f'{feature_name} Value')
                ax1.set_ylabel('Slope', color='blue')
                ax1.tick_params(axis='y', labelcolor='blue')
                ax1.ticklabel_format(style='plain', axis='y', useOffset=False) # Suppress scientific notation

                # Create second y-axis for Second Derivative
                ax2 = ax1.twinx()
                ax2.plot(df['x_value'], second_derivative, color='red', linestyle='--', label='Slope Change (2nd Derivative)')
                ax2.set_ylabel('Slope Change', color='red')
                ax2.tick_params(axis='y', labelcolor='red')
                ax2.ticklabel_format(style='plain', axis='y', useOffset=False) # Suppress scientific notation

                # Mark the threshold
                ax1.axvline(x=threshold_result['threshold_x_value'], color='green', linestyle=':', label='Detected Threshold')

                # Title and Legend
                plt.title(f'Threshold Analysis for {feature_name}')
                fig.legend(loc='upper left', bbox_to_anchor=(0.1, 0.9))
                plt.tight_layout()

                # Save plot
                plot_path = os.path.join(output_dir, f'threshold_visualization_{feature_name}.png')
                plt.savefig(plot_path)
                plt.close()
                print(f"  > Saved threshold visualization to {plot_path}")

        except Exception as e:
            print(f"Could not process file {csv_file}: {e}")

    if not all_thresholds:
        print("No thresholds could be determined from the PDP data.")
        return

    # Create and print summary report
    report_df = pd.DataFrame(all_thresholds).sort_values(by='feature').reset_index(drop=True)
    print(report_df.to_string())
    
    # Save summary report to CSV
    summary_csv_path = os.path.join(output_dir, 'pdp_threshold_summary.csv')
    report_df.to_csv(summary_csv_path, index=False)
    print(f"\n  > Saved threshold summary to {summary_csv_path}")

    print("\n--- End of Report ---")
    print("\nInterpretation:")
    print(" - 'threshold_x_value': The value of the feature where its influence on the prediction changes most significantly.")
    print(" - 'slope_at_threshold': The slope of the PDP curve at the threshold point.")
    print(" - 'slope_change': The magnitude of the change in slope. Larger values indicate a more abrupt change.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze PDP CSV files to find significant thresholds.")
    parser.add_argument('--input_dir', required=True, help='Path to the analysis results directory containing pdp_plots.')
    parser.add_argument('--output_dir', required=True, help='Path to the directory where threshold analysis results (CSV and PNGs) will be saved.')
    parser.add_argument('--threshold_sensitivity', type=float, default=0.01, help='Sensitivity for threshold detection (e.g., minimum absolute slope change to consider).')
    args = parser.parse_args()
    
    analyze_pdp_results(args.input_dir, args.output_dir)
