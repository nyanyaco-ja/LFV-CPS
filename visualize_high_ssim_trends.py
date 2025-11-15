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

        # Define the factors to plot.
        # We'll create a few separate plots for clarity.
        perceptual_factors = ['avg_lpips', 'avg_delta_e']
        artifact_factors = ['avg_artifact_block', 'avg_artifact_ringing', 'avg_artifact_total']
        clarity_factors = ['avg_sharpness_diff_pct', 'avg_contrast_diff_pct']

        all_factors_to_plot = perceptual_factors + artifact_factors + clarity_factors

        # Group by model
        grouped = df.groupby(['model_id'])

        for model_tuple, group_df in grouped:
            model_name = model_tuple[0] # Extract the string from the tuple
            if group_df.shape[0] < 2:
                print(f"Skipping plot for {model_name} due to insufficient data points ({group_df.shape[0]})")
                continue

            # --- Create Plot ---
            fig, axes = plt.subplots(3, 1, figsize=(15, 20), sharex=True)
            fig.suptitle(f'High SSIM Factor Trends for {model_name}', fontsize=16)

            # Normalize the data for each plot for better comparison of trends
            scaler = MinMaxScaler()

            # Plot 1: Perceptual Factors
            df_plot1 = group_df[['ssim_bin'] + perceptual_factors].copy()
            df_plot1[perceptual_factors] = scaler.fit_transform(df_plot1[perceptual_factors])
            for factor in perceptual_factors:
                sns.lineplot(ax=axes[0], x='ssim_bin', y=factor, data=df_plot1, marker='o', label=factor)
            axes[0].set_title('Perceptual Metrics (Normalized)')
            axes[0].set_ylabel('Normalized Value')
            axes[0].legend()
            axes[0].grid(True, which='both', linestyle='--', linewidth=0.5)

            # Plot 2: Artifact Factors
            df_plot2 = group_df[['ssim_bin'] + artifact_factors].copy()
            df_plot2[artifact_factors] = scaler.fit_transform(df_plot2[artifact_factors])
            for factor in artifact_factors:
                sns.lineplot(ax=axes[1], x='ssim_bin', y=factor, data=df_plot2, marker='o', label=factor)
            axes[1].set_title('Artifact Metrics (Normalized)')
            axes[1].set_ylabel('Normalized Value')
            axes[1].legend()
            axes[1].grid(True, which='both', linestyle='--', linewidth=0.5)

            # Plot 3: Clarity Factors
            df_plot3 = group_df[['ssim_bin'] + clarity_factors].copy()
            df_plot3[clarity_factors] = scaler.fit_transform(df_plot3[clarity_factors])
            for factor in clarity_factors:
                sns.lineplot(ax=axes[2], x='ssim_bin', y=factor, data=df_plot3, marker='o', label=factor)
            axes[2].set_title('Clarity Metrics (Normalized)')
            axes[2].set_ylabel('Normalized Value')
            axes[2].set_xlabel('SSIM Bin')
            axes[2].legend()
            axes[2].grid(True, which='both', linestyle='--', linewidth=0.5)
            
            plt.xticks(rotation=45)
            plt.tight_layout(rect=[0, 0.03, 1, 0.96])

            # Save the figure
            filename = f"high_ssim_trends_{model_name}.png"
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
