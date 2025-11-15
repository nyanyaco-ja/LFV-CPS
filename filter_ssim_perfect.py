import pandas as pd
import argparse
from pathlib import Path

def filter_perfect_ssim(input_csv_path, output_csv_path):
    """
    Filters the ssim_factor_trends.csv to show only the rows where ssim_bin is '1.00'.
    """
    try:
        input_path = Path(input_csv_path)
        output_path = Path(output_csv_path)

        if not input_path.exists():
            print(f"Error: Input file not found at {input_path}")
            return

        df = pd.read_csv(input_path)

        # Filter for rows where ssim_bin is '1.00'
        df_perfect = df[df['ssim_bin'] == '1.00'].copy()

        if df_perfect.empty:
            print("No rows found with ssim_bin == '1.00'.")
        else:
            # Save the filtered data to a new CSV
            output_path.parent.mkdir(parents=True, exist_ok=True)
            df_perfect.to_csv(output_path, index=False)
            print(f"Filtered data for perfect SSIM matches saved to {output_path}")

    except Exception as e:
        print(f"An unexpected error occurred: {e}")

def main():
    parser = argparse.ArgumentParser(description="Filter analysis data for perfect SSIM scores.")
    parser.add_argument('--input_csv', default='hierarchical_analysis_results/ssim_factor_trends.csv', help='Path to the input CSV file.')
    parser.add_argument('--output_csv', default='hierarchical_analysis_results/ssim_perfect_match_analysis.csv', help='Path to save the output filtered CSV file.')
    args = parser.parse_args()

    filter_perfect_ssim(args.input_csv, args.output_csv)

if __name__ == "__main__":
    main()
