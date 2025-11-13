import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import os
import argparse
import numpy as np
import plotly.graph_objects as go
from scipy.stats import pearsonr # Import pearsonr for p-value calculation

def find_and_plot_correlations(df, corr_matrix, output_dir, category_name, lower_bound, upper_bound, all_correlations_list):
    """
    Finds correlation pairs within a given range and generates scatter plots for them
    in a dedicated subdirectory. Also collects R^2 and p-values.
    """
    print(f"\n--- Processing '{category_name}' category ( |r| >= {lower_bound} and |r| < {upper_bound} ) ---")
    
    pairs = []
    processed_pairs = set()
    excluded_pair = tuple(sorted(('low_quality_block_count', 'low_quality_block_ratio')))

    for col1 in corr_matrix.columns:
        for col2 in corr_matrix.columns:
            if col1 == col2:
                continue
            
            current_pair = tuple(sorted((col1, col2)))
            if current_pair in processed_pairs:
                continue
            
            if current_pair == excluded_pair:
                processed_pairs.add(current_pair)
                continue

            correlation = corr_matrix.loc[col1, col2]
            abs_corr = abs(correlation)
            
            if abs_corr >= lower_bound and abs_corr < upper_bound:
                # Calculate p-value for Pearson correlation
                # Ensure there are no NaN values in the columns for pearsonr
                valid_data = df[[col1, col2]].dropna()
                if len(valid_data) > 2: # pearsonr requires at least 2 data points
                    _, p_value = pearsonr(valid_data[col1], valid_data[col2])
                else:
                    p_value = np.nan # Not enough data to calculate p-value
                
                r_squared = correlation**2
                
                pairs.append({
                    'feature_1': col1,
                    'feature_2': col2,
                    'correlation': correlation,
                    'r_squared': r_squared,
                    'p_value': p_value,
                    'strength': category_name # Add strength for CSV summary
                })
            
            processed_pairs.add(current_pair)

    if not pairs:
        print(f"No pairs found in the '{category_name}' correlation range.")
        return

    pairs.sort(key=lambda x: abs(x['correlation']), reverse=True)
    print(f"Found {len(pairs)} pairs. Generating plots...")

    # Create a dedicated subdirectory for this category's plots
    category_dir = os.path.join(output_dir, f"{category_name}_correlation_plots")
    os.makedirs(category_dir, exist_ok=True)

    for i, pair in enumerate(pairs):
        col1 = pair['feature_1']
        col2 = pair['feature_2']
        correlation = pair['correlation']
        r_squared = pair['r_squared']
        p_value = pair['p_value']
        
        print(f"  - Plotting ({i+1}/{len(pairs)}): {col1} vs. {col2}")
        
        plt.figure(figsize=(10, 6))
        sns.regplot(data=df, x=col1, y=col2, scatter_kws={'alpha': 0.5})
        plt.xlabel(col1)
        plt.ylabel(col2)
        plt.grid(True)
        
        # Format p-value for display
        p_value_str = f'p={p_value:.2g}' if not np.isnan(p_value) else 'p=N/A'
        
        title = f'{col1} vs. {col2} (r={correlation:.3f}, R²={r_squared:.3f}, {p_value_str})'
        fig = plt.gcf()
        fig.suptitle(title, y=0.03, va='bottom', ha='center', fontsize=14)
        plt.tight_layout(rect=[0, 0.05, 1, 1])
        
        filename = f'{i+1:02d}_{col1}_vs_{col2}.png'.replace(' ', '_').replace(' ', '_')
        plot_path = os.path.join(category_dir, filename)
        plt.savefig(plot_path, dpi=300)
        plt.close()
    
    # Extend the all_correlations_list with the pairs found in this category
    all_correlations_list.extend(pairs)

def create_correlation_heatmap(corr_matrix, output_dir):
    """
    Creates and saves a static PNG and an interactive HTML correlation heatmap.
    """
    print("\n--- Generating Correlation Heatmap ---")
    
    # --- PNG Version (static) ---
    plt.figure(figsize=(24, 20))
    sns.heatmap(corr_matrix, annot=False, cmap='coolwarm', fmt=".2f")
    plt.title('Correlation Heatmap of Spatial and Global Features', fontsize=16)
    plt.xticks(rotation=90)
    plt.yticks(rotation=0)
    plt.tight_layout()
    heatmap_path_png = os.path.join(output_dir, 'correlation_heatmap.png')
    plt.savefig(heatmap_path_png, dpi=300)
    plt.close()
    print(f"  - Saved: {heatmap_path_png}")

    # --- HTML Version (interactive) ---
    coolwarm_colorscale = [
        [0.0, 'rgb(58, 79, 164)'], [0.1, 'rgb(97, 122, 188)'],
        [0.2, 'rgb(138, 165, 212)'], [0.3, 'rgb(181, 205, 232)'],
        [0.4, 'rgb(221, 236, 247)'], [0.5, 'rgb(255, 255, 255)'],
        [0.6, 'rgb(254, 223, 209)'], [0.7, 'rgb(252, 187, 163)'],
        [0.8, 'rgb(242, 146, 118)'], [0.9, 'rgb(220, 99, 77)'],
        [1.0, 'rgb(181, 43, 42)']
    ]
    fig = go.Figure(data=go.Heatmap(
        z=corr_matrix.values,
        x=corr_matrix.columns.tolist(),
        y=corr_matrix.index.tolist(),
        colorscale=coolwarm_colorscale,
        zmin=-1, zmax=1,
        hoverongaps=False,
        hovertemplate='X: %{x}<br>Y: %{y}<br>Correlation: %{z:.3f}<extra></extra>'
    ))
    fig.update_layout(
        title='Interactive Correlation Heatmap',
        width=2400, height=2000,
        xaxis_tickangle=90,
        yaxis_autorange='reversed'
    )
    heatmap_path_html = os.path.join(output_dir, 'correlation_heatmap.html')
    fig.write_html(heatmap_path_html)
    print(f"  - Saved: {heatmap_path_html}")

