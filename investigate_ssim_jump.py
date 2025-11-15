import pandas as pd

file_path = 'hierarchical_analysis_results/high_ssim_tier_analysis.csv'

try:
    df = pd.read_csv(file_path)

    # Filter for model2_main and the relevant ssim_bins
    df_filtered = df[
        (df['model_id'] == 'model2_main') & 
        (df['ssim_bin'].isin(['1.00', '0.99-1.00']))
    ].copy()

    # Sort for easier comparison
    df_filtered['ssim_bin'] = pd.Categorical(df_filtered['ssim_bin'], categories=['1.00', '0.99-1.00'], ordered=True)
    df_filtered = df_filtered.sort_values(by='ssim_bin', ascending=False)

    print("Investigation Results for model2_main (SSIM 1.00 vs 0.99-1.00):")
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
