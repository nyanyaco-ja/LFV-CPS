import pandas as pd
import argparse

def main():
    parser = argparse.ArgumentParser(description="Investigate SSIM jump between 1.00 and 0.99-1.00")
    parser.add_argument('--model_id', default='model2_main',
                        help='Model ID to investigate (default: model2_main)')
    parser.add_argument('--input_csv', default='hierarchical_analysis_results/high_ssim_tier_analysis.csv',
                        help='Path to the input CSV file')
    args = parser.parse_args()

    file_path = args.input_csv
    model_id_to_investigate = args.model_id

    try:
        df = pd.read_csv(file_path)

        # Filter for the specified model and the relevant ssim_bins
        df_filtered = df[
            (df['model_id'] == model_id_to_investigate) &
            (df['ssim_bin'].isin(['1.00', '0.99-1.00']))
        ].copy()

        # Sort for easier comparison
        df_filtered['ssim_bin'] = pd.Categorical(df_filtered['ssim_bin'], categories=['1.00', '0.99-1.00'], ordered=True)
        df_filtered = df_filtered.sort_values(by='ssim_bin', ascending=False)

        if df_filtered.empty:
            print(f"No data found for model_id = '{model_id_to_investigate}'")
            print("Available model_ids in the dataset:")
            print(df['model_id'].unique())
            return

        print(f"Investigation Results for {model_id_to_investigate} (SSIM 1.00 vs 0.99-1.00):")
        print(df_filtered[[
            'ssim_bin',
            'patch_count',
            'avg_local_ssim',
            'avg_lpips',
            'avg_delta_e',
            'avg_sharpness_diff_pct',
            'avg_artifact_total'
        ]].to_string(index=False))

    except FileNotFoundError:
        print(f"Error: File not found at {file_path}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    main()
