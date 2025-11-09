import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import os
import argparse
import numpy as np

def create_scatter_plots(df, output_dir):
    """
    Creates and saves individual scatter plots for key relationships.
    """
    print("Generating scatter plots...")
    # --- Plot 1: Hallucination Scope vs. Texture Complexity ---
    plt.figure(figsize=(10, 6))
    sns.regplot(
        data=df,
        x='texture_complexity',
        y='low_quality_block_ratio',
        scatter_kws={'alpha':0.5}
    )
    plt.xlabel('Texture Complexity')
    plt.ylabel('Low Quality Block Ratio')
    plt.grid(True)
    fig = plt.gcf()
    fig.suptitle('Hallucination Scope vs. Texture Complexity', y=0.03, va='bottom', ha='center', fontsize=14)
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    plot1_path = os.path.join(output_dir, 'scope_vs_texture_complexity.png')
    plt.savefig(plot1_path, dpi=300)
    plt.close()
    print(f"  - Saved: {plot1_path}")

    # --- Plot 2: Hallucination Scope vs. SSIM ---
    plt.figure(figsize=(10, 6))
    sns.regplot(
        data=df,
        x='ssim',
        y='low_quality_block_ratio',
        scatter_kws={'alpha':0.5}
    )
    plt.xlabel('SSIM')
    plt.ylabel('Low Quality Block Ratio')
    plt.grid(True)
    fig = plt.gcf()
    fig.suptitle('Hallucination Scope vs. SSIM', y=0.03, va='bottom', ha='center', fontsize=14)
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    plot2_path = os.path.join(output_dir, 'scope_vs_ssim.png')
    plt.savefig(plot2_path, dpi=300)
    plt.close()
    print(f"  - Saved: {plot2_path}")

    # --- Plot 3: Spatial Distribution vs. Image Brightness ---
    plt.figure(figsize=(10, 6))
    sns.regplot(
        data=df,
        x='lab_L_mean',
        y='ssim_central_vs_peripheral_diff',
        scatter_kws={'alpha':0.5}
    )
    plt.xlabel('Image Brightness (lab_L_mean)')
    plt.ylabel('SSIM Difference (Central - Peripheral)')
    plt.grid(True)
    fig = plt.gcf()
    fig.suptitle('Spatial Quality Difference vs. Image Brightness', y=0.03, va='bottom', ha='center', fontsize=14)
    plt.tight_layout(rect=[0, 0.05, 1, 1])
    plot3_path = os.path.join(output_dir, 'spatial_diff_vs_brightness.png')
    plt.savefig(plot3_path, dpi=300)
    plt.close()
    print(f"  - Saved: {plot3_path}")

def create_correlation_heatmap(df, output_dir):
    """
    Creates and saves a correlation heatmap for all numeric features.
    """
    print("Generating correlation heatmap...")
    
    # Select only numeric columns for correlation matrix
    df_numeric = df.select_dtypes(include=np.number)
    
    # Drop columns that are identifiers or not useful for this specific correlation analysis
    cols_to_drop = ['image_id', 'total_score'] 
    df_numeric = df_numeric.drop(columns=[col for col in cols_to_drop if col in df_numeric.columns], errors='ignore')

    # Calculate correlation matrix
    corr_matrix = df_numeric.corr()

    # Set up the matplotlib figure
    plt.figure(figsize=(24, 20))
    
    # Generate a heatmap
    sns.heatmap(corr_matrix, annot=False, cmap='coolwarm', fmt=".2f")
    
    plt.title('Correlation Heatmap of Spatial and Global Features', fontsize=16)
    plt.xticks(rotation=90)
    plt.yticks(rotation=0)
    
    # Adjust layout to prevent labels from being cut off
    plt.tight_layout()
    
    heatmap_path = os.path.join(output_dir, 'correlation_heatmap.png')
    plt.savefig(heatmap_path, dpi=300)
    plt.close()
    print(f"  - Saved: {heatmap_path}")


def main():
    """
    Main function to load data and generate all visualization plots.
    """
    parser = argparse.ArgumentParser(description="Generate plots for spatial analysis insights.")
    parser.add_argument(
        '--integrated_csv',
        required=True,
        help='Path to the integrated_analysis_results.csv file.'
    )
    parser.add_argument(
        '--output_dir',
        default='analysis_plots',
        help='Directory to save the generated plot images.'
    )
    args = parser.parse_args()

    print(f"Loading data from: {args.integrated_csv}")
    try:
        df = pd.read_csv(args.integrated_csv)
    except FileNotFoundError:
        print(f"Error: The file was not found at {args.integrated_csv}")
        return

    # Ensure the output directory exists
    os.makedirs(args.output_dir, exist_ok=True)
    print(f"Plots will be saved to: {args.output_dir}")

    # Generate all plots
    create_scatter_plots(df, args.output_dir)
    create_correlation_heatmap(df, args.output_dir)

    print("\nAll plots generated successfully.")

if __name__ == '__main__':
    main()
