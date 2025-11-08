import argparse
import pandas as pd
from database import get_db_connection

def extract_x1(conn):
    """機能A: 各画像のMin SSIMの座標(X1)を抽出する。"""
    print("Extracting X1 (Min SSIM coordinates)...")
    query = """
    SELECT 
        t1.condition_name, t1.model_id, t1.image_id, t1.processing_type, t1.row AS X1_row, t1.col AS X1_col
    FROM 
        local_analysis t1
    INNER JOIN (
        SELECT 
            condition_name, model_id, image_id, processing_type, MIN(local_ssim) AS min_ssim
        FROM 
            local_analysis
        GROUP BY 
            condition_name, model_id, image_id, processing_type
    ) t2 ON 
        t1.condition_name = t2.condition_name AND
        t1.model_id = t2.model_id AND
        t1.image_id = t2.image_id AND
        t1.processing_type = t2.processing_type AND
        t1.local_ssim = t2.min_ssim;
    """
    df = pd.read_sql_query(query, conn)
    print(f"  > Found {len(df)} X1 coordinates.")
    return df

def extract_z(conn):
    """機能B: 各画像のSSIM<0.75の割合(Z)を抽出する。"""
    print("Extracting Z (Shallow SSIM Percentage)...")
    query = """
    SELECT
        condition_name, model_id, image_id, processing_type,
        CAST(SUM(CASE WHEN local_ssim < 0.75 THEN 1 ELSE 0 END) AS REAL) / COUNT(*) AS Z_Shallow_Pct
    FROM local_analysis
    GROUP BY condition_name, model_id, image_id, processing_type;
    """
    df = pd.read_sql_query(query, conn)
    print(f"  > Calculated Z for {len(df)} images.")
    return df

def extract_global_features(conn):
    """機能C: global_analysisテーブルからすべての特徴量を抽出する。"""
    print("Extracting global features for anomaly detection...")
    query = "SELECT * FROM global_analysis;"
    df = pd.read_sql_query(query, conn)
    print(f"  > Extracted {len(df)} rows of global features.")
    return df

def main():
    parser = argparse.ArgumentParser(description="Extract summary data from the LFV-CPS database.")
    parser.add_argument('--db_path', default='lfv_analysis.db', help='Path to the SQLite database file.')
    parser.add_argument('--output_csv', default='local_summary.csv', help='Path for the output summary CSV.')
    parser.add_argument('--output_global_features_csv', default='global_features_for_anomaly.csv', help='Path for the output global features CSV for anomaly detection.')
    args = parser.parse_args()

    conn = None
    try:
        print(f"Connecting to database: {args.db_path}")
        conn = get_db_connection(args.db_path)

        print("Extracting X1 (Min SSIM coordinates)...")
        df_x1 = extract_x1(conn)
        print(f"  > Found {len(df_x1)} X1 coordinates.")

        print("Extracting Z (Shallow SSIM Percentage)...")
        df_z = extract_z(conn)
        print(f"  > Calculated Z for {len(df_z)} images.")

        print("Extracting global features for anomaly detection...")
        df_global_features = extract_global_features(conn)
        print(f"  > Extracted {len(df_global_features)} rows of global features.")

        print("Merging extracted local data...")
        df_summary = pd.merge(df_x1, df_z, on=['condition_name', 'model_id', 'image_id', 'processing_type'])
        
        df_summary.to_csv(args.output_csv, index=False)
        print(f"Successfully extracted and saved local summary data to {args.output_csv}")

        df_global_features.to_csv(args.output_global_features_csv, index=False)
        print(f"Successfully extracted and saved global features for anomaly detection to {args.output_global_features_csv}")

    except FileNotFoundError as e:
        print(f"Error: File not found - {e}", file=sys.stderr)
        sys.exit(1)
    except pd.errors.EmptyDataError:
        print("Error: No data to process in one of the dataframes.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    main()
