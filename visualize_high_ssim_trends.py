import pandas as pd
import argparse
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import MinMaxScaler

def visualize_high_ssim_trends(input_csv_path, output_dir):
    """
    Visualizes the trends of various factors for high SSIM tiers.
    """
    try:
        input_path = Path(input_csv_path)
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        if not input_path.exists():
            print(f"Error: Input file not found at {input_path}")
            return

        df = pd.read_csv(input_path)

        # Define the new factor categories for plotting
        plot_categories = {
            'Perceptual_Overall_Quality': ['avg_lpips', 'avg_delta_e', 'avg_ssim', 'avg_ms_ssim', 'avg_psnr'],
            'Clarity_Structural_Elements': ['avg_sharpness', 'avg_sharpness_diff_pct', 'avg_contrast', 'avg_contrast_diff_pct', 'avg_edge_density', 'avg_edge_diff_pct', 'avg_high_freq_ratio', 'avg_texture_complexity'],
            'Artifacts_Noise_Metrics': ['avg_entropy', 'avg_noise', 'avg_artifact_block', 'avg_artifact_ringing', 'avg_artifact_total'],
            'Local_Quality_Distribution_Statistical_Elements': ['avg_local_quality_mean', 'avg_local_quality_std', 'avg_local_quality_min', 'avg_histogram_corr', 'avg_lab_L_mean', 'avg_row', 'avg_col']
        }

        # Group by model
        grouped = df.groupby(['model_id'])

        for model_tuple, group_df in grouped:
            model_name = model_tuple[0] # Extract the string from the tuple
            if group_df.shape[0] < 2:
                print(f"Skipping plots for {model_name} due to insufficient data points ({group_df.shape[0]})")
                continue

            # Normalize the data for each plot for better comparison of trends
            scaler = MinMaxScaler()

            for category_name, factors_list in plot_categories.items():
                # Filter factors that actually exist in the DataFrame
                existing_factors = [f for f in factors_list if f in group_df.columns and f != 'avg_total_score'] # Exclude avg_total_score
                
                if not existing_factors:
                    print(f"Skipping plot for {category_name} for {model_name}: No existing factors to plot.")
                    continue

                fig, ax = plt.subplots(figsize=(15, 7))
                fig.suptitle(f'High SSIM Factor Trends for {model_name}\nCategory: {category_name} (Normalized)', fontsize=16)

                df_plot = group_df[['ssim_bin'] + existing_factors].copy()
                
                # Apply normalization only to the factors, not ssim_bin
                df_plot[existing_factors] = scaler.fit_transform(df_plot[existing_factors])
                
                for factor in existing_factors:
                    sns.lineplot(ax=ax, x='ssim_bin', y=factor, data=df_plot, marker='o', label=factor)
                
                ax.set_ylabel('Normalized Value')
                ax.set_xlabel('SSIM Bin (Higher SSIM on Left)')
                ax.legend(loc='best', bbox_to_anchor=(1, 1)) # Place legend outside
                ax.grid(True, which='both', linestyle='--', linewidth=0.5)
                plt.xticks(rotation=45)
                plt.tight_layout(rect=[0, 0.03, 0.85, 0.96]) # Adjust rect for legend

                # Save the figure
                filename = f"high_ssim_trends_{model_name}_{category_name}.png"
                filepath = output_path / filename
                plt.savefig(filepath, dpi=150)
                plt.close()
                print(f"Saved plot to {filepath}")

    except Exception as e:
        print(f"An unexpected error occurred: {e}")

def main():
    parser = argparse.ArgumentParser(description="Visualize high SSIM factor trends.")
    parser.add_argument('--input_csv', default='hierarchical_analysis_results/high_ssim_tier_analysis.csv', help='Path to the input CSV file.')
    parser.add_argument('--output_dir', default='hierarchical_analysis_results/high_ssim_plots', help='Directory to save the output plots.')
    args = parser.parse_args()

    visualize_high_ssim_trends(args.input_csv, args.output_dir)

if __name__ == "__main__":
    main()
