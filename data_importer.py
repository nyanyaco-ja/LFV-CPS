import os
import glob
import pandas as pd
from tqdm import tqdm
from database import get_db_connection

def extract_identifiers(file_path, condition_dir):
    """
    ファイルパスから識別子 (model_id, image_id, processing_type) を抽出します。
    
    パス構造の想定:
    `{condition_dir}/{model_id}/{image_id}_{...processing_type...}/p6_local_quality_data.csv`
    または
    `{condition_dir}/{image_id}_{...processing_type...}/p6_local_quality_data.csv` (この場合、model_idはcondition_nameと同じ)
    """
    condition_name = os.path.basename(os.path.normpath(condition_dir))
    try:
        relative_dir_path = os.path.relpath(os.path.dirname(file_path), condition_dir)
        path_parts = os.path.normpath(relative_dir_path).split(os.sep)
        
        if len(path_parts) == 2:
            model_id = path_parts[0]
            processing_folder = path_parts[1]
        elif len(path_parts) == 1:
            model_id = condition_name
            processing_folder = path_parts[0]
        else:
            print(f"Warning: Unexpected path structure for: {file_path}")
            return None, None, None

        id_parts = processing_folder.split('_', 1)
        if len(id_parts) == 2:
            image_id = id_parts[0]
            processing_type = id_parts[1]
            return model_id, image_id, processing_type

    except Exception as e:
        print(f"Error extracting identifiers from {file_path}: {e}")

    print(f"Warning: Could not extract identifiers from path: {file_path}")
    return None, None, None

def import_local_csvs(condition_dir, db_path):
    """指定された条件ディレクトリ内の全ローカルCSVをDBにインポート（重複チェック付き）。"""
    print(f"Starting import of local CSVs from condition directory: {condition_dir}")
    conn = get_db_connection(db_path)
    condition_name = os.path.basename(os.path.normpath(condition_dir))

    print(f"Condition name: {condition_name}")

    print("Checking for already imported data for this condition...")
    try:
        query = f"SELECT DISTINCT model_id, image_id, processing_type FROM local_analysis WHERE condition_name = '{condition_name}'"
        existing_data_df = pd.read_sql_query(query, conn)
        existing_identifiers = set(map(tuple, existing_data_df.to_numpy()))
        print(f"  > Found {len(existing_identifiers)} existing records for '{condition_name}'. They will be skipped.")
    except pd.io.sql.DatabaseError:
        print("  > No existing data found. Starting fresh import for this condition.")
        existing_identifiers = set()

    csv_files = glob.glob(os.path.join(condition_dir, '**', 'p6_local_quality_data.csv'), recursive=True)
    if not csv_files:
        print("No 'p6_local_quality_data.csv' files found.")
        conn.close()
        return

    print(f"Found {len(csv_files)} CSV files to potentially import.")

    new_imports_count = 0
    for file_path in tqdm(csv_files, desc=f"Importing for {condition_name}"):
        model_id, image_id, processing_type = extract_identifiers(file_path, condition_dir)
        
        if not all([model_id, image_id, processing_type]):
            continue

        if (model_id, image_id, processing_type) in existing_identifiers:
            continue

        try:
            df = pd.read_csv(file_path, usecols=['row', 'col', 'local_ssim'])
            df['condition_name'] = condition_name
            df['model_id'] = model_id
            df['image_id'] = image_id
            df['processing_type'] = processing_type
            df.to_sql('local_analysis', conn, if_exists='append', index=False)
            new_imports_count += 1
        except Exception as e:
            print(f"Error processing file {file_path}: {e}")
            
    conn.close()
    print(f"\nFinished importing local CSVs. Added {new_imports_count} new files for condition '{condition_name}'.")


def import_global_csv(global_csv_path, condition_name, db_path):
    """グローバルCSVを条件名付きでデータベースにインポートします。"""
    print(f"Starting import of global CSV from: {global_csv_path}")
    if not os.path.exists(global_csv_path):
        print(f"Error: Global CSV file not found at {global_csv_path}")
        return

    conn = get_db_connection(db_path)
    
    try:
        # --- 同じ条件の古いデータを削除 ---
        cursor = conn.cursor()
        cursor.execute("DELETE FROM global_analysis WHERE condition_name = ?", (condition_name,))
        conn.commit()
        print(f"Removed old global data for condition '{condition_name}'.")
        # ---------------------------

        df = pd.read_csv(global_csv_path)

        # model_idはcondition_nameから取得し、CSVのmodel列は使用しない
        if 'model' in df.columns:
            df = df.drop(columns=['model'])
        df['model_id'] = condition_name
        
        parsed_ids = df['image_id'].str.split(pat='_', n=1, expand=True)
        df['processing_type'] = parsed_ids[1]
        df['image_id'] = parsed_ids[0]

        df['condition_name'] = condition_name

        columns_to_drop = ['original_path', 'upscaled_path']
        df.drop(columns=[col for col in columns_to_drop if col in df.columns], inplace=True)
        
        df.to_sql('global_analysis', conn, if_exists='append', index=False, chunksize=1000)
        print(f"Finished importing global CSV for condition '{condition_name}'.")
    except Exception as e:
        print(f"Error importing global CSV: {e}")
    finally:
        conn.close()
