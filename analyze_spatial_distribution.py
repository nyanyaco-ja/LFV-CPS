import pandas as pd
import argparse
import os

def analyze_spatial_distribution(input_csv_path, output_dir):
    """
    Analyzes the spatial distribution of difference metrics by classifying
    blocks as 'boundary' or 'center'.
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

    print("Analyzing spatial distribution (Boundary vs. Center)...")

    # Find all delta columns
    delta_columns = [col for col in df.columns if col.startswith('delta_')]
    if not delta_columns:
        print("Error: No 'delta_*' columns found in the input CSV.")
        return

    # We need to determine the grid size for each image
    # Group by image_id and model_id to handle multiple images
    grouped = df.groupby(['model_id', 'image_id'])

    all_results = []

    for (model_id, image_id), group in grouped:
        max_row = group['row'].max()
        max_col = group['col'].max()

        # Classify each block
        def classify_block(row):
            if row['row'] == 0 or row['row'] == max_row or row['col'] == 0 or row['col'] == max_col:
                return 'boundary'
            else:
                return 'center'

        group['block_type'] = group.apply(classify_block, axis=1)

        # Calculate the mean of delta metrics for boundary vs center
        spatial_analysis = group.groupby('block_type')[delta_columns].mean().reset_index()
        spatial_analysis['model_id'] = model_id
        spatial_analysis['image_id'] = image_id
        all_results.append(spatial_analysis)

    if not all_results:
        print("No data to analyze.")
        return

    # Combine results and display
    final_results_df = pd.concat(all_results, ignore_index=True)

    # Reorder columns for better readability
    id_cols = ['model_id', 'image_id', 'block_type']
    final_results_df = final_results_df[id_cols + [col for col in final_results_df.columns if col not in id_cols]]

    print("\n--- Spatial Distribution Analysis Results (Mean of Deltas) ---")
    print(final_results_df.to_string())

    # Save aggregated results (mean values)
    output_csv_path = os.path.join(output_dir, 'spatial_distribution_analysis.csv')
    print(f"\nSaving aggregated analysis results to {output_csv_path}...")
    os.makedirs(output_dir, exist_ok=True)
    final_results_df.to_csv(output_csv_path, index=False)
    print(f"Successfully saved aggregated analysis to {output_csv_path}")

    # Also save detailed block-level data with block_type classification
    print(f"\nPreparing detailed block-level data with block_type classification...")

    # Re-process the original data to add block_type to each row
    detailed_data = []
    grouped = df.groupby(['model_id', 'image_id'])

    for (model_id, image_id), group in grouped:
        max_row = group['row'].max()
        max_col = group['col'].max()

        # Classify each block
        def classify_block(row):
            if row['row'] == 0 or row['row'] == max_row or row['col'] == 0 or row['col'] == max_col:
                return 'boundary'
            else:
                return 'center'

        group_copy = group.copy()
        group_copy['block_type'] = group_copy.apply(classify_block, axis=1)
        detailed_data.append(group_copy)

    detailed_df = pd.concat(detailed_data, ignore_index=True)

    # Reorder columns for better readability
    id_cols_detailed = ['model_id', 'image_id', 'row', 'col', 'block_type']
    remaining_cols = [col for col in detailed_df.columns if col not in id_cols_detailed]
    detailed_df = detailed_df[id_cols_detailed + remaining_cols]

    # Save detailed block-level data
    detailed_csv_path = os.path.join(output_dir, 'spatial_distribution_detailed.csv')
    print(f"Saving detailed block-level data to {detailed_csv_path}...")
    detailed_df.to_csv(detailed_csv_path, index=False)
    print(f"Successfully saved detailed block-level data to {detailed_csv_path}")
    print(f"Total blocks: {len(detailed_df)}, Boundary: {(detailed_df['block_type']=='boundary').sum()}, Center: {(detailed_df['block_type']=='center').sum()}")


def main():
    parser = argparse.ArgumentParser(description="Analyze spatial distribution of difference metrics.")
    parser.add_argument('--input_csv_path', default='local_difference_metrics.csv', help='Path to the input CSV file with difference metrics.')
    parser.add_argument('--output_dir', default='.', help='Directory to save the output analysis file.')
    args = parser.parse_args()

    analyze_spatial_distribution(args.input_csv_path, args.output_dir)

if __name__ == "__main__":
    main()