def save_correlation_summary_csv(all_correlations_list, output_dir):
    """
    Saves a summary of all found correlations (R, R^2, p-value) to a CSV file.
    """
    if not all_correlations_list:
        print("No correlations to save to summary CSV.")
        return

    summary_df = pd.DataFrame(all_correlations_list)
    summary_df = summary_df.sort_values(by='r_squared', ascending=False).reset_index(drop=True)
    
    csv_path = os.path.join(output_dir, 'correlation_summary.csv')
    summary_df.to_csv(csv_path, index=False)
    print(f"\nCorrelation summary saved to: {csv_path}")

def main():
    parser = argparse.ArgumentParser(description="Generate dynamic plots for spatial analysis insights based on correlation thresholds.")
    parser.add_argument('--integrated_csv', required=True, help='Path to the integrated_analysis_results.csv file.')
    parser.add_argument('--output_dir', default='analysis_plots', help='Directory to save the generated plot images.')
    parser.add_argument('--strong_threshold', type=float, default=0.7, help='Lower bound for strong correlations.')
    parser.add_argument('--moderate_lower', type=float, default=0.4, help='Lower bound for moderate correlations.')
    parser.add_argument('--moderate_upper', type=float, default=0.7, help='Upper bound for moderate correlations.')
    args = parser.parse_args()

    print(f"Loading data from: {args.integrated_csv}")
    try:
        df = pd.read_csv(args.integrated_csv)
    except FileNotFoundError:
        print(f"Error: The file was not found at {args.integrated_csv}")
        return

    os.makedirs(args.output_dir, exist_ok=True)
    print(f"Plots will be saved to: {args.output_dir}")

    # Prepare data and correlation matrix once
    # Drop columns that are identifiers or not intended to be features in regression
    cols_to_drop_from_df = [
        'id', 'condition_name', 'model_id', 'image_id', 'processing_type',
        'X1_row', 'X1_col', 'total_score',
        'original_width', 'original_height', 'upscaled_width', 'upscaled_height' # ユーザーの指示で追加
    ]
    
    # Drop columns from the original DataFrame first, then select numeric types
    df_processed = df.drop(columns=[col for col in cols_to_drop_from_df if col in df.columns], errors='ignore')
    
    # Convert 'region' to dummy variables for correlation analysis
    if 'region' in df_processed.columns:
        df_processed = pd.get_dummies(df_processed, columns=['region'], drop_first=True, dtype=float)

    df_numeric = df_processed.select_dtypes(include=np.number)
    
    # Ensure 'region' is treated as a categorical variable if it's present and numeric
    # For correlation, we might want to keep it if it's numeric, but for consistency with regression
    # where it might be handled differently or excluded, it's better to align.
    # However, for correlation, if it's numeric, it's fine to keep it.
    # The main goal here is to remove identifiers that should never be features.
    
    corr_matrix = df_numeric.corr()

    all_correlations = [] # List to collect all correlation data

    # Find and plot STRONG correlations
    find_and_plot_correlations(df, corr_matrix, args.output_dir, 
                               category_name="strong", 
                               lower_bound=args.strong_threshold, 
                               upper_bound=1.1,
                               all_correlations_list=all_correlations) # Pass list to collect data

    # Find and plot MODERATE correlations
    find_and_plot_correlations(df, corr_matrix, args.output_dir, 
                               category_name="moderate", 
                               lower_bound=args.moderate_lower, 
                               upper_bound=args.moderate_upper,
                               all_correlations_list=all_correlations) # Pass list to collect data

    # Generate the overall heatmap
    create_correlation_heatmap(corr_matrix, args.output_dir)

    # Save the summary of all correlations to CSV
    save_correlation_summary_csv(all_correlations, args.output_dir)

    print("\nAll dynamic plots generated successfully.")

if __name__ == '__main__':
    main()