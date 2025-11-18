import sqlite3
import pandas as pd
import argparse

def export_local_metrics_to_csv(db_path, output_csv_path, chunk_size=100000):
    """
    Connects to the SQLite database, reads the local_comparison_metrics table in chunks,
    and saves it to a CSV file. Uses chunk-based processing to handle large datasets efficiently.

    Args:
        db_path: Path to the SQLite database
        output_csv_path: Path for the output CSV file
        chunk_size: Number of rows to process at a time (default: 100,000)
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

        # Get total row count for progress tracking
        cursor.execute("SELECT COUNT(*) FROM local_comparison_metrics")
        total_rows = cursor.fetchone()[0]

        if total_rows == 0:
            print("Warning: The 'local_comparison_metrics' table is empty. No CSV file will be generated.")
            return

        print(f"Total rows to export: {total_rows:,}")
        print(f"Processing in chunks of {chunk_size:,} rows...")

        # Read and write data in chunks
        first_chunk = True
        rows_processed = 0

        for chunk in pd.read_sql_query("SELECT * FROM local_comparison_metrics", conn, chunksize=chunk_size):
            # Write header only for the first chunk, append for subsequent chunks
            chunk.to_csv(output_csv_path, mode='w' if first_chunk else 'a',
                        header=first_chunk, index=False)
            first_chunk = False

            rows_processed += len(chunk)
            progress = (rows_processed / total_rows) * 100
            print(f"Progress: {rows_processed:,} / {total_rows:,} rows ({progress:.1f}%)")

        print(f"\nSuccessfully exported {rows_processed:,} rows to: {output_csv_path}")

    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if conn:
            conn.close()
            print("Database connection closed.")

def main():
    parser = argparse.ArgumentParser(description="Export local comparison metrics from the SQLite database to a CSV file using chunk-based processing.")
    parser.add_argument('--db_path', default='ground_truth_analysis.db', help='Path to the input SQLite database file.')
    parser.add_argument('--output_csv_path', default='local_metrics_comparison.csv', help='Path for the output CSV file.')
    parser.add_argument('--chunk_size', type=int, default=100000, help='Number of rows to process at a time (default: 100,000).')
    args = parser.parse_args()

    export_local_metrics_to_csv(args.db_path, args.output_csv_path, args.chunk_size)

if __name__ == "__main__":
    main()
