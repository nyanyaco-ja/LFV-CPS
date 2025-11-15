import sqlite3

db_path = 'lfv_analysis.db'

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(global_analysis);")
    schema = cursor.fetchall()

    for col_info in schema:
        print(col_info)

except sqlite3.Error as e:
    print(f"SQLite error: {e}")
finally:
    if conn:
        conn.close()
