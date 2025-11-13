import os
import pandas as pd
import glob
import sys
import datetime
from collections import defaultdict

def extract_significant_factors(root_dir):
    """
    Finds all regression detail CSVs, and for each, extracts rows
    with a p-value less than 0.05. It returns a dictionary of DataFrames,
    keyed by model name.
    """
    model_results_dfs = defaultdict(list)
    search_pattern = os.path.join(root_dir, 'analysis_results_*', '**', '*_regression_details.csv')
    
    for csv_file in glob.glob(search_pattern, recursive=True):
        try:
            parts = csv_file.split(os.sep)
            model_name = "Unknown"
            # Heuristic to find a descriptive model name from the path
            for i, part in enumerate(reversed(parts)):
                if part.startswith('model_'):
                    file_base_name = os.path.basename(csv_file).replace('_regression_details.csv', '')
                    model_name = f"{part}/{file_base_name}"
                    break
            
            df = pd.read_csv(csv_file, index_col=0)
            
            if 'p_value' in df.columns:
                significant_df = df[(df['p_value'] < 0.05) & (df.index != 'const')]
                if not significant_df.empty:
                    model_results_dfs[model_name].append(significant_df)

        except Exception as e:
            print(f"Error processing file {csv_file}: {e}", file=sys.stderr)
            
    # Consolidate DataFrames for each model and remove duplicates
    final_model_dfs = {}
    for name, dfs in model_results_dfs.items():
        if dfs:
            consolidated = pd.concat(dfs)
            final_model_dfs[name] = consolidated[~consolidated.index.duplicated(keep='first')]

    return final_model_dfs

def format_results_to_string(model_dfs):
    """
    Formats the dictionary of DataFrames into a human-readable string.
    """
    output = "Significant Factor Analysis (p < 0.05)\n\n"
    if not model_dfs:
        output += "No significant factors found across all models.\n"
        return output

    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', 1000)

    for model_name, df in sorted(model_dfs.items()):
        output += f"==================================================\n"
        output += f" Model: {model_name}\n"
        output += f"==================================================\n"
        output += df.to_string()
        output += "\n\n\n"
        
    return output

def create_consolidated_dataframe(model_dfs):
    """
    Converts the dictionary of DataFrames into a single, consolidated DataFrame
    with 'model_name', 'model_type', and 'factor_name' columns.
    """
    if not model_dfs:
        return None
    
    all_rows = []
    for model_name, df in model_dfs.items():
        df_copy = df.copy()
        
        # Determine model type
        if 'nonlinear' in model_name:
            model_type = 'nonlinear'
        elif 'linear' in model_name:
            model_type = 'linear'
        else:
            model_type = 'unknown'
            
        df_copy['model_name'] = model_name
        df_copy['model_type'] = model_type
        df_copy['factor_name'] = df_copy.index
        all_rows.append(df_copy)
        
    if not all_rows:
        return None
        
    consolidated_df = pd.concat(all_rows, ignore_index=True)
    
    # Reorder columns
    cols = consolidated_df.columns.tolist()
    cols.insert(0, cols.pop(cols.index('model_name')))
    cols.insert(1, cols.pop(cols.index('model_type')))
    cols.insert(2, cols.pop(cols.index('factor_name')))
    consolidated_df = consolidated_df[cols]
    
    return consolidated_df

if __name__ == '__main__':
    import argparse # argparse をインポート

    parser = argparse.ArgumentParser(description="Extract significant factors from regression analysis results.")
    parser.add_argument('--base_analysis_dir', type=str, help='Base directory to save the summary (e.g., analysis_results_YYYYMMDD_HHMMSS). If not specified, the latest analysis results directory will be used as output base.')
    args = parser.parse_args()

    project_root = os.getcwd()
    
    # Determine the output directory
    output_base_dir = None
    if args.base_analysis_dir:
        output_base_dir = args.base_analysis_dir
        # Ensure the specified directory exists
        os.makedirs(output_base_dir, exist_ok=True)
    else:
        # If no base_analysis_dir is specified, find the latest analysis results directory
        list_of_dirs = glob.glob(os.path.join(project_root, 'analysis_results_*/'))
        if list_of_dirs:
            output_base_dir = max(list_of_dirs, key=os.path.getmtime)
            print(f"Info: No --base_analysis_dir specified. Automatically selected the latest analysis directory for output: {output_base_dir}")
        else:
            # If no analysis dir exists, create a new one for output
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            output_base_dir = os.path.join(project_root, f"analysis_results_{timestamp}")
            os.makedirs(output_base_dir, exist_ok=True)
            print(f"Info: No analysis results directories found. Creating new one for output: {output_base_dir}")

    # --- Main logic ---
    # extract_significant_factors searches for regression details across all analysis_results_* directories
    # within the project_root, not just a single base_analysis_dir.
    model_dataframes = extract_significant_factors(project_root) 
    
    # --- Save TXT file ---
    txt_output_path = os.path.join(output_base_dir, 'significant_factors_summary.txt')
    formatted_txt = format_results_to_string(model_dataframes)
    try:
        with open(txt_output_path, 'w', encoding='utf-8') as f:
            f.write(formatted_txt)
        print(f"Success: Human-readable summary saved to:\n{txt_output_path}")
    except Exception as e:
        print(f"Error: Failed to write TXT summary to {txt_output_path}\n{e}", file=sys.stderr)

    # --- Save CSV file ---
    csv_output_path = os.path.join(output_base_dir, 'significant_factors_summary.csv')
    consolidated_df = create_consolidated_dataframe(model_dataframes)
    if consolidated_df is not None:
        try:
            consolidated_df.to_csv(csv_output_path, index=False, encoding='utf-8')
            print(f"Success: Machine-readable CSV summary saved to:\n{csv_output_path}")
        except Exception as e:
            print(f"Error: Failed to write CSV summary to {csv_output_path}\n{e}", file=sys.stderr)
    else:
        # Create an empty file with header if no significant results are found
        try:
            with open(csv_output_path, 'w', encoding='utf-8') as f:
                # Define a potential header, can be improved
                f.write('model_name,model_type,factor_name,Coefficient,Std_Error,t_value,p_value,[0.025,0.975]\n')
            print(f"Info: No significant factors found. Empty CSV summary created at:\n{csv_output_path}")
        except Exception as e:
            print(f"Error: Failed to write empty CSV summary to {csv_output_path}\n{e}", file=sys.stderr)