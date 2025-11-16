import sqlite3
import pandas as pd
import argparse

def export_local_metrics_to_csv(db_path, output_csv_path):
    """
    Connects to the SQLite database, reads the entire local_comparison_metrics table,
    and saves it to a CSV file.
    """
    print(f"Connecting to database at {db_path}...")
    try:
        conn = sqlite3.connect(db_path)
        
        # Check if the table exists
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='local_comparison_metrics';")
        if cursor.fetchone() is None:
            print("Error: 'local_comparison_metrics' table not found in the database.")
            print("Please run the data import script first.")
            return

        print("Reading data from 'local_comparison_metrics' table...")
        # Use pandas to read the SQL query into a DataFrame
        df = pd.read_sql_query("SELECT * FROM local_comparison_metrics", conn)

        if df.empty:
            print("Warning: The 'local_comparison_metrics' table is empty. No CSV file will be generated.")
            return

        print(f"Saving {len(df)} rows to {output_csv_path}...")
        # Save the DataFrame to a CSV file
        df.to_csv(output_csv_path, index=False)
        
        print(f"Successfully exported local metrics to: {output_csv_path}")

    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if conn:
            conn.close()
            print("Database connection closed.")

def main():
    parser = argparse.ArgumentParser(description="Export local comparison metrics from the SQLite database to a CSV file.")
    parser.add_argument('--db_path', default='ground_truth_analysis.db', help='Path to the input SQLite database file.')
    parser.add_argument('--output_csv_path', default='local_metrics_comparison.csv', help='Path for the output CSV file.')
    args = parser.parse_args()

    export_local_metrics_to_csv(args.db_path, args.output_csv_path)

if __name__ == "__main__":
    main()
