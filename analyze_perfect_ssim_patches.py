import sqlite3
import pandas as pd

db_path = 'lfv_analysis.db'
model_id_to_investigate = 'model2_main'

try:
    conn = sqlite3.connect(db_path)

    query = f"""
    SELECT image_id, row, col, local_ssim
    FROM local_analysis
    WHERE model_id = '{model_id_to_investigate}' AND local_ssim = 1.00
    """
    df_perfect_ssim_patches = pd.read_sql_query(query, conn)

    if df_perfect_ssim_patches.empty:
        print(f"No patches found with local_ssim = 1.00 for model_id = '{model_id_to_investigate}'.")
    else:
        print(f"Found {len(df_perfect_ssim_patches)} patches with local_ssim = 1.00 for model_id = '{model_id_to_investigate}'.")
        
        # Group by image_id to see which images contain these patches
        grouped_by_image = df_perfect_ssim_patches.groupby('image_id')
        
        print("\nSummary by Image_ID:")
        for image_id, group in grouped_by_image:
            print(f"  Image ID: {image_id}")
            print(f"    Number of perfect SSIM patches: {len(group)}")
            # Optionally print coordinates if there are not too many
            if len(group) <= 10: # Limit printing to avoid overwhelming output
                for _, row_data in group.iterrows():
                    print(f"      (row: {int(row_data['row'])}, col: {int(row_data['col'])})")
            else:
                print(f"      (First 10 coordinates: {[(int(r['row']), int(r['col'])) for _, r in group.head(10).iterrows()]})")
        
        print("\nFurther investigation would involve visualizing these specific patches from the original images.")

except sqlite3.Error as e:
    print(f"SQLite error: {e}")
except Exception as e:
    print(f"An unexpected error occurred: {e}")
finally:
    if conn:
        conn.close()
