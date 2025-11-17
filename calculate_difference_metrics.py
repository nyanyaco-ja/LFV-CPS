import pandas as pd
import argparse
import os

def calculate_difference_metrics(input_csv_path, output_csv_path):
    """
    Calculates the difference between original and processed block-level metrics
    and saves the results to a new CSV file.
    """
    print(f"Reading input CSV from {input_csv_path}...")
    try:
        df = pd.read_csv(input_csv_path)
    except FileNotFoundError:
        print(f"Error: Input CSV file not found at {input_csv_path}")
        return
    except Exception as e:
        print(f"Error reading CSV file: {e}")
        return

    print("Calculating difference metrics...")
    # Define pairs of original and processed columns
    metric_pairs = {
        'entropy': ('entropy_original_block', 'entropy_processed_block'),
        'artifact_block': ('artifact_block_original_block', 'artifact_block_processed_block'),
        'contrast': ('contrast_original_block', 'contrast_processed_block'),
        'sharpness': ('sharpness_original_block', 'sharpness_processed_block'),
        'texture': ('texture_original_block', 'texture_processed_block'),
        'noise': ('noise_original_block', 'noise_processed_block'),
        'edges': ('edges_original_block', 'edges_processed_block'),
        'artifact_ringing': ('artifact_ringing_original_block', 'artifact_ringing_processed_block'),
        'low_freq_ratio': ('low_freq_ratio_original_block', 'low_freq_ratio_processed_block'),
        'high_freq_ratio': ('high_freq_ratio_original_block', 'high_freq_ratio_processed_block')
    }

    # Calculate differences and add new columns to the DataFrame
    for metric_name, (original_col, processed_col) in metric_pairs.items():
        if original_col in df.columns and processed_col in df.columns:
            df[f'delta_{metric_name}'] = df[processed_col] - df[original_col]
        else:
            print(f"Warning: Missing one or both columns for {metric_name} difference calculation ({original_col}, {processed_col}). Skipping.")

    # Also include local_ssim as a base metric
    if 'local_ssim' not in df.columns:
        print("Warning: 'local_ssim' column not found in the input CSV.")

    # Select relevant columns for the output CSV
    # Keep original identifying columns, original_block values, and all calculated delta metrics
    output_columns = [col for col in df.columns if col.startswith(('model_id', 'image_id', 'row', 'col', 'pixel_', 'local_ssim', 'delta_')) or col.endswith('_original_block')]
    df_output = df[output_columns]

    print(f"Saving difference metrics to {output_csv_path}...")
    try:
        df_output.to_csv(output_csv_path, index=False)
        print(f"Successfully generated difference metrics CSV: {output_csv_path}")
    except Exception as e:
        print(f"Error saving output CSV file: {e}")

def main():
    parser = argparse.ArgumentParser(description="Calculate difference metrics between original and processed images at block level.")
    parser.add_argument('--input_csv_path', default='local_metrics_comparison.csv', help='Path to the input CSV file containing local metrics.')
    parser.add_argument('--output_csv_path', default='local_difference_metrics.csv', help='Path for the output CSV file with difference metrics.')
    args = parser.parse_args()

    calculate_difference_metrics(args.input_csv_path, args.output_csv_path)

if __name__ == "__main__":
    main()
