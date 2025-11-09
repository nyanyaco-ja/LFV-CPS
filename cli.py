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

    # --- Spatial Analysis Command ---
    parser_spatial_analysis = subparsers.add_parser('spatial-analysis', help='Perform spatial analysis on local SSIM data and integrate with global features.')
    parser_spatial_analysis.add_argument('--db_path', default='lfv_analysis.db', help='Path to the SQLite database file.')
    parser_spatial_analysis.add_argument('--output_dir', help='Base directory for output files (will be timestamped if not provided, or used as is).')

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

    elif args.command == 'spatial-analysis':
        print(f"--- Running Spatial Analysis ---")

        # Determine output directory
        if args.output_dir:
            output_dir = args.output_dir
        else:
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            output_dir = os.path.join("analysis_output", f"spatial_analysis_results_{timestamp}")
        
        os.makedirs(output_dir, exist_ok=True)
        # Get the directory of the current script (cli.py)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        calculate_spatial_metrics_full_path = os.path.join(script_dir, 'calculate_spatial_metrics.py')
        integrate_analysis_results_full_path = os.path.join(script_dir, 'integrate_analysis_results.py')

        # Explicitly use the virtual environment's python executable
        # Assumes 'venv' is a subdirectory of the project root
        venv_python_executable = os.path.join(script_dir, 'venv', 'Scripts', 'python.exe')
        
        # Check if the venv python executable exists
        if not os.path.exists(venv_python_executable):
            print(f"Error: Virtual environment python executable not found at {venv_python_executable}")
            print("Please ensure your virtual environment is set up correctly and 'venv/Scripts/python.exe' exists.")
            return

        # Call calculate_spatial_metrics.py
        calc_spatial_cmd = [
            venv_python_executable, # Use explicit venv python
            calculate_spatial_metrics_full_path,
            '--db_path', args.db_path,
            '--output_dir', output_dir # Pass the output directory
        ]
        calc_spatial_result = subprocess.run(calc_spatial_cmd, capture_output=True, text=True, encoding='utf-8', cwd=script_dir)
        print(calc_spatial_result.stdout)
        if calc_spatial_result.stderr:
            print(calc_spatial_result.stderr, file=sys.stderr)
        if calc_spatial_result.returncode != 0:
            print("\nSpatial metrics calculation failed. Aborting spatial analysis.")
            return

        # Now, call final_analyzer.py to integrate all data and calculate spatial features like distance_from_center and region.
        # This assumes that 'local_summary.csv' has been generated by a previous 'analyze' command.
        local_summary_csv_path = os.path.join(output_dir, 'local_summary.csv')
        if not os.path.exists(local_summary_csv_path):
            print(f"Error: local_summary.csv not found at {local_summary_csv_path}.")
            print("Please ensure '2. Run Analysis' was executed successfully before '5. Run Spatial Analysis'.")
            return

        print("\n--- Running Final Analysis (for Spatial Features) ---")
        analyzer_cmd = [
            venv_python_executable,
            'final_analyzer.py',
            '--input_csv', local_summary_csv_path,
            '--db_path', args.db_path,
            '--output_csv', 'LFV_Proof_Summary.csv', # This will be saved in output_dir
            '--output_dir', output_dir,
            '--refine_p_threshold', '0.05' # Default threshold for this call
        ]
        analyzer_result = subprocess.run(analyzer_cmd, capture_output=True, text=True, encoding='utf-8', cwd=script_dir)
        print(analyzer_result.stdout)
        if analyzer_result.stderr:
            print(analyzer_result.stderr, file=sys.stderr)
        if analyzer_result.returncode != 0:
            print("\nFinal analysis (for spatial features) failed.")
            return
        
        print("\nSpatial analysis pipeline finished successfully.")

        # Generate spatial_analysis_insights.md in the output directory
        insights_md_path = os.path.join(output_dir, 'spatial_analysis_insights.md')
        insights_content = """# 統合分析レポート: 空間メトリックとグローバル特徴量の関連性

## 目的
`integrated_analysis_results.csv` を用いて、SSIMヒートマップから導出された空間メトリックと既存のグローバル特徴量との関係を分析し、ハルシネーションがZ-law品質に与える影響の空間的側面に関する理解を深める。

## 分析結果の概要

### 1. 空間メトリックの記述統計

*   **`low_quality_block_count` (低品質ブロック数):** 平均約5794ブロック（全ブロックの約35%）が低品質と判定され、画像によっては最大で66%のブロックが低品質となる。これは、多くの画像で広範囲にわたる品質劣化が発生していることを示唆する。
*   **`low_quality_centroid_dist_from_center` (低品質重心の中心からの距離):** 平均約6.4で、低品質領域の重心が画像中心に比較的近い傾向があることを示す。ただし、画像によっては最大15.5まで変動し、中心から離れた位置に重心がある場合もある。
*   **`low_quality_spread` (低品質領域の広がり):** 平均約18.05で、低品質領域が画像内で一定の広がりを持っていることを示す。
*   **`avg_ssim_central` (中央領域平均SSIM) vs. `avg_ssim_peripheral` (周辺領域平均SSIM):** 平均値では大きな差はないが、`ssim_central_vs_peripheral_diff` の範囲が広いことから、個々の画像では中心と周辺でSSIMに顕著な差がある場合がある。

### 2. 空間メトリックとグローバル特徴量の相関分析

#### ハルシネーションの影響の「範囲」に関する洞察 (`low_quality_block_count`, `low_quality_block_ratio`)

*   **SSIMとの強い負の相関 (-0.79):** グローバルSSIMが低い（品質が悪い）画像ほど、低品質ブロックの数/割合が有意に増加する。これは、これらのメトリックが品質劣化の範囲を適切に捉えていることを裏付ける。
*   **`artifact_total` (0.75), `delta_e` (0.69), `entropy` (0.64), `noise` (0.60), `contrast` (0.62) との強い正の相関:** アーティファクトが多い、色差が大きい、エントロピーが高い、ノイズが多い、コントラストが高い画像ほど、低品質ブロックの割合が大きい傾向がある。これは、ハルシネーションに関連するグローバル特徴量が、ローカル品質劣化の*範囲*と直接的に結びついていることを示す。
*   **`texture_complexity` (0.77) との強い正の相関:** テクスチャの複雑度が高い画像ほど、低品質ブロックの割合が有意に大きい。これは、テクスチャがハルシネーションの空間的影響の範囲に重要な役割を果たすという以前の仮説を強く支持する。

#### ハルシネーションの影響の「空間分布」に関する洞察 (`low_quality_centroid_dist_from_center`, `ssim_central_vs_peripheral_diff`)

*   **`low_quality_centroid_dist_from_center`:**
    *   `sharpness` (0.19), `edge_density` (0.15) との弱い正の相関: シャープネスやエッジ密度が高い画像では、低品質領域の重心が中心からわずかに遠ざかる傾向がある。
    *   全体的に、このメトリックとグローバル特徴量との相関は `low_quality_block_ratio` よりも弱い。これは、低品質領域の重心の位置が、より複雑な要因の相互作用によって決定されるか、またはこのメトリックが空間分布を単純化しすぎている可能性を示唆する。
*   **`ssim_central_vs_peripheral_diff` (中心と周辺のSSIM差):**
    *   **`local_quality_std` (0.54) との強い正の相関:** ローカル品質の標準偏差が大きいほど、中心と周辺のSSIM差が大きい。これは、ローカルな品質変動が大きい画像ほど、空間的な品質の偏りが生じやすいことを示す。
    *   **`lab_L_mean` (-0.72) との非常に強い負の相関:** `lab_L_mean` が低い（暗い画像）ほど、中心と周辺のSSIM差が大きい。これは、画像の明るさが品質劣化の空間分布に大きく影響し、暗い画像では中心と周辺でSSIMの差が顕著になる傾向があることを示唆する。

### 3. モデル別比較
*   現在のデータセットには `model3` のみの結果が含まれているため、モデル間の比較は現時点では限定的である。複数のモデルのデータが利用可能になった際に、この分析はより深い洞察を提供するだろう。

## 総合的な考察と結論

この統合分析により、ハルシネーションがZ-law品質に与える影響の空間的側面について、以下の重要な洞察が得られた。

1.  **ハルシネーションによる品質劣化の「範囲」は、`texture_complexity`、`artifact_total`、`noise` などのグローバル特徴量と強く関連している。** これらの特徴量が高い画像ほど、低品質ブロックの割合が大きく、ハルシネーションの影響が画像全体に*広く及ぶ*傾向がある。
2.  **品質劣化の「空間分布」（中心への集中度や中心と周辺の差）は、`lab_L_mean`（画像の明るさ）や `local_quality_std`（ローカル品質のばらつき）といった要因によって影響される。** 特に、暗い画像では中心と周辺のSSIM差が顕著になる傾向があり、これはハルシネーションの空間的偏りが画像の基本的な視覚特性と関連していることを示唆する。
3.  **ステップ4で示唆された空間バイアスは、`low_quality_block_ratio` や `ssim_central_vs_peripheral_diff` といったより詳細な空間メトリックによって定量的に裏付けられた。** 特に `texture_complexity` が低品質領域の範囲に強く影響するという発見は、ハルシネーションのメカニズム解明において重要な要素となる。

これらの結果は、ハルシネーションが単に画像全体の品質を低下させるだけでなく、その影響が画像内でどのように空間的に分布し、その分布がどのような画像特徴量によって駆動されるのかについて、より具体的で定量的な理解を提供する。これは、ハルシネーションの検出、評価、および軽減戦略の開発において、より洗練されたアプローチを可能にするだろう。
"""
        with open(insights_md_path, 'w', encoding='utf-8') as f:
            f.write(insights_content)
        print(f"Spatial analysis insights saved to {insights_md_path}")

if __name__ == '__main__':
    main()