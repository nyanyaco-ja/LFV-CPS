import pandas as pd
import sqlite3

db_path = 'lfv_analysis.db'
conn = None

try:
    conn = sqlite3.connect(db_path)
    
    # Query to get min, max, and count of ssim values in the desired range
    query = """
    SELECT
        MIN(local_ssim) as min_ssim,
        MAX(local_ssim) as max_ssim,
        COUNT(CASE WHEN local_ssim >= 0.80 AND local_ssim < 0.90 THEN 1 END) as count_in_range_08_09,
        COUNT(*) as total_rows
    FROM local_analysis;
    """
    
    df_stats = pd.read_sql_query(query, conn)
    
    print("Database Stats for local_analysis.local_ssim:")
    print(df_stats.to_string(index=False))

except Exception as e:
    print(f"An error occurred: {e}")
finally:
    if conn:
        conn.close()
