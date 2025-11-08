import sqlite3
import pandas as pd
import os
from datetime import datetime
from pathlib import Path
import argparse

def main():
    parser = argparse.ArgumentParser(description="Integrate spatial metrics with global features.")
    parser.add_argument('--db_path', default='lfv_analysis.db', help='Path to the SQLite database file.')
    parser.add_argument('--output_dir', required=True, help='Directory where spatial metrics are saved and integrated results will be saved.')
    
    args = parser.parse_args()

    conn = None
    try:
        conn = sqlite3.connect(args.db_path)
        
        output_dir_path = Path(args.output_dir)
        spatial_metrics_path = output_dir_path / 'spatial_metrics_summary.csv'
        integrated_analysis_path = output_dir_path / 'integrated_analysis_results.csv'

        # 1. Load spatial metrics
        if not os.path.exists(spatial_metrics_path):
            print(f"Error: Spatial metrics summary not found at {spatial_metrics_path}")
            return
        df_spatial = pd.read_csv(spatial_metrics_path)

        # 2. Fetch global analysis data
        query_global = "SELECT condition_name, model_id, image_id, processing_type, ssim, ms_ssim, psnr, lpips, sharpness, contrast, entropy, noise, edge_density, artifact_total, delta_e, high_freq_ratio, texture_complexity, local_quality_mean, local_quality_std, local_quality_min, histogram_corr, lab_L_mean, total_score FROM global_analysis"
        df_global = pd.read_sql_query(query_global, conn)

        if df_global.empty:
            print("No data found in 'global_analysis' table.")
            return

        # 3. Merge spatial and global data
        # Ensure merge columns have consistent data types (e.g., convert to string)
        merge_cols = ['condition_name', 'model_id', 'image_id', 'processing_type']
        for col in merge_cols:
            df_global[col] = df_global[col].astype(str)
            df_spatial[col] = df_spatial[col].astype(str)
        
        # Normalize 'image_id' by removing leading zeros from df_global to match df_spatial
        df_global['image_id'] = df_global['image_id'].apply(lambda x: str(int(x)))
        
        # Debugging: Print unique values of merge columns
        # print("\n--- Debugging Merge Columns ---")
        # for col in merge_cols:
        #     print(f"df_global unique {col}: {df_global[col].unique()}")
        #     print(f"df_spatial unique {col}: {df_spatial[col].unique()}")
        # print("-----------------------------\\n")
            
        df_integrated = pd.merge(df_global, df_spatial, on=merge_cols, how='left')

        # 4. Save integrated results to CSV
        df_integrated.to_csv(integrated_analysis_path, index=False)
        print(f"Integrated analysis results saved to {integrated_analysis_path}")

    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    main()
