import pandas as pd
import numpy as np
import argparse
import time

def find_and_print_correlations(csv_path, strong_threshold=0.7, moderate_range=(0.45, 0.55)):
    """
    Calculates the correlation matrix from a CSV and prints pairs exceeding
    a strong threshold and those within a moderate range.
    """
    print(f"--- DEBUG: Script started at {time.ctime()} ---")

    print(f"DEBUG: Loading data from: {csv_path}...")
    try:
        df = pd.read_csv(csv_path)
        print("DEBUG: Data loaded successfully.")
    except FileNotFoundError:
        print(f"Error: The file was not found at {csv_path}")
        return
    except Exception as e:
        print(f"An error occurred during file loading: {e}")
        return

    # --- Data Preparation ---
    print("DEBUG: Preparing data for correlation...")
    df_numeric = df.select_dtypes(include=np.number)
    cols_to_drop = ['image_id', 'total_score']
    df_numeric = df_numeric.drop(columns=[col for col in cols_to_drop if col in df_numeric.columns], errors='ignore')
    print(f"DEBUG: Data preparation complete. Shape of numeric data: {df_numeric.shape}")
    
    print("DEBUG: Calculating correlation matrix...")
    try:
        corr_matrix = df_numeric.corr()
        print("DEBUG: Correlation matrix calculated successfully.")
    except Exception as e:
        print(f"An error occurred during correlation calculation: {e}")
        return

    # --- Find Correlated Pairs ---
    print("DEBUG: Starting to iterate through pairs...")
    strong_pairs = []
    moderate_pairs = []
    
    processed_pairs = set()
    columns = corr_matrix.columns
    total_pairs_to_check = len(columns) * (len(columns) - 1) // 2
    count = 0

    for col1 in columns:
        for col2 in columns:
            if col1 != col2 and tuple(sorted((col1, col2))) not in processed_pairs:
                # Exclude definitionally obvious pairs
                excluded_pair = tuple(sorted(('low_quality_block_count', 'low_quality_block_ratio')))
                if tuple(sorted((col1, col2))) == excluded_pair:
                    processed_pairs.add(tuple(sorted((col1, col2)))) # Mark as processed to avoid re-checking
                    continue # Skip this pair

                correlation = corr_matrix.loc[col1, col2]
                abs_correlation = abs(correlation)

                pair_info = {
                    'Pair': f"({col1}, {col2})",
                    'Correlation': correlation
                }

                if abs_correlation >= strong_threshold:
                    strong_pairs.append(pair_info)
                
                if moderate_range[0] <= abs_correlation <= moderate_range[1]:
                    moderate_pairs.append(pair_info)
                
                processed_pairs.add(tuple(sorted((col1, col2))))
    
    print(f"DEBUG: Iteration complete. Processed {count} unique pairs.")

    # --- Sort and Print Results ---
    print("DEBUG: Sorting and printing results...")
    strong_pairs.sort(key=lambda x: abs(x['Correlation']), reverse=True)
    moderate_pairs.sort(key=lambda x: abs(x['Correlation']), reverse=True)

    print("\n" + "="*50)
    print(f"Highly Correlated Pairs (Absolute Value >= {strong_threshold})")
    print("="*50)
    if strong_pairs:
        for pair in strong_pairs:
            print(f"{pair['Pair']:<70} | Correlation: {pair['Correlation']:.4f}")
    else:
        print("No pairs found with a correlation above the threshold.")

    print("\n" + "="*50)
    print(f"Moderately Correlated Pairs (Absolute Value between {moderate_range[0]} and {moderate_range[1]})")
    print("="*50)
    if moderate_pairs:
        for pair in moderate_pairs:
            print(f"{pair['Pair']:<70} | Correlation: {pair['Correlation']:.4f}")
    else:
        print("No pairs found within the moderate correlation range.")
    print("="*50)
    print(f"--- DEBUG: Script finished at {time.ctime()} ---")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Find and list strongly and moderately correlated feature pairs from a CSV file.")
    parser.add_argument(
        '--integrated_csv',
        required=True,
        help='Path to the integrated_analysis_results.csv file.'
    )
    args = parser.parse_args()
    find_and_print_correlations(args.integrated_csv)
