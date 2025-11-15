import pandas as pd
import argparse
from pathlib import Path

def filter_high_ssim_tiers(input_csv_path, output_csv_path):
    """
    Filters the ssim_factor_trends.csv to show only the rows for high SSIM tiers (>= 0.95).
    """
    try:
        input_path = Path(input_csv_path)
        output_path = Path(output_csv_path)

        if not input_path.exists():
            print(f"Error: Input file not found at {input_path}")
            return

        df = pd.read_csv(input_path)

        # Define the high SSIM tiers to keep
        high_ssim_bins = [
            "1.00",
            "0.99-1.00", "0.98-0.99", "0.97-0.98", "0.96-0.97", "0.95-0.96",
            "0.94-0.95", "0.93-0.94", "0.92-0.93", "0.91-0.92", "0.90-0.91",
            "0.89-0.90", "0.88-0.89", "0.87-0.88", "0.86-0.87", "0.85-0.86",
            "0.84-0.85", "0.83-0.84", "0.82-0.83", "0.81-0.82", "0.80-0.81"
        ]

        # Filter for rows where ssim_bin is in the defined list
        df_high_ssim = df[df['ssim_bin'].isin(high_ssim_bins)].copy()

        if df_high_ssim.empty:
            print("No rows found for SSIM tiers >= 0.95.")
        else:
            # Ensure the ssim_bin is treated as a categorical and ordered for correct plotting later
            df_high_ssim['ssim_bin'] = pd.Categorical(df_high_ssim['ssim_bin'], categories=high_ssim_bins, ordered=True)
            df_high_ssim = df_high_ssim.sort_values(by=['model_id', 'ssim_bin'], ascending=[True, False])

            # Save the filtered data to a new CSV
            output_path.parent.mkdir(parents=True, exist_ok=True)
            df_high_ssim.to_csv(output_path, index=False)
            print(f"Filtered data for high SSIM tiers saved to {output_path}")

    except Exception as e:
        print(f"An unexpected error occurred: {e}")

def main():
    parser = argparse.ArgumentParser(description="Filter analysis data for high SSIM tiers (>= 0.95).")
    parser.add_argument('--input_csv', default='hierarchical_analysis_results/ssim_factor_trends.csv', help='Path to the input CSV file.')
    parser.add_argument('--output_csv', default='hierarchical_analysis_results/high_ssim_tier_analysis.csv', help='Path to save the output filtered CSV file.')
    args = parser.parse_args()

    filter_high_ssim_tiers(args.input_csv, args.output_csv)

if __name__ == "__main__":
    main()
