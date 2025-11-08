import argparse
import os
import subprocess
import sys
import datetime
from database import create_tables, get_db_connection
from data_importer import import_local_csvs, import_global_csv
from anomaly_detector import detect_anomalies # Import the new module

def main():
    parser = argparse.ArgumentParser(description="LFV-CPS: AI Forgery Proof System")
    subparsers = parser.add_subparsers(dest='command', required=True, help='Available commands')

    # --- Import Command ---
    parser_import = subparsers.add_parser('import', help='Import data from CSV files into the database.')
    parser_import.add_argument('--local_root_dir', required=True, help='Root directory containing local CSV files.')
    parser_import.add_argument('--global_csv_path', required=True, help='Path to the global CSV file.')
    parser_import.add_argument('--db_path', default='lfv_analysis.db', help='Path to the SQLite database file.')

    # --- Analyze Command (to be implemented) ---
    parser_analyze = subparsers.add_parser('analyze', help='Run analysis on the database.')
    parser_analyze.add_argument('--db_path', default='lfv_analysis.db', help='Path to the SQLite database file.')
    parser_analyze.add_argument('--output_csv', default='LFV_Proof_Summary.csv', help='Path for the output summary CSV.')
    parser_analyze.add_argument('--output_dir', help='Base directory for output files (will be timestamped).')
    parser_analyze.add_argument('--refine_p_threshold', type=float, default=0.05, help='P-value threshold for selecting significant factors in refined models.')
    parser_analyze.add_argument('--output_global_features_csv', default='global_features_for_anomaly.csv', help='Path for the output global features CSV for anomaly detection.')

    # --- PDP Threshold Analyze Command ---
    parser_pdp_threshold = subparsers.add_parser('pdp_threshold_analyze', help='Analyze PDP CSVs for significant thresholds.')
    parser_pdp_threshold.add_argument('--pdp_csv_dir', required=True, help='Directory containing PDP CSV files (e.g., analysis_results_YYYYMMDD_HHMMSS/model_model3/pdp_plots/).')
    parser_pdp_threshold.add_argument('--output_dir', help='Directory to save threshold analysis results. Defaults to a timestamped subdirectory within pdp_csv_dir.')
    parser_pdp_threshold.add_argument('--threshold_sensitivity', type=float, default=0.01, help='Sensitivity for threshold detection (e.g., minimum absolute slope change to consider).')

    # --- Feature Ranking Command ---
    parser_rank_features = subparsers.add_parser('rank_features', help='Generate a ranking table for features based on PDP threshold analysis.')
    parser_rank_features.add_argument('--base_analysis_dir', required=True, help='Path to the base analysis results directory (e.g., analysis_results_YYYYMMDD_HHMMSS/model_model3/).')
    parser_rank_features.add_argument('--output_csv', help='Path to save the generated feature ranking CSV table. Defaults to a timestamped file in the threshold_results directory.')
    parser_rank_features.add_argument('--p_value_threshold', type=float, default=None, help='P-value threshold for filtering features. Only features with p-value less than this threshold will be included in the ranking.')

    # --- Anomaly Detection Command ---
    parser_detect_anomalies = subparsers.add_parser('detect_anomalies', help='Detect anomalies in feature data based on ranking rules.')
    parser_detect_anomalies.add_argument('--ranking_csv_path', required=True, help='Path to the feature ranking CSV (e.g., p-value filtered).')
    parser_detect_anomalies.add_argument('--feature_data_path', required=True, help='Path to a CSV containing feature data for images to analyze.')
    parser_detect_anomalies.add_argument('--output_csv', help='Path to save the anomaly detection results. Defaults to a timestamped file.')

    args = parser.parse_args()

    if args.command == 'import':
        print(f"Database will be created at: {args.db_path}")
        # データベースとテーブルをセットアップ
        conn = get_db_connection(args.db_path)
        create_tables(conn)
        conn.close()
        
        # データのインポートを実行
        import_local_csvs(args.local_root_dir, args.db_path)
        condition_name = os.path.basename(os.path.normpath(args.local_root_dir))
        import_global_csv(args.global_csv_path, condition_name, args.db_path)
        
        print("\nData import process finished.")

    elif args.command == 'analyze':
        # Create a timestamped output directory
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        if args.output_dir:
            base_output_dir = args.output_dir
        else:
            base_output_dir = "."
        output_dir = os.path.join(base_output_dir, f"analysis_results_{timestamp}")
        os.makedirs(output_dir, exist_ok=True)
        print(f"Output will be saved in: {output_dir}/")

        local_summary_csv_path = os.path.join(output_dir, 'local_summary.csv')
        global_features_csv_path = os.path.join(output_dir, args.output_global_features_csv)
        
        print("--- Step 1: Running Data Extraction (Local Summary & Global Features) ---")
        extractor_cmd = [
            sys.executable,
            'data_extractor.py',
            '--db_path', args.db_path,
            '--output_csv', local_summary_csv_path,
            '--output_global_features_csv', global_features_csv_path
        ]
        extractor_result = subprocess.run(extractor_cmd, capture_output=True, text=True, encoding='utf-8')
        
        print(extractor_result.stdout)
        if extractor_result.stderr:
            print(extractor_result.stderr, file=sys.stderr)

        if extractor_result.returncode != 0:
            print("\nData extraction failed. Aborting analysis.")
            return

        print("\n--- Step 2: Running Final Analysis ---")
        analyzer_cmd = [
            sys.executable,
            'final_analyzer.py',
            '--input_csv', local_summary_csv_path,
            '--db_path', args.db_path,
            '--output_csv', args.output_csv,
            '--output_dir', output_dir,
            '--refine_p_threshold', str(args.refine_p_threshold)
        ]
        # Using subprocess.run to execute the script
        analyzer_result = subprocess.run(analyzer_cmd, capture_output=True, text=True, encoding='utf-8')

        print(analyzer_result.stdout)
        if analyzer_result.stderr:
            print(analyzer_result.stderr, file=sys.stderr)

        if analyzer_result.returncode != 0:
            print("\nFinal analysis failed.")
            return
            
        print("\nAnalysis pipeline finished successfully.")

    elif args.command == 'pdp_threshold_analyze':
        print(f"--- Running PDP Threshold Analysis ---")
        
        # Determine output directory
        if args.output_dir:
            threshold_output_dir = args.output_dir
        else:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            threshold_output_dir = os.path.join(args.pdp_csv_dir, f"threshold_analysis_{timestamp}")
        
        os.makedirs(threshold_output_dir, exist_ok=True)
        print(f"Threshold analysis results will be saved in: {threshold_output_dir}/")

        threshold_analyzer_cmd = [
            sys.executable,
            'pdp_threshold_analyzer.py',
            '--input_dir', args.pdp_csv_dir,
            '--output_dir', threshold_output_dir,
            '--threshold_sensitivity', str(args.threshold_sensitivity)
        ]

        threshold_analyzer_result = subprocess.run(threshold_analyzer_cmd, capture_output=True, text=True, encoding='utf-8')

        print(threshold_analyzer_result.stdout)
        if threshold_analyzer_result.stderr:
            print(threshold_analyzer_result.stderr, file=sys.stderr)

        if threshold_analyzer_result.returncode != 0:
            print("\nPDP threshold analysis failed.")
            return
        
        print("\nPDP threshold analysis finished successfully.")

    elif args.command == 'rank_features':
        print(f"--- Generating Feature Ranking Table ---")

        # Determine output CSV path
        if args.output_csv:
            ranking_output_csv = args.output_csv
        else:
            # Default to saving in the threshold_results directory, with a timestamp
            ranking_output_dir = os.path.join(args.base_analysis_dir, 'model_model3', 'threshold_results')
            os.makedirs(ranking_output_dir, exist_ok=True)
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            ranking_output_csv = os.path.join(ranking_output_dir, f"feature_ranking_{timestamp}.csv")
        
        ranker_cmd = [
            sys.executable,
            'feature_ranker.py',
            '--base_analysis_dir', args.base_analysis_dir,
            '--output_csv', ranking_output_csv
        ]
        if args.p_value_threshold is not None:
            ranker_cmd.extend(['--p_value_threshold', str(args.p_value_threshold)])

        ranker_result = subprocess.run(ranker_cmd, capture_output=True, text=True, encoding='utf-8')

        print(ranker_result.stdout)
        if ranker_result.stderr:
            print(ranker_result.stderr, file=sys.stderr)

        if ranker_result.returncode != 0:
            print("\nFeature ranking failed.")
            return
        
        print("\nFeature ranking finished successfully.")

    elif args.command == 'detect_anomalies':
        print(f"--- Running Anomaly Detection ---")

        # Determine output CSV path
        if args.output_csv:
            anomaly_output_csv = args.output_csv
        else:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            anomaly_output_csv = f"anomaly_results_{timestamp}.csv"
        
        # Call the detect_anomalies function from anomaly_detector.py
        detect_anomalies(args.ranking_csv_path, args.feature_data_path, anomaly_output_csv)
        
        print("\nAnomaly detection finished successfully.")

if __name__ == '__main__':
    main()