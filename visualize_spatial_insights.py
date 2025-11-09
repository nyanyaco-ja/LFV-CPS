import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import os
import argparse

def create_single_model_plots(integrated_csv_path, output_dir):
    """
    Loads the integrated analysis results and creates plots for key spatial analysis insights
    for a single model.
    """
    print(f"Loading data from: {integrated_csv_path}")
    try:
        df = pd.read_csv(integrated_csv_path)
    except FileNotFoundError:
        print(f"Error: The file was not found at {integrated_csv_path}")
        return

    # Ensure the output directory exists
    os.makedirs(output_dir, exist_ok=True)
    print(f"Plots will be saved to: {output_dir}")

    # --- Plot 1: Hallucination Scope vs. Texture Complexity ---
    print("Generating Plot 1: Scope vs. Texture Complexity...")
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
    
    # Move title to bottom for paper
    fig = plt.gcf()
    fig.suptitle('Hallucination Scope vs. Texture Complexity', y=0.03, va='bottom', ha='center', fontsize=14)
    plt.tight_layout(rect=[0, 0.05, 1, 1]) # Adjust layout to make space for suptitle
    
    plot1_path = os.path.join(output_dir, 'scope_vs_texture_complexity.png')
    plt.savefig(plot1_path, dpi=300)
    plt.close()
    print(f"Saved: {plot1_path}")

    # --- Plot 2: Hallucination Scope vs. SSIM ---
    print("Generating Plot 2: Scope vs. SSIM...")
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

    # Move title to bottom for paper
    fig = plt.gcf()
    fig.suptitle('Hallucination Scope vs. SSIM', y=0.03, va='bottom', ha='center', fontsize=14)
    plt.tight_layout(rect=[0, 0.05, 1, 1]) # Adjust layout to make space for suptitle

    plot2_path = os.path.join(output_dir, 'scope_vs_ssim.png')
    plt.savefig(plot2_path, dpi=300)
    plt.close()
    print(f"Saved: {plot2_path}")

    # --- Plot 3: Spatial Distribution vs. Image Brightness ---
    print("Generating Plot 3: Spatial Distribution vs. Image Brightness...")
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

    # Move title to bottom for paper
    fig = plt.gcf()
    fig.suptitle('Spatial Quality Difference vs. Image Brightness', y=0.03, va='bottom', ha='center', fontsize=14)
    plt.tight_layout(rect=[0, 0.05, 1, 1]) # Adjust layout to make space for suptitle

    plot3_path = os.path.join(output_dir, 'spatial_diff_vs_brightness.png')
    plt.savefig(plot3_path, dpi=300)
    plt.close()
    print(f"Saved: {plot3_path}")

    print("\nAll plots generated successfully.")

if __name__ == '__main__':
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
    create_single_model_plots(args.integrated_csv, args.output_dir)
