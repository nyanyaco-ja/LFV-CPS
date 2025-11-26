import tkinter as tk
from tkinter import filedialog, scrolledtext, ttk
import subprocess
import threading
import os
import sys
import glob
import datetime

class AnalysisModel:
    def __init__(self, log_callback):
        self.log_message = log_callback
        # Model-specific variables and state can go here
        self.db_path = None # Will be set by the GUI
        self.local_dir = None
        self.global_csv = None
        self.p_value_threshold = None
        self.ranking_csv_path = None
        self.feature_data_path = None
        self.integrated_csv = None
        self.strong_corr_threshold = None
        self.moderate_corr_lower = None
        self.moderate_corr_upper = None
        self.hierarchical_output_base_dir = "hierarchical_analysis_results"
        self.current_hierarchical_output_dir = None
        self.comprehensive_analysis_dir = None # For comprehensive analysis
        self.latest_analysis_dir = None # To store the latest analysis directory for spatial analysis
        self.current_ground_truth_output_dir = None # To store the current ground truth analysis output directory

    def set_parameters(self, params):
        # Update model parameters from GUI
        self.db_path = params.get('db_path')
        self.local_dir = params.get('local_dir')
        self.global_csv = params.get('global_csv')
        self.p_value_threshold = params.get('p_value_threshold')
        self.ranking_csv_path = params.get('ranking_csv_path')
        self.feature_data_path = params.get('feature_data_path')
        self.integrated_csv = params.get('integrated_csv')
        self.strong_corr_threshold = params.get('strong_corr_threshold')
        self.moderate_corr_lower = params.get('moderate_corr_lower')
        self.moderate_corr_upper = params.get('moderate_corr_upper')
        self.comprehensive_analysis_dir = params.get('comprehensive_analysis_dir')
        self.current_hierarchical_output_dir = params.get('current_hierarchical_output_dir', self.current_hierarchical_output_dir)
        self.ground_truth_root_dir = params.get('ground_truth_root_dir')
        self.ground_truth_db_path = params.get('ground_truth_db_path')
        self.ground_truth_comparison_csv_path = params.get('ground_truth_comparison_csv_path')
        self.local_metrics_comparison_csv_path = params.get('local_metrics_comparison_csv_path')
        self.current_ground_truth_output_dir = params.get('current_ground_truth_output_dir', self.current_ground_truth_output_dir)
        self.lfv_ssim_threshold = params.get('lfv_ssim_threshold')
        self.lfv_artifact_threshold = params.get('lfv_artifact_threshold')
        self.lfv_noise_threshold = params.get('lfv_noise_threshold')
        self.lfv_texture_threshold = params.get('lfv_texture_threshold')
        self.lfv_sharpness_threshold = params.get('lfv_sharpness_threshold')
        self.lfv_edges_threshold = params.get('lfv_edges_threshold')

    def _run_command_internal(self, cmd):
        self.log_message(f"Running command: {' '.join(cmd)}\n")
        print(f"DEBUG: Running command: {' '.join(cmd)}\n") # デバッグ用
        try:
            env = os.environ.copy()
            env['PYTHONIOENCODING'] = 'utf-8'
            creation_flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', creationflags=creation_flags, env=env)
            output_lines = []
            for line in iter(process.stdout.readline, ''):
                self.log_message(line)
                print(f"DEBUG: {line}", end='') # デバッグ用
                output_lines.append(line)
            process.stdout.close()
            process.wait()
            return process.returncode, output_lines
        except Exception as e:
            self.log_message(f"\nError executing command: {e}\n")
            print(f"DEBUG: Error executing command: {e}\n") # デバッグ用
            return 1, []

    def run_import_analysis(self):
        cmd = [sys.executable, 'cli.py', 'import', '--local_root_dir', self.local_dir, '--global_csv_path', self.global_csv, '--db_path', self.db_path]
        return self._run_command_internal(cmd)

    def run_main_analysis(self):
        cmd = [sys.executable, 'cli.py', 'analyze', '--db_path', self.db_path, '--output_csv', 'LFV_Proof_Summary.csv']
        return self._run_command_internal(cmd)

    def run_pdp_threshold_analysis_model(self):
        list_of_dirs = glob.glob('analysis_results_*/')
        if not list_of_dirs:
            self.log_message("Error: No analysis results directories found. Please run 'Run Analysis' first.\n")
            return 1, []
        latest_analysis_dir = max(list_of_dirs, key=os.path.getmtime)
        
        model_dirs = glob.glob(os.path.join(latest_analysis_dir, 'model_*'))
        if not model_dirs:
            self.log_message(f"Error: No model directories (e.g., 'model_model3') found in {latest_analysis_dir}.\n")
            return 1, []
        
        target_model_dir = model_dirs[0]
        self.log_message(f"Found model directory to analyze: {os.path.basename(target_model_dir)}\n")

        pdp_csv_dir = os.path.join(target_model_dir, 'pdp_plots')
        if not os.path.exists(pdp_csv_dir):
            self.log_message(f"Error: PDP CSV directory not found: {pdp_csv_dir}. Please ensure analysis ran successfully.\n")
            return 1, []
        threshold_output_dir = os.path.join(target_model_dir, 'threshold_results')
        os.makedirs(threshold_output_dir, exist_ok=True)
        cmd = [sys.executable, 'cli.py', 'pdp_threshold_analyze', '--pdp_csv_dir', pdp_csv_dir, '--output_dir', threshold_output_dir]
        return self._run_command_internal(cmd)

    def run_feature_ranking_model(self):
        list_of_dirs = glob.glob('analysis_results_*/')
        if not list_of_dirs:
            self.log_message("Error: No analysis results directories found. Please run 'Run Analysis' first.\n")
            return 1, []
        latest_analysis_dir = max(list_of_dirs, key=os.path.getmtime)

        model_dirs = glob.glob(os.path.join(latest_analysis_dir, 'model_*'))
        if not model_dirs:
            self.log_message(f"Error: No model directories found in {latest_analysis_dir} for feature ranking.\n")
            return 1, []
        
        target_model_dir = model_dirs[0]
        self.log_message(f"Using model directory for ranking: {os.path.basename(target_model_dir)}\n")

        cmd = [sys.executable, 'cli.py', 'rank_features', '--base_analysis_dir', target_model_dir]
        if self.p_value_threshold is not None and self.p_value_threshold >= 0 and self.p_value_threshold <= 1:
            cmd.extend(['--p_value_threshold', str(self.p_value_threshold)])
        return self._run_command_internal(cmd)

    def run_anomaly_detection_model(self):
        if not self.ranking_csv_path or not self.feature_data_path:
            self.log_message("Error: Please select both Feature Ranking and Feature Data CSVs.\n")
            return 1, []
        list_of_dirs = glob.glob('analysis_results_*/')
        if not list_of_dirs:
            self.log_message("Error: No analysis results directories found. Please run 'Run Analysis' first.\n")
            return 1, []
        latest_analysis_dir = max(list_of_dirs, key=os.path.getmtime)
        anomaly_output_dir = os.path.join(latest_analysis_dir, 'anomaly_results')
        os.makedirs(anomaly_output_dir, exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        output_csv_name = os.path.join(anomaly_output_dir, f"anomaly_results_{timestamp}.csv")
        cmd = [sys.executable, 'cli.py', 'detect_anomalies', '--ranking_csv_path', self.ranking_csv_path, '--feature_data_path', self.feature_data_path, '--output_csv', output_csv_name]
        return self._run_command_internal(cmd)

    def run_spatial_analysis_model(self):
        list_of_dirs = glob.glob('analysis_results_*/')
        if not list_of_dirs:
            self.log_message("Error: No analysis results directories found. Please run 'Run Analysis' first.\n")
            return 1, []
        latest_analysis_dir = max(list_of_dirs, key=os.path.getmtime)
        cmd = [sys.executable, 'cli.py', 'spatial-analysis', '--db_path', self.db_path, '--output_dir', latest_analysis_dir]
        return self._run_command_internal(cmd)

    def run_visualize_insights_model(self):
        if not self.integrated_csv:
            self.log_message("Error: Please select an 'Integrated CSV for Viz' first.\n")
            return 1, []
        output_dir = os.path.join(os.path.dirname(self.integrated_csv), 'spatial_insight_plots')
        cmd = [
            sys.executable, 'visualize_spatial_insights.py',
            '--integrated_csv', self.integrated_csv,
            '--output_dir', output_dir,
            '--strong_threshold', str(self.strong_corr_threshold),
            '--moderate_lower', str(self.moderate_corr_lower),
            '--moderate_upper', str(self.moderate_corr_upper)
        ]
        return self._run_command_internal(cmd)

    def run_find_correlations_model(self):
        if not self.integrated_csv:
            self.log_message("Error: Please select an 'Integrated CSV for Viz' first.\n")
            return 1, []
        venv_python_executable = os.path.join(os.path.dirname(sys.executable), '..', 'python.exe')
        if not os.path.exists(venv_python_executable):
             venv_python_executable = sys.executable
        cmd = [venv_python_executable, 'find_strong_correlations.py', '--integrated_csv', self.integrated_csv]
        return self._run_command_internal(cmd)

    def run_comprehensive_multivariate_analysis_model(self):
        base_dir = self.comprehensive_analysis_dir

        if base_dir and os.path.isdir(base_dir):
            latest_analysis_dir = base_dir
            self.log_message(f"Info: Using user-selected analysis directory: {latest_analysis_dir}\n")
        else:
            self.log_message("Info: No directory selected. Searching for the latest analysis directory...\n")
            list_of_dirs = glob.glob('analysis_results_*/')
            if not list_of_dirs:
                self.log_message("Error: No analysis results directories found. Please run 'Run Analysis' first.\n")
                return 1, []
            latest_analysis_dir = max(list_of_dirs, key=os.path.getmtime)
            self.log_message(f"Info: Automatically selected the latest analysis directory: {latest_analysis_dir}\n")

        cmd = [
            sys.executable, 'run_comprehensive_multivariate_analysis.py',
            '--base_analysis_dir', latest_analysis_dir,
            '--db_path', self.db_path
        ]
        return self._run_command_internal(cmd)

    def run_find_significant_regressions_model(self):
        selected_dir = self.comprehensive_analysis_dir
        
        cmd = [sys.executable, 'extract_significant_factors.py']
        
        if selected_dir and os.path.isdir(selected_dir):
            cmd.extend(['--base_analysis_dir', selected_dir])
            self.log_message(f"Info: Using selected directory for significant factor extraction: {selected_dir}\n")
        else:
            self.log_message("Info: No specific directory selected for significant factor extraction. 'extract_significant_factors.py' will automatically find the latest.\n")

        return self._run_command_internal(cmd)

    def run_ground_truth_import(self):
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = f"ground_truth_analysis_{timestamp}"
        os.makedirs(output_dir, exist_ok=True)
        self.current_ground_truth_output_dir = output_dir
        db_path_in_dir = os.path.join(output_dir, os.path.basename(self.ground_truth_db_path))
        self.log_message(f"Creating ground truth analysis output directory: {output_dir}\n")
        cmd = [sys.executable, 'import_ground_truth_data.py', '--root_dir', self.ground_truth_root_dir, '--db_path', db_path_in_dir]
        return self._run_command_internal(cmd)

    def run_create_comparison_csv_model(self):
        if not self.current_ground_truth_output_dir:
            self.log_message("Error: Ground truth import not run or output directory not set.\n")
            return 1, []
        output_csv_path_in_dir = os.path.join(self.current_ground_truth_output_dir, os.path.basename(self.ground_truth_comparison_csv_path))
        cmd = [sys.executable, 'create_comparison_csv.py', '--db_path', self.ground_truth_db_path, '--output_csv_path', output_csv_path_in_dir]
        return self._run_command_internal(cmd)

    def run_export_local_metrics_model(self):
        if not self.current_ground_truth_output_dir:
            self.log_message("Error: Ground truth import not run or output directory not set.\n")
            return 1, []
        output_csv_path_in_dir = os.path.join(self.current_ground_truth_output_dir, os.path.basename(self.local_metrics_comparison_csv_path))
        cmd = [sys.executable, 'export_local_metrics.py', '--db_path', self.ground_truth_db_path, '--output_csv_path', output_csv_path_in_dir]
        return self._run_command_internal(cmd)

    def run_spatial_distribution_analysis_model(self):
        if not self.current_ground_truth_output_dir:
            self.log_message("Error: Ground truth import not run or output directory not set.\n")
            return 1, []
        output_dir = self.current_ground_truth_output_dir
        self.log_message(f"Using ground truth analysis output directory: {output_dir}\n")

        # Determine database path from output directory
        db_path = os.path.join(output_dir, 'ground_truth_analysis.db')
        if not os.path.exists(db_path):
            self.log_message(f"Error: Database not found at {db_path}\n")
            return 1, []

        # NEW: SQLite-based approach - optionally export detailed CSV
        # Calculates difference metrics and spatial distribution directly from database
        export_detailed = getattr(self, 'export_detailed_csv_flag', False)

        if export_detailed:
            self.log_message(f"Analyzing spatial distribution (with detailed CSV export ~20GB)...\n")
            cmd = [sys.executable, 'analyze_spatial_distribution_db.py',
                   '--db_path', db_path,
                   '--output_dir', output_dir,
                   '--export_detailed_csv']
        else:
            self.log_message(f"Analyzing spatial distribution (aggregated only, memory-efficient)...\n")
            cmd = [sys.executable, 'analyze_spatial_distribution_db.py',
                   '--db_path', db_path,
                   '--output_dir', output_dir]

        return self._run_command_internal(cmd)

    def run_extract_lfv_model(self):
        """LFVブロック抽出を実行（SQLiteベース優先）"""
        if not self.current_ground_truth_output_dir:
            self.log_message("Error: Ground truth analysis directory not set.\n")
            return 1, []

        output_dir = self.current_ground_truth_output_dir
        db_path = os.path.join(output_dir, 'ground_truth_analysis.db')
        input_csv = os.path.join(output_dir, 'spatial_distribution_detailed.csv')

        # Determine which method to use
        if os.path.exists(db_path):
            # Use SQLite-based approach (recommended)
            self.log_message(f"Using ground truth analysis output directory: {output_dir}\n")
            self.log_message(f"Extracting LFV blocks directly from database (memory-efficient)...\n")

            cmd = [
                sys.executable, 'extract_lfv_blocks_db.py',
                '--db_path', db_path,
                '--output_dir', output_dir,
                '--ssim_threshold', str(self.lfv_ssim_threshold),
                '--artifact_threshold', str(self.lfv_artifact_threshold),
                '--noise_threshold', str(self.lfv_noise_threshold),
                '--texture_threshold', str(self.lfv_texture_threshold),
                '--sharpness_threshold', str(self.lfv_sharpness_threshold),
                '--edges_threshold', str(self.lfv_edges_threshold)
            ]
        elif os.path.exists(input_csv):
            # Fallback to CSV-based approach
            self.log_message(f"Using ground truth analysis output directory: {output_dir}\n")
            self.log_message(f"Extracting LFV blocks from CSV: {input_csv}\n")

            cmd = [
                sys.executable, 'extract_lfv_blocks.py',
                '--input_csv_path', input_csv,
                '--output_dir', output_dir,
                '--ssim_threshold', str(self.lfv_ssim_threshold),
                '--artifact_threshold', str(self.lfv_artifact_threshold),
                '--noise_threshold', str(self.lfv_noise_threshold),
                '--texture_threshold', str(self.lfv_texture_threshold),
                '--sharpness_threshold', str(self.lfv_sharpness_threshold),
                '--edges_threshold', str(self.lfv_edges_threshold)
            ]
        else:
            self.log_message(f"Error: Neither database nor CSV found.\n")
            self.log_message(f"  Database: {db_path}\n")
            self.log_message(f"  CSV: {input_csv}\n")
            self.log_message("Please run 'Spatial Distribution Analysis' first.\n")
            return 1, []

        return self._run_command_internal(cmd)

    def run_analyze_lfv_results_model(self):
        """LFV分析結果の可視化とレポート生成を実行"""
        if not self.current_ground_truth_output_dir:
            self.log_message("Error: Ground truth analysis directory not set.\n")
            return 1, []

        output_dir = self.current_ground_truth_output_dir
        lfv_blocks_csv = os.path.join(output_dir, 'lfv_blocks.csv')
        lfv_summary_csv = os.path.join(output_dir, 'lfv_summary.csv')
        lfv_by_image_csv = os.path.join(output_dir, 'lfv_by_image.csv')

        # ファイルの存在確認
        if not os.path.exists(lfv_blocks_csv):
            self.log_message(f"Error: {lfv_blocks_csv} not found.\n")
            self.log_message("Please run 'LFV Block Extraction' first.\n")
            return 1, []

        self.log_message(f"Using ground truth analysis output directory: {output_dir}\n")
        self.log_message(f"Input files:\n")
        self.log_message(f"  - {lfv_blocks_csv}\n")
        self.log_message(f"  - {lfv_summary_csv}\n")
        self.log_message(f"  - {lfv_by_image_csv}\n")

        cmd = [
            sys.executable, 'analyze_lfv_results.py',
            '--lfv_blocks_csv', lfv_blocks_csv,
            '--lfv_summary_csv', lfv_summary_csv,
            '--lfv_by_image_csv', lfv_by_image_csv,
            '--output_dir', output_dir
        ]

        return self._run_command_internal(cmd)

    def run_analyze_boundary_bias_model(self):
        """境界バイアス原因分析を実行"""
        if not self.current_ground_truth_output_dir:
            self.log_message("Error: Ground truth analysis directory not set.\n")
            return 1, []

        output_dir = self.current_ground_truth_output_dir
        lfv_csv = os.path.join(output_dir, 'lfv_blocks.csv')

        # LFV blocks CSVは必須
        if not os.path.exists(lfv_csv):
            self.log_message(f"Error: {lfv_csv} not found.\n")
            self.log_message("Please run 'LFV Block Extraction' first.\n")
            return 1, []

        self.log_message(f"Using ground truth analysis output directory: {output_dir}\n")
        self.log_message(f"Analyzing boundary bias cause from: {lfv_csv}\n")

        cmd = [
            sys.executable, 'analyze_boundary_bias_cause.py',
            '--lfv_csv', lfv_csv,
            '--output_dir', output_dir
        ]

        return self._run_command_internal(cmd)

    def run_calculate_delta_thresholds_model(self):
        """Delta閾値計算を実行"""
        if not self.current_ground_truth_output_dir:
            self.log_message("Error: Ground truth analysis directory not set.\n")
            return 1, []

        output_dir = self.current_ground_truth_output_dir
        db_path = os.path.join(output_dir, 'ground_truth_analysis.db')

        if not os.path.exists(db_path):
            self.log_message(f"Error: {db_path} not found.\n")
            self.log_message("Please run 'Ground Truth Analysis' first.\n")
            return 1, []

        self.log_message(f"Calculating delta thresholds from: {db_path}\n")
        self.log_message("This may take several minutes for large databases...\n")

        cmd = [
            sys.executable, 'analyze_delta_statistics.py',
            '--db_path', db_path
        ]

        return self._run_command_internal(cmd)

    def run_extract_perfect_ssim_model(self):
        """SSIM=1.0ブロック完全抽出を実行（SQLiteベース優先）"""
        if not self.current_ground_truth_output_dir:
            self.log_message("Error: Ground truth analysis directory not set.\n")
            return 1, []

        output_dir = self.current_ground_truth_output_dir
        db_path = os.path.join(output_dir, 'ground_truth_analysis.db')
        lfv_csv = os.path.join(output_dir, 'lfv_blocks.csv')
        spatial_csv = os.path.join(output_dir, 'spatial_distribution_detailed.csv')

        # LFV blocks CSVは必須
        if not os.path.exists(lfv_csv):
            self.log_message(f"Error: {lfv_csv} not found.\n")
            self.log_message("Please run 'LFV Block Extraction' first.\n")
            return 1, []

        # Determine which method to use
        if os.path.exists(db_path):
            # Use SQLite-based approach (recommended)
            self.log_message(f"Extracting perfect SSIM (1.0) blocks directly from database (memory-efficient)...\n")
            self.log_message(f"Input files:\n")
            self.log_message(f"  - Database: {db_path}\n")
            self.log_message(f"  - LFV blocks: {lfv_csv}\n")

            cmd = [
                sys.executable, 'extract_perfect_ssim_blocks_db.py',
                '--db_path', db_path,
                '--lfv_csv', lfv_csv,
                '--output_dir', output_dir
            ]
        elif os.path.exists(spatial_csv):
            # Fallback to CSV-based approach
            self.log_message(f"⚠️  Database not found, using CSV-based approach (legacy)...\n")
            self.log_message(f"Input files:\n")
            self.log_message(f"  - Spatial CSV: {spatial_csv}\n")
            self.log_message(f"  - LFV blocks: {lfv_csv}\n")

            cmd = [
                sys.executable, 'extract_perfect_ssim_blocks.py',
                '--spatial_csv', spatial_csv,
                '--lfv_csv', lfv_csv,
                '--output_dir', output_dir
            ]
        else:
            self.log_message(f"Error: Neither database nor spatial CSV found.\n")
            self.log_message("Please run 'Spatial Distribution Analysis' first.\n")
            return 1, []

        return self._run_command_internal(cmd)

    def run_extract_catastrophic_blocks_model(self):
        """破綻モード（SSIM≤0.01）ブロック抽出を実行（SQLiteベース）"""
        if not self.current_ground_truth_output_dir:
            self.log_message("Error: Ground truth analysis directory not set.\n")
            return 1, []

        output_dir = self.current_ground_truth_output_dir
        db_path = os.path.join(output_dir, 'ground_truth_analysis.db')

        # Database必須
        if not os.path.exists(db_path):
            self.log_message(f"Error: Database not found: {db_path}\n")
            self.log_message("Please run 'Ground Truth Import' first.\n")
            return 1, []

        self.log_message(f"Extracting catastrophic failure blocks (SSIM ≤ 0.01) from database...\n")
        self.log_message(f"Input files:\n")
        self.log_message(f"  - Database: {db_path}\n")
        self.log_message(f"  - Output directory: {output_dir}\n")

        cmd = [
            sys.executable, 'extract_catastrophic_blocks_db.py',
            '--db_path', db_path,
            '--output_dir', output_dir,
            '--ssim_threshold', '0.01'
        ]

        return self._run_command_internal(cmd)

    def run_catastrophic_fdc_analysis_model(self):
        """破綻モード主要因子分析（FDC）を実行"""
        if not self.current_ground_truth_output_dir:
            self.log_message("Error: Ground truth analysis directory not set.\n")
            return 1, []

        output_dir = self.current_ground_truth_output_dir
        catastrophic_csv = os.path.join(output_dir, 'catastrophic_blocks.csv')

        # catastrophic_blocks.csv必須
        if not os.path.exists(catastrophic_csv):
            self.log_message(f"Error: catastrophic_blocks.csv not found: {catastrophic_csv}\n")
            self.log_message("Please run 'Catastrophic Mode Extraction' first.\n")
            return 1, []

        self.log_message(f"Analyzing catastrophic failure factors (FDC: Failure Dominance Coefficient)...\n")
        self.log_message(f"Input files:\n")
        self.log_message(f"  - Catastrophic blocks: {catastrophic_csv}\n")
        self.log_message(f"  - Output directory: {output_dir}\n")

        cmd = [
            sys.executable, 'analyze_catastrophic_failure_factors.py',
            '--catastrophic_csv', catastrophic_csv,
            '--output_dir', output_dir
        ]

        return self._run_command_internal(cmd)

    def run_catastrophic_threshold_analysis_model(self):
        """破綻モード崩壊閾値分析（ROC曲線・DB直接アクセス）を実行"""
        if not self.current_ground_truth_output_dir:
            self.log_message("Error: Ground truth analysis directory not set.\n")
            return 1, []

        output_dir = self.current_ground_truth_output_dir

        # DBパスを構築（フォルダ内のground_truth_analysis.db）
        db_path = os.path.join(output_dir, 'ground_truth_analysis.db')

        if not os.path.exists(db_path):
            self.log_message(f"Error: Database not found: {db_path}\n")
            self.log_message(f"Please ensure ground_truth_analysis.db exists in the analysis directory.\n")
            return 1, []

        self.log_message(f"Analyzing catastrophic failure thresholds (ROC Curve Analysis - DB Direct Access)...\n")
        self.log_message(f"Input:\n")
        self.log_message(f"  - Database: {db_path}\n")
        self.log_message(f"  - Output directory: {output_dir}\n")
        self.log_message(f"Note: Directly querying center blocks from database (fast & memory-efficient)\n")

        cmd = [
            sys.executable, 'analyze_catastrophic_thresholds.py',
            '--db_path', db_path,
            '--output_dir', output_dir
        ]

        return self._run_command_internal(cmd)

    def run_test_metrics_model(self):
        """メトリクス計算関数のテストを実行"""
        self.log_message("=" * 60 + "\n")
        self.log_message("メトリクス計算関数のテストを開始します\n")
        self.log_message("=" * 60 + "\n\n")

        try:
            import cv2
            import numpy as np
            from import_ground_truth_data import (
                calculate_texture, calculate_noise, calculate_edges,
                calculate_ringing, calculate_frequency_ratios
            )

            # テスト1: 8x8ランダムブロック
            self.log_message("【テスト1】8x8ランダムブロックでのテスト\n")
            self.log_message("-" * 60 + "\n")
            block_8x8 = np.random.randint(0, 255, (8, 8), dtype=np.uint8)

            texture_val = calculate_texture(block_8x8)
            noise_val = calculate_noise(block_8x8)
            edges_val = calculate_edges(block_8x8)
            ringing_val = calculate_ringing(block_8x8)
            low_freq, high_freq = calculate_frequency_ratios(block_8x8)

            self.log_message(f"  Texture:         {texture_val:.6f}\n")
            self.log_message(f"  Noise:           {noise_val:.6f}\n")
            self.log_message(f"  Edges:           {edges_val:.6f}\n")
            self.log_message(f"  Ringing:         {ringing_val:.6f}\n")
            self.log_message(f"  Low Freq Ratio:  {low_freq:.6f}\n")
            self.log_message(f"  High Freq Ratio: {high_freq:.6f}\n")

            # 結果チェック
            all_valid = True
            if texture_val == 0.0:
                self.log_message("  ⚠️ 警告: Textureが0です\n")
                all_valid = False

            self.log_message("\n")

            # テスト2: 16x16ブロック
            self.log_message("【テスト2】16x16ブロックでのテスト\n")
            self.log_message("-" * 60 + "\n")
            block_16x16 = np.random.randint(0, 255, (16, 16), dtype=np.uint8)

            texture_val = calculate_texture(block_16x16)
            noise_val = calculate_noise(block_16x16)
            edges_val = calculate_edges(block_16x16)
            ringing_val = calculate_ringing(block_16x16)
            low_freq, high_freq = calculate_frequency_ratios(block_16x16)

            self.log_message(f"  Texture:         {texture_val:.6f}\n")
            self.log_message(f"  Noise:           {noise_val:.6f}\n")
            self.log_message(f"  Edges:           {edges_val:.6f}\n")
            self.log_message(f"  Ringing:         {ringing_val:.6f}\n")
            self.log_message(f"  Low Freq Ratio:  {low_freq:.6f}\n")
            self.log_message(f"  High Freq Ratio: {high_freq:.6f}\n\n")

            # テスト3: 256x256画像
            self.log_message("【テスト3】256x256画像でのテスト\n")
            self.log_message("-" * 60 + "\n")
            large_image = np.random.randint(0, 255, (256, 256), dtype=np.uint8)

            texture_val = calculate_texture(large_image)
            noise_val = calculate_noise(large_image)
            edges_val = calculate_edges(large_image)
            ringing_val = calculate_ringing(large_image)
            low_freq, high_freq = calculate_frequency_ratios(large_image)

            self.log_message(f"  Texture:         {texture_val:.6f}\n")
            self.log_message(f"  Noise:           {noise_val:.6f}\n")
            self.log_message(f"  Edges:           {edges_val:.6f}\n")
            self.log_message(f"  Ringing:         {ringing_val:.6f}\n")
            self.log_message(f"  Low Freq Ratio:  {low_freq:.6f}\n")
            self.log_message(f"  High Freq Ratio: {high_freq:.6f}\n\n")

            # 総合結果
            self.log_message("=" * 60 + "\n")
            if all_valid:
                self.log_message("✅ テスト成功: 全てのメトリクスが正常に計算されました\n")
            else:
                self.log_message("⚠️ テスト完了: 一部警告がありました\n")
            self.log_message("=" * 60 + "\n")

            return 0, []

        except Exception as e:
            self.log_message(f"\n❌ エラー: テスト中に例外が発生しました\n")
            self.log_message(f"エラー内容: {str(e)}\n")
            import traceback
            self.log_message(f"詳細:\n{traceback.format_exc()}\n")
            return 1, []

    def run_hierarchical_degradation_analysis_model(self, model_id='model2_main'):
        """階層的劣化分析（6ステップ）を実行"""
        self.log_message("=" * 80 + "\n")
        self.log_message("階層的劣化分析を開始します（データベースベース）\n")
        self.log_message("=" * 80 + "\n\n")

        db_path = self.db_path if hasattr(self, 'db_path') and self.db_path else 'lfv_analysis.db'
        output_dir = 'hierarchical_analysis_results'

        self.log_message(f"データベース: {db_path}\n")
        self.log_message(f"モデルID: {model_id}\n")
        self.log_message(f"出力ディレクトリ: {output_dir}\n\n")

        steps = [
            {
                'name': 'ステップ1: SSIM因子トレンド分析',
                'script': 'analyze_ssim_factor_trends.py',
                'args': ['--db_path', db_path, '--output_csv', f'{output_dir}/ssim_factor_trends.csv']
            },
            {
                'name': 'ステップ2: SSIM完全一致抽出',
                'script': 'filter_ssim_perfect.py',
                'args': ['--input_csv', f'{output_dir}/ssim_factor_trends.csv',
                        '--output_csv', f'{output_dir}/ssim_perfect_match_analysis.csv']
            },
            {
                'name': 'ステップ3: 劣化マップ生成',
                'script': 'create_degradation_map.py',
                'args': ['--db_path', db_path, '--output_dir', output_dir]
            },
            {
                'name': 'ステップ4a: 高SSIM層抽出',
                'script': 'filter_high_ssim_tiers.py',
                'args': ['--input_csv', f'{output_dir}/ssim_factor_trends.csv',
                        '--output_csv', f'{output_dir}/high_ssim_tier_analysis.csv']
            },
            {
                'name': 'ステップ4b: 高SSIM層可視化',
                'script': 'visualize_high_ssim_trends.py',
                'args': ['--input_csv', f'{output_dir}/high_ssim_tier_analysis.csv',
                        '--output_dir', f'{output_dir}/high_ssim_plots']
            },
            {
                'name': 'ステップ5: SSIM急変調査',
                'script': 'investigate_ssim_jump.py',
                'args': ['--model_id', model_id,
                        '--input_csv', f'{output_dir}/high_ssim_tier_analysis.csv']
            },
            {
                'name': 'ステップ6: 完全一致パッチ分析',
                'script': 'analyze_perfect_ssim_patches.py',
                'args': ['--db_path', db_path, '--model_id', model_id]
            }
        ]

        try:
            for i, step in enumerate(steps, 1):
                self.log_message("=" * 80 + "\n")
                self.log_message(f"{step['name']} ({i}/{len(steps)})\n")
                self.log_message("=" * 80 + "\n")

                cmd = [sys.executable, step['script']] + step['args']
                returncode, output_lines = self._run_command_internal(cmd)

                if returncode != 0:
                    self.log_message(f"\n❌ エラー: {step['name']}が失敗しました（終了コード: {returncode}）\n")
                    self.log_message("後続のステップをスキップします。\n\n")
                    return returncode, output_lines

                self.log_message(f"✅ {step['name']}が完了しました\n\n")

            self.log_message("=" * 80 + "\n")
            self.log_message("✅ 階層的劣化分析が正常に完了しました\n")
            self.log_message("=" * 80 + "\n")
            self.log_message(f"\n結果は '{output_dir}' ディレクトリに保存されました。\n\n")

            return 0, []

        except Exception as e:
            self.log_message(f"\n❌ エラー: 分析中に例外が発生しました\n")
            self.log_message(f"エラー内容: {str(e)}\n")
            import traceback
            self.log_message(f"詳細:\n{traceback.format_exc()}\n")
            return 1, []

    def run_hierarchical_analysis_model(self, user_specified_dir):
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if user_specified_dir:
            self.current_hierarchical_output_dir = os.path.join(user_specified_dir, f"{self.hierarchical_output_base_dir}_{timestamp}")
            self.log_message(f"空間分析結果は指定されたディレクトリ内にタイムスタンプ付きで保存されます: {self.current_hierarchical_output_dir}/\n")
        else:
            self.current_hierarchical_output_dir = f"{self.hierarchical_output_base_dir}_{timestamp}"
            self.log_message(f"空間分析結果は自動生成されたディレクトリに保存されます: {self.current_hierarchical_output_dir}/\n")
        
        os.makedirs(self.current_hierarchical_output_dir, exist_ok=True)
        cmd = [sys.executable, 'ssim_hierarchical_analyzer.py', '--db_path', self.db_path, '--output_dir', self.current_hierarchical_output_dir]
        return self._run_command_internal(cmd)

    def run_visualize_hierarchical_distribution_model(self):
        if not self.current_hierarchical_output_dir:
            self.log_message("Error: Please run 'ステップ1: 階層分析とヒートマップ生成' first.\n")
            return 1, []
        output_dir = self.current_hierarchical_output_dir
        csv_path = os.path.join(output_dir, 'ssim_hierarchical_distribution.csv')
        if not os.path.exists(csv_path):
            self.log_message(f"Error: {csv_path} not found. Please run 'ステップ1: 階層分析とヒートマップ生成' first.\n")
            return 1, []
        cmd = [sys.executable, 'visualize_hierarchical_distribution.py', '--csv_path', csv_path, '--output_dir', output_dir]
        return self._run_command_internal(cmd)

    def run_analyze_spatial_tendency_model(self):
        if not self.current_hierarchical_output_dir:
            self.log_message("Error: Please run 'ステップ1: 階層分析とヒートマップ生成' first.\n")
            return 1, []
        output_dir = self.current_hierarchical_output_dir
        csv_path = os.path.join(output_dir, 'ssim_hierarchical_distribution.csv')
        if not os.path.exists(csv_path):
            self.log_message(f"Error: {csv_path} not found. Please run 'ステップ1: 階層分析とヒートマップ生成' first.\n")
            return 1, []
        cmd = [sys.executable, 'analyze_spatial_tendency.py', '--csv_path', csv_path, '--output_dir', output_dir]
        return self._run_command_internal(cmd)

    def run_identify_spatial_factors_model(self):
        if not self.current_hierarchical_output_dir:
            self.log_message("Error: Please run 'ステップ1: 階層分析とヒートマップ生成' first.\n")
            return 1, []
        output_dir = self.current_hierarchical_output_dir
        summary_csv_path = os.path.join(output_dir, 'spatial_tendency_summary.csv')
        if not os.path.exists(summary_csv_path):
            self.log_message(f"Error: {summary_csv_path} not found. Please run 'ステップ3: 空間的傾向の数値分析' first.\n")
            return 1, []
        cmd = [sys.executable, 'identify_spatial_factors.py', '--summary_csv_path', summary_csv_path, '--db_path', self.db_path, '--output_dir', output_dir]
        return self._run_command_internal(cmd)

    def run_generate_factor_map_model(self):
        if not self.current_hierarchical_output_dir:
            self.log_message("Error: Please run 'ステップ1: 階層分析とヒートマップ生成' first.\n")
            return 1, []
        output_dir = self.current_hierarchical_output_dir
        analysis_csv_path = os.path.join(output_dir, 'spatial_factor_analysis.csv')
        output_md_path = os.path.join(output_dir, 'spatial_factor_map.md')
        if not os.path.exists(analysis_csv_path):
            self.log_message(f"Error: {analysis_csv_path} not found. Please run 'ステップ4: 空間的傾向因子の特定' first.\n")
            return 1, []
        cmd = [sys.executable, 'generate_factor_map.py', '--analysis_csv_path', analysis_csv_path, '--output_md_path', output_md_path]
        return self._run_command_internal(cmd)

    def get_current_hierarchical_output_dir(self):
        return self.current_hierarchical_output_dir



class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("LFV-CPS: AI Forgery Proof System")
        self.geometry("800x800")

        # --- Model Instance ---
        self.model = AnalysisModel(self.log_message)

        # --- Variables ---
        self.local_dir = tk.StringVar()
        self.global_csv = tk.StringVar()
        self.db_path = tk.StringVar(value=os.path.join(os.getcwd(), 'lfv_analysis.db'))
        self.p_value_threshold = tk.DoubleVar(value=0.05)
        self.ranking_csv_path = tk.StringVar()
        self.feature_data_path = tk.StringVar()
        self.integrated_csv = tk.StringVar()
        self.ground_truth_root_dir = tk.StringVar()
        self.ground_truth_db_path = tk.StringVar(value=os.path.join(os.getcwd(), 'ground_truth_analysis.db'))
        self.ground_truth_comparison_csv_path = tk.StringVar(value=os.path.join(os.getcwd(), 'ground_truth_comparison.csv'))
        self.local_metrics_comparison_csv_path = tk.StringVar(value=os.path.join(os.getcwd(), 'local_metrics_comparison.csv'))
        self.ground_truth_analysis_dir = tk.StringVar()  # For spatial distribution analysis
        self.export_detailed_csv = tk.BooleanVar(value=False)  # Option to export spatial_distribution_detailed.csv
        # NEW: Correlation Thresholds for Visualization
        self.strong_corr_threshold = tk.DoubleVar(value=0.7)
        self.moderate_corr_lower = tk.DoubleVar(value=0.4)
        self.moderate_corr_upper = tk.DoubleVar(value=0.7)
        # LFV Detection Thresholds (Data-driven, 99th percentile from 23.9M blocks)
        self.lfv_ssim_threshold = tk.DoubleVar(value=0.95)  # ≥ 0.95 (非常に高いSSIM、強い逆説)
        # Delta thresholds (statistical outlier detection, detects top 1% as LFV)
        self.lfv_artifact_threshold = tk.DoubleVar(value=4.38)   # 99th percentile
        self.lfv_noise_threshold = tk.DoubleVar(value=0.0009)    # 99th percentile
        self.lfv_texture_threshold = tk.DoubleVar(value=4.65)    # 99th percentile
        self.lfv_sharpness_threshold = tk.DoubleVar(value=556.6) # mean - 3σ (lower tail)
        self.lfv_edges_threshold = tk.DoubleVar(value=4.74)      # mean - 3σ (lower tail)

        # Spatial Analysis Output Directory Variables
        self.hierarchical_output_base_dir = "hierarchical_analysis_results"
        self.current_hierarchical_output_dir = None
        self.spatial_output_dir_var = tk.StringVar() # New variable for user-specified output dir
        self.comprehensive_analysis_dir_var = tk.StringVar() # For comprehensive analysis selection

        # --- Create Notebook and Tabs FIRST ---
        self.notebook = ttk.Notebook(self)
        self.notebook.grid(row=0, column=0, sticky='nsew', padx=5, pady=5)

        self.input_tab = ttk.Frame(self.notebook)
        self.ground_truth_tab = ttk.Frame(self.notebook)
        self.main_analysis_tab = ttk.Frame(self.notebook)
        self.debug_tab = ttk.Frame(self.notebook)
        self.spatial_factor_tab = ttk.Frame(self.notebook)

        self.notebook.add(self.input_tab, text="入力設定")
        self.notebook.add(self.ground_truth_tab, text="グラウンドトゥルース")
        self.notebook.add(self.main_analysis_tab, text="主要分析")
        self.notebook.add(self.debug_tab, text="デバッグ/補助")
        self.notebook.add(self.spatial_factor_tab, text="空間法則分析")

        # --- Widgets for each tab ---
        # Input Tab Content
        # File/Directory Paths Group
        file_paths_frame = ttk.LabelFrame(self.input_tab, text="ファイル/ディレクトリパス設定")
        file_paths_frame.grid(row=0, column=0, columnspan=3, sticky='nsew', padx=5, pady=5)
        file_paths_frame.grid_columnconfigure(1, weight=1) # Allow entry to expand

        tk.Label(file_paths_frame, text="Local CSV Root Dir:").grid(row=0, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(file_paths_frame, textvariable=self.local_dir, width=80).grid(row=0, column=1, sticky='ew')
        tk.Button(file_paths_frame, text="Browse...", command=self.browse_local_dir).grid(row=0, column=2, padx=5)
        tk.Label(file_paths_frame, text="Global CSV Path:").grid(row=1, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(file_paths_frame, textvariable=self.global_csv, width=80).grid(row=1, column=1, sticky='ew')
        tk.Button(file_paths_frame, text="Browse...", command=self.browse_global_csv).grid(row=1, column=2, padx=5)
        tk.Label(file_paths_frame, text="Database Path:").grid(row=2, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(file_paths_frame, textvariable=self.db_path, width=80).grid(row=2, column=1, sticky='ew')

        # Thresholds and Ranking/Feature Data Group
        thresholds_frame = ttk.LabelFrame(self.input_tab, text="閾値とデータパス設定")
        thresholds_frame.grid(row=1, column=0, columnspan=3, sticky='nsew', padx=5, pady=5)
        thresholds_frame.grid_columnconfigure(1, weight=1) # Allow entry to expand

        tk.Label(thresholds_frame, text="P-value Threshold (for Ranking):").grid(row=0, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(thresholds_frame, textvariable=self.p_value_threshold, width=10).grid(row=0, column=1, sticky='w')
        tk.Label(thresholds_frame, text="Ranking CSV for Anomaly:").grid(row=1, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(thresholds_frame, textvariable=self.ranking_csv_path, width=80).grid(row=1, column=1, sticky='ew')
        tk.Button(thresholds_frame, text="Browse...", command=self.browse_ranking_csv).grid(row=1, column=2, padx=5)
        tk.Label(thresholds_frame, text="Feature Data for Anomaly:").grid(row=2, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(thresholds_frame, textvariable=self.feature_data_path, width=80).grid(row=2, column=1, sticky='ew')
        tk.Button(thresholds_frame, text="Browse...", command=self.browse_feature_data_csv).grid(row=2, column=2, padx=5)
        tk.Label(thresholds_frame, text="Integrated CSV for Viz:").grid(row=3, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(thresholds_frame, textvariable=self.integrated_csv, width=80).grid(row=3, column=1, sticky='ew')
        tk.Button(thresholds_frame, text="Browse...", command=self.browse_integrated_csv).grid(row=3, column=2, padx=5)

        # Correlation Thresholds for Visualization
        correlation_thresholds_frame = ttk.LabelFrame(thresholds_frame, text="相関閾値") # Nested LabelFrame
        correlation_thresholds_frame.grid(row=4, column=0, columnspan=3, sticky='ew', padx=5, pady=5)
        
        tk.Label(correlation_thresholds_frame, text="Strong plots: |r| >=").pack(side='left')
        tk.Entry(correlation_thresholds_frame, textvariable=self.strong_corr_threshold, width=5).pack(side='left', padx=(0, 10))
        
        tk.Label(correlation_thresholds_frame, text="Moderate plots:").pack(side='left')
        tk.Entry(correlation_thresholds_frame, textvariable=self.moderate_corr_lower, width=5).pack(side='left')
        tk.Label(correlation_thresholds_frame, text="<= |r| <").pack(side='left')
        tk.Entry(correlation_thresholds_frame, textvariable=self.moderate_corr_upper, width=5).pack(side='left')

        # LFV Detection Thresholds (Correct Theory - Multi-Factor)
        lfv_thresholds_frame = ttk.LabelFrame(thresholds_frame, text="LFV検出閾値（正しい理論実装）")
        lfv_thresholds_frame.grid(row=5, column=0, columnspan=3, sticky='ew', padx=5, pady=5)

        # SSIM Threshold (注意: ≥ で判定)
        tk.Label(lfv_thresholds_frame, text="SSIM ≥ ").pack(side='left')
        tk.Entry(lfv_thresholds_frame, textvariable=self.lfv_ssim_threshold, width=5).pack(side='left')
        tk.Label(lfv_thresholds_frame, text="(推奨0.9: 高SSIMだが劣化)", fg="red", font=("", 8)).pack(side='left', padx=(5, 5))

        # Delta Thresholds (multi-factor degradation detection)
        lfv_delta_frame = ttk.LabelFrame(thresholds_frame, text="Δ閾値（多因子的劣化検出）")
        lfv_delta_frame.grid(row=6, column=0, columnspan=3, sticky='ew', padx=5, pady=5)

        tk.Label(lfv_delta_frame, text="ΔArtifact > ").pack(side='left')
        tk.Entry(lfv_delta_frame, textvariable=self.lfv_artifact_threshold, width=5).pack(side='left')
        tk.Label(lfv_delta_frame, text="(4.38)", fg="gray", font=("", 8)).pack(side='left', padx=(0, 10))

        tk.Label(lfv_delta_frame, text="ΔNoise > ").pack(side='left')
        tk.Entry(lfv_delta_frame, textvariable=self.lfv_noise_threshold, width=5).pack(side='left')
        tk.Label(lfv_delta_frame, text="(0.0009)", fg="gray", font=("", 8)).pack(side='left', padx=(0, 10))

        tk.Label(lfv_delta_frame, text="ΔTexture > ").pack(side='left')
        tk.Entry(lfv_delta_frame, textvariable=self.lfv_texture_threshold, width=5).pack(side='left')
        tk.Label(lfv_delta_frame, text="(4.65)", fg="gray", font=("", 8)).pack(side='left', padx=(0, 10))

        tk.Label(lfv_delta_frame, text="ΔSharp < -").pack(side='left')
        tk.Entry(lfv_delta_frame, textvariable=self.lfv_sharpness_threshold, width=5).pack(side='left')
        tk.Label(lfv_delta_frame, text="(556.6)", fg="gray", font=("", 8)).pack(side='left', padx=(0, 10))

        tk.Label(lfv_delta_frame, text="ΔEdges < -").pack(side='left')
        tk.Entry(lfv_delta_frame, textvariable=self.lfv_edges_threshold, width=5).pack(side='left')
        tk.Label(lfv_delta_frame, text="(4.74)", fg="gray", font=("", 8)).pack(side='left')

        # Ground Truth Data Import Group
        ground_truth_frame_group = ttk.LabelFrame(self.input_tab, text="グラウンドトゥルースデータ設定")
        ground_truth_frame_group.grid(row=2, column=0, columnspan=3, sticky='nsew', padx=5, pady=5)
        ground_truth_frame_group.grid_columnconfigure(1, weight=1) # Allow entry to expand

        tk.Label(ground_truth_frame_group, text="Ground Truth Data Root Dir:").grid(row=0, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(ground_truth_frame_group, textvariable=self.ground_truth_root_dir, width=80).grid(row=0, column=1, sticky='ew')
        tk.Button(ground_truth_frame_group, text="Browse...", command=self.browse_ground_truth_root_dir).grid(row=0, column=2, padx=5)

        tk.Label(ground_truth_frame_group, text="Ground Truth DB Path:").grid(row=1, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(ground_truth_frame_group, textvariable=self.ground_truth_db_path, width=80).grid(row=1, column=1, sticky='ew')
        tk.Button(ground_truth_frame_group, text="Browse...", command=self.browse_ground_truth_db_path).grid(row=1, column=2, padx=5)

        tk.Label(ground_truth_frame_group, text="Local Metrics CSV Path:").grid(row=2, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(ground_truth_frame_group, textvariable=self.local_metrics_comparison_csv_path, width=80).grid(row=2, column=1, sticky='ew')
        tk.Button(ground_truth_frame_group, text="Browse...", command=self.browse_local_metrics_comparison_csv).grid(row=2, column=2, padx=5)

        tk.Label(ground_truth_frame_group, text="Analysis Output Dir (ground_truth_analysis_*):").grid(row=3, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(ground_truth_frame_group, textvariable=self.ground_truth_analysis_dir, width=80).grid(row=3, column=1, sticky='ew')
        tk.Button(ground_truth_frame_group, text="Browse...", command=self.browse_ground_truth_analysis_dir).grid(row=3, column=2, padx=5)

        self.input_tab.grid_columnconfigure(0, weight=1) # Allow the LabelFrames to expand
        self.input_tab.grid_rowconfigure(0, weight=1)
        self.input_tab.grid_rowconfigure(1, weight=1)
        self.input_tab.grid_rowconfigure(2, weight=1)

        # Ground Truth Analysis Tab Content - 2-column layout
        # Configure grid columns
        self.ground_truth_tab.grid_columnconfigure(0, weight=1)
        self.ground_truth_tab.grid_columnconfigure(1, weight=1)

        row = 0

        # === Left Column: Basic Operations & Statistics ===
        # Import and setup
        self.import_ground_truth_button = tk.Button(self.ground_truth_tab, text="グラウンドトゥルースデータインポート", command=self.run_import_ground_truth_data, width=40, height=2, bg='#C1FFDD')
        self.import_ground_truth_button.grid(row=row, column=0, padx=5, pady=5, sticky='ew')

        # === Right Column: LFV & Failure Mode Analysis ===
        self.extract_lfv_button = tk.Button(self.ground_truth_tab, text="LFV（局所破綻）ブロック抽出", command=self.run_extract_lfv, width=40, height=2, bg='#FFD4D4')
        self.extract_lfv_button.grid(row=row, column=1, padx=5, pady=5, sticky='ew')
        row += 1

        # Left: Comparison CSV
        self.create_comparison_csv_button = tk.Button(self.ground_truth_tab, text="比較CSVを生成", command=self.run_create_comparison_csv, width=40, height=2, bg='#C1FFDD')
        self.create_comparison_csv_button.grid(row=row, column=0, padx=5, pady=5, sticky='ew')

        # Right: LFV Visualization
        self.analyze_lfv_button = tk.Button(self.ground_truth_tab, text="LFV分析結果の可視化とレポート生成", command=self.run_analyze_lfv_results, width=40, height=2, bg='#E3F2FD')
        self.analyze_lfv_button.grid(row=row, column=1, padx=5, pady=5, sticky='ew')
        row += 1

        # Left: Export local metrics
        self.export_local_metrics_button = tk.Button(self.ground_truth_tab, text="ローカルメトリクスCSVをエクスポート (オプション)", command=self.run_export_local_metrics, width=40, height=2, bg='#E8E8E8')
        self.export_local_metrics_button.grid(row=row, column=0, padx=5, pady=5, sticky='ew')

        # Right: Perfect SSIM
        self.extract_perfect_ssim_button = tk.Button(self.ground_truth_tab, text="SSIM=1.0ブロック完全抽出（究極の証拠）", command=self.run_extract_perfect_ssim, width=40, height=2, bg='#FFF9C4')
        self.extract_perfect_ssim_button.grid(row=row, column=1, padx=5, pady=5, sticky='ew')
        row += 1

        # Checkbox for detailed CSV export - spans both columns
        self.export_detailed_csv_checkbox = tk.Checkbutton(
            self.ground_truth_tab,
            text="詳細CSVファイルを生成 (spatial_distribution_detailed.csv ~20GB)\n※チェックなし: 集計結果のみ（推奨・高速・省ディスク）\n※チェックあり: 全ブロック詳細データも生成（デバッグ用）",
            variable=self.export_detailed_csv,
            justify=tk.LEFT,
            bg='#FFFFCC',
            padx=10,
            pady=5
        )
        self.export_detailed_csv_checkbox.grid(row=row, column=0, columnspan=2, padx=5, pady=5, sticky='ew')
        row += 1

        # Left: Spatial distribution
        self.spatial_distribution_analysis_button = tk.Button(self.ground_truth_tab, text="空間分布分析を実行 (SQLite直接・高速)", command=self.run_spatial_distribution_analysis, width=40, height=2, bg='#C1FFDD')
        self.spatial_distribution_analysis_button.grid(row=row, column=0, padx=5, pady=5, sticky='ew')

        # Right: Catastrophic mode
        self.extract_catastrophic_button = tk.Button(self.ground_truth_tab, text="破綻モード抽出（SSIM≤0.01）", command=self.run_extract_catastrophic_blocks, width=40, height=2, bg='#FFCDD2')
        self.extract_catastrophic_button.grid(row=row, column=1, padx=5, pady=5, sticky='ew')
        row += 1

        # Left: Delta thresholds
        self.calculate_delta_thresholds_button = tk.Button(self.ground_truth_tab, text="Delta閾値計算 (SSIM≥0.95)", command=self.run_calculate_delta_thresholds, width=40, height=2, bg='#B3E5FC')
        self.calculate_delta_thresholds_button.grid(row=row, column=0, padx=5, pady=5, sticky='ew')

        # Right: FDC analysis
        self.catastrophic_fdc_button = tk.Button(self.ground_truth_tab, text="破綻モード主要因子分析（FDC）", command=self.run_catastrophic_fdc_analysis, width=40, height=2, bg='#E1D5E7')
        self.catastrophic_fdc_button.grid(row=row, column=1, padx=5, pady=5, sticky='ew')
        row += 1

        # Left: Boundary bias
        self.analyze_boundary_bias_button = tk.Button(self.ground_truth_tab, text="境界バイアス原因分析", command=self.run_analyze_boundary_bias, width=40, height=2, bg='#FFCCBC')
        self.analyze_boundary_bias_button.grid(row=row, column=0, padx=5, pady=5, sticky='ew')

        # Right: Threshold analysis
        self.catastrophic_threshold_button = tk.Button(self.ground_truth_tab, text="破綻モード崩壊閾値分析（ROC曲線）", command=self.run_catastrophic_threshold_analysis, width=40, height=2, bg='#D1C4E9')
        self.catastrophic_threshold_button.grid(row=row, column=1, padx=5, pady=5, sticky='ew')
        row += 1

        # Left: Metrics test
        self.test_metrics_button = tk.Button(self.ground_truth_tab, text="メトリクス計算テスト", command=self.run_test_metrics, width=40, height=2, bg='#FFE5B4')
        self.test_metrics_button.grid(row=row, column=0, padx=5, pady=5, sticky='ew')

        # Right: Hierarchical degradation
        self.hierarchical_degradation_button = tk.Button(self.ground_truth_tab, text="階層的劣化分析を実行（DB版・全6ステップ）", command=self.run_hierarchical_degradation_analysis, width=40, height=2, bg='#E1BEE7')
        self.hierarchical_degradation_button.grid(row=row, column=1, padx=5, pady=5, sticky='ew')
        row += 1

        # Main Analysis Tab Content
        # Core Analysis Steps Group
        core_analysis_frame = ttk.LabelFrame(self.main_analysis_tab, text="コア分析ステップ")
        core_analysis_frame.grid(row=0, column=0, columnspan=4, sticky='nsew', padx=5, pady=5)
        for i in range(4): core_analysis_frame.grid_columnconfigure(i, weight=1) # Allow buttons to expand

        self.import_button = tk.Button(core_analysis_frame, text="1. Run Data Import", command=self.run_import, width=25, height=2)
        self.import_button.grid(row=0, column=0, padx=5, pady=2, sticky='ew')
        self.analyze_button = tk.Button(core_analysis_frame, text="2. Run Analysis", command=self.run_analysis, width=25, height=2)
        self.analyze_button.grid(row=0, column=1, padx=5, pady=2, sticky='ew')
        self.pdp_threshold_button = tk.Button(core_analysis_frame, text="3. Run PDP Threshold Analysis", command=self.run_pdp_threshold_analysis, width=25, height=2)
        self.pdp_threshold_button.grid(row=0, column=2, padx=5, pady=2, sticky='ew')
        self.anomaly_button = tk.Button(core_analysis_frame, text="4. Run Anomaly Detection", command=self.run_anomaly_detection, width=25, height=2)
        self.anomaly_button.grid(row=0, column=3, padx=5, pady=2, sticky='ew')

        # Spatial Analysis Steps Group
        spatial_analysis_frame_group = ttk.LabelFrame(self.main_analysis_tab, text="空間分析ステップ")
        spatial_analysis_frame_group.grid(row=1, column=0, columnspan=4, sticky='nsew', padx=5, pady=5)
        for i in range(4): spatial_analysis_frame_group.grid_columnconfigure(i, weight=1) # Allow buttons to expand

        self.spatial_analysis_button = tk.Button(spatial_analysis_frame_group, text="5. Run Spatial Analysis", command=self.run_spatial_analysis, width=25, height=2)
        self.spatial_analysis_button.grid(row=0, column=0, padx=5, pady=2, sticky='ew')
        self.visualize_button = tk.Button(spatial_analysis_frame_group, text="6. Visualize Spatial Insights", command=self.run_visualize_insights, width=25, height=2)
        self.visualize_button.grid(row=0, column=1, padx=5, pady=2, sticky='ew')

        # Comprehensive Analysis Group
        comprehensive_analysis_frame_group = ttk.LabelFrame(self.main_analysis_tab, text="包括的分析")
        comprehensive_analysis_frame_group.grid(row=2, column=0, columnspan=4, sticky='nsew', padx=5, pady=5)
        comprehensive_analysis_frame_group.grid_columnconfigure(0, weight=1) # Allow entry to expand

        comprehensive_label = tk.Label(comprehensive_analysis_frame_group, text="Analysis Dir:")
        comprehensive_label.pack(side=tk.LEFT, padx=(5, 2))

        comprehensive_entry = tk.Entry(comprehensive_analysis_frame_group, textvariable=self.comprehensive_analysis_dir_var, state='readonly')
        comprehensive_entry.pack(side=tk.LEFT, expand=True, fill=tk.X)

        comprehensive_select_button = tk.Button(comprehensive_analysis_frame_group, text="Select Dir", command=self.select_comprehensive_analysis_dir)
        comprehensive_select_button.pack(side=tk.LEFT, padx=(2, 5))

        self.comprehensive_analysis_button = tk.Button(comprehensive_analysis_frame_group, text="7. Run Comprehensive Multivariate Analysis", command=self.run_comprehensive_multivariate_analysis_gui, bg='#FFDDC1', height=2)
        self.comprehensive_analysis_button.pack(fill='x', padx=5, pady=5)

        self.main_analysis_tab.grid_columnconfigure(0, weight=1) # Allow LabelFrames to expand
        self.main_analysis_tab.grid_rowconfigure(0, weight=1)
        self.main_analysis_tab.grid_rowconfigure(1, weight=1)
        self.main_analysis_tab.grid_rowconfigure(2, weight=1)

        # Debug/Auxiliary Functions Tab Content
        self.find_corr_button = tk.Button(self.debug_tab, text="Find Correlations (Debug)", command=self.run_find_correlations, width=25, height=2, bg="orange")
        self.find_corr_button.grid(row=0, column=0, padx=5, pady=2, sticky='ew')

        self.find_significant_button = tk.Button(self.debug_tab, text="Find Significant Regressions", command=self.run_find_significant_regressions, width=25, height=2, bg="lightblue")
        self.find_significant_button.grid(row=0, column=1, padx=5, pady=2, sticky='ew')

        self.debug_tab.grid_columnconfigure(0, weight=1)
        self.debug_tab.grid_columnconfigure(1, weight=1)
        self.debug_tab.grid_rowconfigure(0, weight=1) # Row 0

        # Spatial Factor Identification Analysis Tab Content
        # Spatial Analysis Output Directory Selection
        spatial_output_dir_frame = ttk.LabelFrame(self.spatial_factor_tab, text="空間分析出力設定")
        spatial_output_dir_frame.grid(row=0, column=0, columnspan=2, sticky='ew', pady=2)
        spatial_output_dir_frame.grid_columnconfigure(1, weight=1)

        tk.Label(spatial_output_dir_frame, text="出力ディレクトリ:").grid(row=0, column=0, padx=5, sticky='w')
        tk.Entry(spatial_output_dir_frame, textvariable=self.spatial_output_dir_var, width=60).grid(row=0, column=1, sticky='ew')
        tk.Button(spatial_output_dir_frame, text="参照...", command=self.browse_spatial_output_dir).grid(row=0, column=2, padx=5)

        # Spatial Analysis Pipeline Steps
        spatial_pipeline_frame = ttk.LabelFrame(self.spatial_factor_tab, text="空間分析パイプライン")
        spatial_pipeline_frame.grid(row=1, column=0, columnspan=2, sticky='nsew', padx=5, pady=5)
        spatial_pipeline_frame.grid_columnconfigure(0, weight=1)
        spatial_pipeline_frame.grid_columnconfigure(1, weight=1)

        self.hierarchical_analysis_button = tk.Button(spatial_pipeline_frame, text="ステップ1: 階層分析とヒートマップ生成", command=self.run_hierarchical_analysis, width=35, height=2)
        self.hierarchical_analysis_button.grid(row=0, column=0, padx=5, pady=2, sticky='ew')

        self.visualize_distribution_button = tk.Button(spatial_pipeline_frame, text="ステップ2: 空間分布の可視化", command=self.run_visualize_hierarchical_distribution, width=30, height=2, state='disabled')
        self.visualize_distribution_button.grid(row=0, column=1, padx=5, pady=2, sticky='ew')

        self.analyze_tendency_button = tk.Button(spatial_pipeline_frame, text="ステップ3: 空間的傾向の数値分析", command=self.run_analyze_spatial_tendency, width=30, height=2, state='disabled')
        self.analyze_tendency_button.grid(row=1, column=0, padx=5, pady=2, sticky='ew')

        self.identify_factors_button = tk.Button(spatial_pipeline_frame, text="ステップ4: 空間的傾向因子の特定", command=self.run_identify_spatial_factors, width=30, height=2, state='disabled')
        self.identify_factors_button.grid(row=1, column=1, padx=5, pady=2, sticky='ew')

        self.generate_factor_map_button = tk.Button(spatial_pipeline_frame, text="ステップ5: 空間法則の因子マップ生成", command=self.run_generate_factor_map, width=35, height=2, state='disabled')
        self.generate_factor_map_button.grid(row=2, column=0, columnspan=2, padx=5, pady=2, sticky='ew')

        self.spatial_factor_tab.grid_columnconfigure(0, weight=1)
        self.spatial_factor_tab.grid_rowconfigure(0, weight=0) # Output dir frame should not expand vertically as much
        self.spatial_factor_tab.grid_rowconfigure(1, weight=1) # Pipeline frame should expand vertically

        # Frame for output
        output_frame = tk.Frame(self, padx=10, pady=10)
        self.output_text = scrolledtext.ScrolledText(output_frame, wrap=tk.WORD, state='disabled')
        self.output_text.pack(fill='both', expand=True)
        output_frame.grid(row=0, column=1, rowspan=1, sticky='nsew', padx=5, pady=5)

        # Configure grid weights for main window resizing
        self.grid_columnconfigure(0, weight=1) # Left column expands horizontally (for notebook)
        self.grid_columnconfigure(1, weight=1) # Right column expands horizontally (for output_frame)
        self.grid_rowconfigure(0, weight=1) # Notebook and output_frame row

    def browse_local_dir(self):
        path = filedialog.askdirectory(title="Select Local CSV Root Directory")
        if path:
            self.local_dir.set(path)

    def browse_global_csv(self):
        path = filedialog.askopenfilename(title="Select Global CSV File", filetypes=[("CSV files", "*.csv"), ("All files", "*.*")] )
        if path:
            self.global_csv.set(path)

    def browse_ranking_csv(self):
        path = filedialog.askopenfilename(title="Select Feature Ranking CSV", filetypes=[("CSV files", "*.csv"), ("All files", "*.*")] )
        if path:
            self.ranking_csv_path.set(path)

    def browse_feature_data_csv(self):
        path = filedialog.askopenfilename(title="Select Feature Data CSV for Anomaly Detection", filetypes=[("CSV files", "*.csv"), ("All files", "*.*")] )
        if path:
            self.feature_data_path.set(path)

    def browse_integrated_csv(self):
        path = filedialog.askopenfilename(title="Select Integrated CSV File", filetypes=[("CSV files", "*.csv"), ("All files", "*.*")] )
        if path:
            self.integrated_csv.set(path)

    def browse_ground_truth_root_dir(self):
        path = filedialog.askdirectory(title="グラウンドトゥルースデータを含むdetailed_*フォルダを選択")
        if path:
            self.ground_truth_root_dir.set(path)

    def browse_ground_truth_db_path(self):
        path = filedialog.asksaveasfilename(title="Save Ground Truth Database As", defaultextension=".db", filetypes=[("SQLite Database", "*.db"), ("All files", "*.*")])
        if path:
            self.ground_truth_db_path.set(path)

    def browse_local_metrics_comparison_csv(self):
        path = filedialog.asksaveasfilename(title="Save Local Metrics Comparison CSV As", defaultextension=".csv", filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if path:
            self.local_metrics_comparison_csv_path.set(path)

    def browse_ground_truth_analysis_dir(self):
        path = filedialog.askdirectory(title="ground_truth_analysis_*フォルダを選択")
        if path:
            self.ground_truth_analysis_dir.set(path)

    def browse_spatial_output_dir(self):
        path = filedialog.askdirectory(title="空間分析結果の出力ディレクトリを選択")
        if path:
            self.spatial_output_dir_var.set(path)

    def run_import(self):
        # Pass parameters to model
        self.model.set_parameters({
            'local_dir': self.local_dir.get(),
            'global_csv': self.global_csv.get(),
            'db_path': self.db_path.get()
        })
        self.run_command_in_thread(self.model.run_import_analysis)

    def run_import_ground_truth_data(self):
        root_dir = self.ground_truth_root_dir.get()

        if not root_dir:
            from tkinter import messagebox
            messagebox.showerror("エラー", "ルートディレクトリが選択されていません。")
            return

        from tkinter import messagebox
        import glob
        import csv
        from datetime import datetime

        # ディレクトリ構造の確認
        images_base_path = os.path.join(root_dir, 'images_base')

        # 元画像PNGをファイル名でインデックス化
        original_pngs = {}
        if os.path.exists(images_base_path):
            for png in glob.glob(os.path.join(images_base_path, '*.png')):
                filename = os.path.basename(png)
                original_pngs[filename] = png

        # AI処理後PNGをファイル名でインデックス化
        processed_pngs = {}
        for png in glob.glob(os.path.join(root_dir, '*.png')):
            filename = os.path.basename(png)
            processed_pngs[filename] = png

        # モデルディレクトリと分析結果を詳細にスキャン
        model_dirs = []
        import_items = []  # (model_id, image_id, json_path, csv_path, original_png, processed_png, status)
        import json as json_module

        for item in os.listdir(root_dir):
            item_path = os.path.join(root_dir, item)
            if os.path.isdir(item_path) and item != 'images_base':
                model_dirs.append(item)
                model_id = item

                # 画像IDディレクトリをスキャン
                for image_dir in os.listdir(item_path):
                    image_dir_path = os.path.join(item_path, image_dir)
                    if os.path.isdir(image_dir_path):
                        image_id = image_dir
                        json_path = os.path.join(image_dir_path, 'analysis_results.json')
                        csv_path = os.path.join(image_dir_path, 'p6_local_quality_data.csv')

                        # ファイル存在チェック
                        has_json = os.path.exists(json_path)
                        has_csv = os.path.exists(csv_path)
                        has_original = False
                        has_processed = False

                        # JSONからパスを読み取ってチェック
                        if has_json:
                            try:
                                with open(json_path, 'r', encoding='utf-8') as f:
                                    json_data = json_module.load(f)

                                # 元画像パスチェック
                                original_path = json_data.get('original_path', '')
                                if original_path:
                                    original_filename = os.path.basename(original_path)
                                    # images_base内を検索
                                    if original_filename in original_pngs:
                                        has_original = True
                                    # JSONパスそのままでも確認
                                    elif os.path.exists(original_path):
                                        has_original = True

                                # AI処理後画像パスチェック
                                processed_path = json_data.get('image2_path', '')
                                if processed_path:
                                    processed_filename = os.path.basename(processed_path)
                                    # root_dir内を検索
                                    if processed_filename in processed_pngs:
                                        has_processed = True
                                    # JSONパスそのままでも確認
                                    elif os.path.exists(processed_path):
                                        has_processed = True
                            except Exception as e:
                                pass  # JSONの読み取りに失敗した場合はFalseのまま

                        # ステータス判定
                        if has_json and has_csv and has_original and has_processed:
                            status = "OK"
                        elif not has_json or not has_csv:
                            status = "ERROR: 分析結果なし"
                        elif not has_original and not has_processed:
                            status = "ERROR: PNG両方なし"
                        elif not has_original:
                            status = "WARNING: 元画像なし"
                        elif not has_processed:
                            status = "WARNING: AI処理後なし"
                        else:
                            status = "UNKNOWN"

                        import_items.append({
                            'model_id': model_id,
                            'image_id': image_id,
                            'json': '✓' if has_json else '✗',
                            'csv': '✓' if has_csv else '✗',
                            'original_png': '✓' if has_original else '✗',
                            'processed_png': '✓' if has_processed else '✗',
                            'status': status
                        })

        # 事前チェックCSVを保存
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        check_csv_path = os.path.join(root_dir, f'import_check_{timestamp}.csv')

        with open(check_csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['model_id', 'image_id', 'json', 'csv', 'original_png', 'processed_png', 'status'])
            writer.writeheader()
            writer.writerows(import_items)

        # 統計を計算
        ok_count = sum(1 for item in import_items if item['status'] == 'OK')
        warning_count = sum(1 for item in import_items if item['status'].startswith('WARNING'))
        error_count = sum(1 for item in import_items if item['status'].startswith('ERROR'))

        # ログに結果を表示
        self.log_message("=" * 50 + "\n")
        self.log_message("インポート事前チェック結果\n")
        self.log_message("=" * 50 + "\n")
        self.log_message(f"チェック結果:\n")
        self.log_message(f"  OK: {ok_count}件\n")
        self.log_message(f"  WARNING: {warning_count}件\n")
        self.log_message(f"  ERROR: {error_count}件\n")
        self.log_message(f"  合計: {len(import_items)}件\n")
        self.log_message(f"ディレクトリ:\n")
        self.log_message(f"  元画像: {len(original_pngs)}枚\n")
        self.log_message(f"  AI処理後: {len(processed_pngs)}枚\n")
        self.log_message(f"  モデル: {len(model_dirs)}個\n")
        self.log_message(f"チェックCSV: {check_csv_path}\n")
        self.log_message("=" * 50 + "\n")

        # 確認メッセージの作成
        confirm_msg = f"インポート事前チェック完了:\n\n"
        confirm_msg += f"【チェック結果】\n"
        confirm_msg += f"  OK: {ok_count}件\n"
        confirm_msg += f"  WARNING: {warning_count}件\n"
        confirm_msg += f"  ERROR: {error_count}件\n"
        confirm_msg += f"  合計: {len(import_items)}件\n\n"

        confirm_msg += f"【ディレクトリ】\n"
        confirm_msg += f"  元画像: {len(original_pngs)}枚\n"
        confirm_msg += f"  AI処理後: {len(processed_pngs)}枚\n"
        confirm_msg += f"  モデル: {len(model_dirs)}個\n\n"

        confirm_msg += f"【チェックCSV保存先】\n"
        confirm_msg += f"  {check_csv_path}\n\n"

        # エラーがある場合は実行不可
        if error_count > 0:
            confirm_msg += f"❌ {error_count}件のエラーがあります。\n"
            confirm_msg += f"インポートを実行できません。\n\n"

            # エラー箇所を表示（最大10件）
            error_items = [item for item in import_items if item['status'].startswith('ERROR')]
            confirm_msg += f"【エラー箇所】\n"
            for i, item in enumerate(error_items[:10]):
                confirm_msg += f"  {item['image_id']}: {item['status']}\n"
            if len(error_items) > 10:
                confirm_msg += f"  ... 他{len(error_items)-10}件\n"

            confirm_msg += f"\nCSVを確認して問題を修正してください。"
            messagebox.showerror("インポート不可", confirm_msg)

            # ログにも全エラーを出力
            self.log_message(f"インポート不可: {error_count}件のエラー\n")
            self.log_message("エラー箇所:\n")
            for item in error_items:
                self.log_message(f"  {item['model_id']}/{item['image_id']}: {item['status']}\n")
            self.log_message(f"チェックCSV: {check_csv_path}\n")
            return

        # 警告がある場合も実行不可
        if warning_count > 0:
            confirm_msg += f"⚠️ {warning_count}件の警告があります。\n"
            confirm_msg += f"インポートを実行できません。\n\n"

            # 警告箇所を表示（最大10件）
            warning_items = [item for item in import_items if item['status'].startswith('WARNING')]
            confirm_msg += f"【警告箇所】\n"
            for i, item in enumerate(warning_items[:10]):
                confirm_msg += f"  {item['image_id']}: {item['status']}\n"
            if len(warning_items) > 10:
                confirm_msg += f"  ... 他{len(warning_items)-10}件\n"

            confirm_msg += f"\nCSVを確認して問題を修正してください。"
            messagebox.showerror("インポート不可", confirm_msg)

            # ログにも全警告を出力
            self.log_message(f"インポート不可: {warning_count}件の警告\n")
            self.log_message("警告箇所:\n")
            for item in warning_items:
                self.log_message(f"  {item['model_id']}/{item['image_id']}: {item['status']}\n")
            self.log_message(f"チェックCSV: {check_csv_path}\n")
            return

        # 全てOKの場合のみ確認
        confirm_msg += "インポートを実行しますか？"

        result = messagebox.askyesno("インポート確認", confirm_msg)
        if not result:
            self.log_message(f"インポートをキャンセルしました。\nチェックCSV: {check_csv_path}\n")
            return

        self.log_message(f"事前チェックCSV: {check_csv_path}\n")

        self.model.set_parameters({
            'ground_truth_root_dir': root_dir,
            'ground_truth_db_path': self.ground_truth_db_path.get() # Pass current value for basename
        })
        self.run_command_in_thread(self.model.run_ground_truth_import,
                                   on_success=self._handle_ground_truth_import_success)

    def _handle_ground_truth_import_success(self, returncode, output_lines):
        if returncode == 0:
            output_dir = self.model.current_ground_truth_output_dir
            if output_dir:
                # Update the StringVar to reflect the new DB path inside the created directory
                new_db_path = os.path.join(output_dir, os.path.basename(self.ground_truth_db_path.get()))
                self.ground_truth_db_path.set(new_db_path)
                self.log_message(f"Ground Truth DB path updated to: {new_db_path}\n")

                # Update the StringVar for local_metrics_comparison.csv to be in the new directory
                new_local_metrics_csv_path = os.path.join(output_dir, 'local_metrics_comparison.csv')
                self.local_metrics_comparison_csv_path.set(new_local_metrics_csv_path)
                self.log_message(f"Local Metrics Comparison CSV path updated to: {new_local_metrics_csv_path}\n")

                # Update the ground_truth_analysis_dir for spatial distribution analysis
                self.ground_truth_analysis_dir.set(output_dir)
                self.log_message(f"Ground Truth Analysis Directory updated to: {output_dir}\n")
            else:
                self.log_message("Warning: Ground truth output directory not set after import.\n")

    def run_create_comparison_csv(self):
        self.model.set_parameters({
            'ground_truth_db_path': self.ground_truth_db_path.get(),
            'ground_truth_comparison_csv_path': self.ground_truth_comparison_csv_path.get()
        })
        self.run_command_in_thread(self.model.run_create_comparison_csv_model)

    def run_export_local_metrics(self):
        self.model.set_parameters({
            'ground_truth_db_path': self.ground_truth_db_path.get(),
            'local_metrics_comparison_csv_path': self.local_metrics_comparison_csv_path.get()
        })
        self.run_command_in_thread(self.model.run_export_local_metrics_model)

    def find_latest_ground_truth_analysis_dir(self):
        """カレントディレクトリから最新の ground_truth_analysis_* フォルダを検索"""
        import glob
        pattern = os.path.join(os.getcwd(), 'ground_truth_analysis_*')
        dirs = glob.glob(pattern)
        if not dirs:
            return None
        # タイムスタンプでソート（最新が最後）
        dirs.sort()
        return dirs[-1]

    def run_spatial_distribution_analysis(self):
        """空間分布分析を実行（フォルダ自動検出機能付き）"""
        analysis_dir = self.ground_truth_analysis_dir.get().strip()

        # フォルダが設定されていない場合、最新フォルダを自動検出
        if not analysis_dir:
            latest_dir = self.find_latest_ground_truth_analysis_dir()
            if latest_dir:
                # 確認ダイアログを表示
                from tkinter import messagebox
                response = messagebox.askyesnocancel(
                    "フォルダ自動検出",
                    f"以下の最新フォルダが見つかりました:\n\n{latest_dir}\n\nこのフォルダで実行しますか？\n\n"
                    f"「はい」: このフォルダで実行\n"
                    f"「いいえ」: フォルダを再選択\n"
                    f"「キャンセル」: 実行を中止"
                )
                if response is True:  # Yes
                    self.ground_truth_analysis_dir.set(latest_dir)
                    analysis_dir = latest_dir
                elif response is False:  # No
                    # フォルダ選択ダイアログを表示
                    self.browse_ground_truth_analysis_dir()
                    analysis_dir = self.ground_truth_analysis_dir.get().strip()
                    if not analysis_dir:
                        self.log_message("エラー: フォルダが選択されませんでした。\n")
                        return
                else:  # Cancel
                    self.log_message("空間分布分析を中止しました。\n")
                    return
            else:
                from tkinter import messagebox
                messagebox.showerror("エラー", "ground_truth_analysis_* フォルダが見つかりません。\n"
                                              "先にグラウンドトゥルースデータインポートを実行するか、\n"
                                              "入力設定タブでフォルダを手動で選択してください。")
                return

        # モデルにパラメータを設定
        self.model.set_parameters({
            'current_ground_truth_output_dir': analysis_dir,
            'export_detailed_csv_flag': self.export_detailed_csv.get()
        })

        self.run_command_in_thread(self.model.run_spatial_distribution_analysis_model)

    def run_extract_lfv(self):
        """LFVブロック抽出を実行（フォルダ自動検出機能付き）"""
        analysis_dir = self.ground_truth_analysis_dir.get().strip()

        # フォルダが設定されていない場合、最新フォルダを自動検出
        if not analysis_dir:
            latest_dir = self.find_latest_ground_truth_analysis_dir()
            if latest_dir:
                from tkinter import messagebox
                response = messagebox.askyesnocancel(
                    "フォルダ自動検出",
                    f"以下の最新フォルダが見つかりました:\n\n{latest_dir}\n\nこのフォルダで実行しますか？"
                )
                if response is True:
                    self.ground_truth_analysis_dir.set(latest_dir)
                    analysis_dir = latest_dir
                elif response is False:
                    self.browse_ground_truth_analysis_dir()
                    analysis_dir = self.ground_truth_analysis_dir.get().strip()
                    if not analysis_dir:
                        self.log_message("エラー: フォルダが選択されませんでした。\n")
                        return
                else:
                    self.log_message("LFV抽出を中止しました。\n")
                    return
            else:
                from tkinter import messagebox
                messagebox.showerror("エラー", "ground_truth_analysis_* フォルダが見つかりません。")
                return

        # モデルにパラメータを設定
        self.model.set_parameters({
            'current_ground_truth_output_dir': analysis_dir,
            'lfv_ssim_threshold': self.lfv_ssim_threshold.get(),
            'lfv_artifact_threshold': self.lfv_artifact_threshold.get(),
            'lfv_noise_threshold': self.lfv_noise_threshold.get(),
            'lfv_texture_threshold': self.lfv_texture_threshold.get(),
            'lfv_sharpness_threshold': self.lfv_sharpness_threshold.get(),
            'lfv_edges_threshold': self.lfv_edges_threshold.get()
        })

        self.run_command_in_thread(self.model.run_extract_lfv_model)

    def run_calculate_delta_thresholds(self):
        """Delta閾値計算を実行（フォルダ自動検出機能付き）"""
        analysis_dir = self.ground_truth_analysis_dir.get().strip()

        # フォルダが設定されていない場合、最新フォルダを自動検出
        if not analysis_dir:
            latest_dir = self.find_latest_ground_truth_analysis_dir()
            if latest_dir:
                from tkinter import messagebox
                response = messagebox.askyesnocancel(
                    "フォルダ自動検出",
                    f"以下の最新フォルダが見つかりました:\n\n{latest_dir}\n\nこのフォルダで実行しますか？"
                )
                if response is True:
                    self.ground_truth_analysis_dir.set(latest_dir)
                    analysis_dir = latest_dir
                elif response is False:
                    self.browse_ground_truth_analysis_dir()
                    analysis_dir = self.ground_truth_analysis_dir.get().strip()
                    if not analysis_dir:
                        return
                else:
                    return
            else:
                from tkinter import messagebox
                messagebox.showerror("Error", "Ground truth analysis フォルダが見つかりません。\nフォルダを選択してください。")
                return

        self.model.set_parameters({
            'current_ground_truth_output_dir': analysis_dir
        })
        self.run_command_in_thread(self.model.run_calculate_delta_thresholds_model)

    def run_analyze_boundary_bias(self):
        """境界バイアス原因分析を実行（フォルダ自動検出機能付き）"""
        analysis_dir = self.ground_truth_analysis_dir.get().strip()

        # フォルダが設定されていない場合、最新フォルダを自動検出
        if not analysis_dir:
            latest_dir = self.find_latest_ground_truth_analysis_dir()
            if latest_dir:
                from tkinter import messagebox
                response = messagebox.askyesnocancel(
                    "フォルダ自動検出",
                    f"以下の最新フォルダが見つかりました:\n\n{latest_dir}\n\nこのフォルダで実行しますか？"
                )
                if response is True:
                    self.ground_truth_analysis_dir.set(latest_dir)
                    analysis_dir = latest_dir
                elif response is False:
                    self.browse_ground_truth_analysis_dir()
                    return
                else:
                    return
            else:
                from tkinter import messagebox
                messagebox.showerror("エラー", "ground_truth_analysis_* フォルダが見つかりません。")
                return

        # モデルにパラメータを設定
        self.model.set_parameters({
            'current_ground_truth_output_dir': analysis_dir
        })

        self.run_command_in_thread(self.model.run_analyze_boundary_bias_model)

    def run_analyze_lfv_results(self):
        """LFV分析結果の可視化とレポート生成を実行（フォルダ自動検出機能付き）"""
        analysis_dir = self.ground_truth_analysis_dir.get().strip()

        # フォルダが設定されていない場合、最新フォルダを自動検出
        if not analysis_dir:
            latest_dir = self.find_latest_ground_truth_analysis_dir()
            if latest_dir:
                from tkinter import messagebox
                response = messagebox.askyesnocancel(
                    "フォルダ自動検出",
                    f"以下の最新フォルダが見つかりました:\n\n{latest_dir}\n\nこのフォルダで実行しますか？"
                )
                if response is True:
                    self.ground_truth_analysis_dir.set(latest_dir)
                    analysis_dir = latest_dir
                elif response is False:
                    self.browse_ground_truth_analysis_dir()
                    return
                else:
                    return
            else:
                from tkinter import messagebox
                messagebox.showerror("エラー", "ground_truth_analysis_* フォルダが見つかりません。")
                return

        # モデルにパラメータを設定
        self.model.set_parameters({
            'current_ground_truth_output_dir': analysis_dir
        })

        self.run_command_in_thread(self.model.run_analyze_lfv_results_model)

    def run_extract_perfect_ssim(self):
        """SSIM=1.0ブロック完全抽出を実行（フォルダ自動検出機能付き）"""
        analysis_dir = self.ground_truth_analysis_dir.get().strip()

        # フォルダが設定されていない場合、最新フォルダを自動検出
        if not analysis_dir:
            latest_dir = self.find_latest_ground_truth_analysis_dir()
            if latest_dir:
                from tkinter import messagebox
                response = messagebox.askyesnocancel(
                    "フォルダ自動検出",
                    f"以下の最新フォルダが見つかりました:\n\n{latest_dir}\n\nこのフォルダで実行しますか？"
                )
                if response is True:
                    self.ground_truth_analysis_dir.set(latest_dir)
                    analysis_dir = latest_dir
                elif response is False:
                    self.browse_ground_truth_analysis_dir()
                    return
                else:
                    return
            else:
                from tkinter import messagebox
                messagebox.showerror("エラー", "ground_truth_analysis_* フォルダが見つかりません。")
                return

        # モデルにパラメータを設定
        self.model.set_parameters({
            'current_ground_truth_output_dir': analysis_dir
        })

        self.run_command_in_thread(self.model.run_extract_perfect_ssim_model)

    def run_extract_catastrophic_blocks(self):
        """破綻モード（SSIM≤0.01）ブロック抽出を実行（フォルダ自動検出機能付き）"""
        analysis_dir = self.ground_truth_analysis_dir.get().strip()

        # フォルダが設定されていない場合、最新フォルダを自動検出
        if not analysis_dir:
            latest_dir = self.find_latest_ground_truth_analysis_dir()
            if latest_dir:
                from tkinter import messagebox
                response = messagebox.askyesnocancel(
                    "フォルダ自動検出",
                    f"以下の最新フォルダが見つかりました:\n\n{latest_dir}\n\nこのフォルダで実行しますか？"
                )
                if response is True:
                    self.ground_truth_analysis_dir.set(latest_dir)
                    analysis_dir = latest_dir
                elif response is False:
                    self.browse_ground_truth_analysis_dir()
                    return
                else:
                    return
            else:
                from tkinter import messagebox
                messagebox.showerror("エラー", "ground_truth_analysis_* フォルダが見つかりません。")
                return

        # モデルにパラメータを設定
        self.model.set_parameters({
            'current_ground_truth_output_dir': analysis_dir
        })

        self.run_command_in_thread(self.model.run_extract_catastrophic_blocks_model)

    def run_catastrophic_fdc_analysis(self):
        """破綻モード主要因子分析（FDC）を実行（フォルダ自動検出機能付き）"""
        analysis_dir = self.ground_truth_analysis_dir.get().strip()

        # フォルダが設定されていない場合、最新フォルダを自動検出
        if not analysis_dir:
            latest_dir = self.find_latest_ground_truth_analysis_dir()
            if latest_dir:
                from tkinter import messagebox
                response = messagebox.askyesnocancel(
                    "フォルダ自動検出",
                    f"以下の最新フォルダが見つかりました:\n\n{latest_dir}\n\nこのフォルダで実行しますか？"
                )
                if response is True:
                    self.ground_truth_analysis_dir.set(latest_dir)
                    analysis_dir = latest_dir
                elif response is False:
                    self.browse_ground_truth_analysis_dir()
                    return
                else:
                    return
            else:
                from tkinter import messagebox
                messagebox.showerror("エラー", "ground_truth_analysis_* フォルダが見つかりません。")
                return

        # モデルにパラメータを設定
        self.model.set_parameters({
            'current_ground_truth_output_dir': analysis_dir
        })

        self.run_command_in_thread(self.model.run_catastrophic_fdc_analysis_model)

    def run_catastrophic_threshold_analysis(self):
        """破綻モード崩壊閾値分析（ROC曲線・DB直接アクセス）を実行（フォルダ自動検出機能付き）"""
        analysis_dir = self.ground_truth_analysis_dir.get().strip()

        # フォルダが設定されていない場合、最新フォルダを自動検出
        if not analysis_dir:
            latest_dir = self.find_latest_ground_truth_analysis_dir()
            if latest_dir:
                from tkinter import messagebox
                response = messagebox.askyesnocancel(
                    "フォルダ自動検出",
                    f"以下の最新フォルダが見つかりました:\n\n{latest_dir}\n\nこのフォルダで実行しますか？"
                )
                if response is True:
                    self.ground_truth_analysis_dir.set(latest_dir)
                    analysis_dir = latest_dir
                elif response is False:
                    self.browse_ground_truth_analysis_dir()
                    return
                else:
                    return
            else:
                from tkinter import messagebox
                messagebox.showerror("エラー", "ground_truth_analysis_* フォルダが見つかりません。")
                return

        # モデルにパラメータを設定
        self.model.set_parameters({
            'current_ground_truth_output_dir': analysis_dir
        })

        self.run_command_in_thread(self.model.run_catastrophic_threshold_analysis_model)

    def run_test_metrics(self):
        self.run_command_in_thread(self.model.run_test_metrics_model)

    def run_hierarchical_degradation_analysis(self):
        # モデルIDの入力ダイアログを表示（オプション）
        from tkinter import simpledialog
        model_id = simpledialog.askstring(
            "モデルID入力",
            "モデルIDを入力してください:",
            initialvalue="model2_main"
        )
        if model_id is None:  # キャンセルされた場合
            return

        self.model.set_parameters({
            'db_path': self.db_path.get()
        })
        self.run_command_in_thread(lambda: self.model.run_hierarchical_degradation_analysis_model(model_id))

    def run_hierarchical_analysis(self):
        self.model.set_parameters({
            'db_path': self.db_path.get()
        })
        user_specified_dir = self.spatial_output_dir_var.get().strip()
        self.run_command_in_thread(lambda: self.model.run_hierarchical_analysis_model(user_specified_dir),
                                   on_success=lambda rc, ol: self.after(0, self._handle_hierarchical_analysis_success))

    def run_visualize_hierarchical_distribution(self):
        self.model.set_parameters({
            'current_hierarchical_output_dir': self.current_hierarchical_output_dir
        })
        self.run_command_in_thread(self.model.run_visualize_hierarchical_distribution_model,
                                   on_success=lambda rc, ol: self.after(0, lambda: self.analyze_tendency_button.config(state='normal')))

    def run_analyze_spatial_tendency(self):
        self.model.set_parameters({
            'current_hierarchical_output_dir': self.current_hierarchical_output_dir
        })
        self.run_command_in_thread(self.model.run_analyze_spatial_tendency_model,
                                   on_success=lambda rc, ol: self.after(0, lambda: self.identify_factors_button.config(state='normal')))

    def run_identify_spatial_factors(self):
        self.model.set_parameters({
            'db_path': self.db_path.get(),
            'current_hierarchical_output_dir': self.current_hierarchical_output_dir
        })
        self.run_command_in_thread(self.model.run_identify_spatial_factors_model,
                                   on_success=lambda rc, ol: self.after(0, lambda: self.generate_factor_map_button.config(state='normal')))

    def _handle_hierarchical_analysis_success(self, returncode, output_lines):
        if returncode == 0:
            self.current_hierarchical_output_dir = self.model.get_current_hierarchical_output_dir()
            self.visualize_distribution_button.config(state='normal')

    def run_generate_factor_map(self):
        self.model.set_parameters({
            'current_hierarchical_output_dir': self.current_hierarchical_output_dir
        })
        self.run_command_in_thread(self.model.run_generate_factor_map_model)

    def run_analysis(self):
        self.model.set_parameters({
            'db_path': self.db_path.get()
        })
        self.run_command_in_thread(self.model.run_main_analysis,
                                   on_success=self._handle_main_analysis_success)

    def _handle_main_analysis_success(self, returncode, output_lines):
        if returncode == 0:
            for line in output_lines:
                if "Successfully extracted and saved global features for anomaly detection to" in line:
                    path = line.split("to ")[-1].strip()
                    self.after(0, lambda: self.feature_data_path.set(path))
                    self.log_message(f"Automatically set Feature Data for Anomaly: {path}\n")
                    break

    def run_pdp_threshold_analysis(self):
        self.model.set_parameters({
            'db_path': self.db_path.get()
        })
        self.run_command_in_thread(self.model.run_pdp_threshold_analysis_model,
                                   on_success=lambda rc, ol: self.after(0, self.run_feature_ranking))

    def run_feature_ranking(self):
        self.model.set_parameters({
            'db_path': self.db_path.get(),
            'p_value_threshold': self.p_value_threshold.get()
        })
        self.run_command_in_thread(self.model.run_feature_ranking_model,
                                   on_success=self._handle_feature_ranking_success)

    def _handle_feature_ranking_success(self, returncode, output_lines):
        if returncode == 0:
            for line in output_lines:
                if "Feature ranking table saved to" in line:
                    path = line.split("to ")[-1].strip()
                    self.after(0, lambda: self.ranking_csv_path.set(path))
                    self.log_message(f"Automatically set Ranking CSV for Anomaly: {path}\n")
                    break

    def run_anomaly_detection(self):
        self.model.set_parameters({
            'ranking_csv_path': self.ranking_csv_path.get(),
            'feature_data_path': self.feature_data_path.get()
        })
        self.run_command_in_thread(self.model.run_anomaly_detection_model)

    def run_spatial_analysis(self):
        self.model.set_parameters({
            'db_path': self.db_path.get()
        })
        self.run_command_in_thread(self.model.run_spatial_analysis_model,
                                   on_success=self._handle_spatial_analysis_success)

    def _handle_spatial_analysis_success(self, returncode, output_lines):
        if returncode == 0:
            # Extract analysis_dir from output_lines if needed, or pass it from model
            # For now, assume model updates its internal state or returns it
            list_of_dirs = glob.glob('analysis_results_*/')
            if list_of_dirs:
                latest_analysis_dir = max(list_of_dirs, key=os.path.getmtime)
                insights_md_path = os.path.join(latest_analysis_dir, 'spatial_analysis_insights.md')
                integrated_csv_path = os.path.join(latest_analysis_dir, 'integrated_analysis_results.csv')
                self.log_message(f"\nSpatial Analysis Results:\n  Insights: {insights_md_path}\n  Integrated Data: {integrated_csv_path}")
                self.after(0, lambda: self.integrated_csv.set(integrated_csv_path))
                self.log_message(f"Automatically set Integrated CSV for Viz: {integrated_csv_path}\n")
                if os.path.exists(insights_md_path):
                    with open(insights_md_path, 'r', encoding='utf-8') as f:
                        self.log_message(f"\n--- Spatial Analysis Insights ---\n{f.read()}\n---------------------------------\n")
                else:
                    self.log_message("\nWarning: Spatial analysis insights Markdown file not found.\n")

    def run_visualize_insights(self):
        self.model.set_parameters({
            'integrated_csv': self.integrated_csv.get(),
            'strong_corr_threshold': self.strong_corr_threshold.get(),
            'moderate_corr_lower': self.moderate_corr_lower.get(),
            'moderate_corr_upper': self.moderate_corr_upper.get()
        })
        self.run_command_in_thread(self.model.run_visualize_insights_model)

    def run_find_correlations(self):
        self.model.set_parameters({
            'integrated_csv': self.integrated_csv.get()
        })
        self.run_command_in_thread(self.model.run_find_correlations_model)

    def select_comprehensive_analysis_dir(self):
        """Opens a dialog to select an analysis directory."""
        directory_path = filedialog.askdirectory(
            initialdir='.',
            title="Select Analysis Directory",
            mustexist=True
        )
        if directory_path:
            # Use os.path.normpath to ensure consistent path format
            self.comprehensive_analysis_dir_var.set(os.path.normpath(directory_path))

    def run_comprehensive_multivariate_analysis_gui(self):
        self.model.set_parameters({
            'db_path': self.db_path.get(),
            'comprehensive_analysis_dir': self.comprehensive_analysis_dir_var.get()
        })
        self.run_command_in_thread(self.model.run_comprehensive_multivariate_analysis_model)

    def run_find_significant_regressions(self):
        self.model.set_parameters({
            'comprehensive_analysis_dir': self.comprehensive_analysis_dir_var.get()
        })
        self.run_command_in_thread(self.model.run_find_significant_regressions_model)

    def run_command_in_thread(self, command_func, on_success=None, on_error=None):
        self.log_message(f"Starting command in background...\n")
        self.disable_buttons()
        thread = threading.Thread(target=self._execute_model_command, args=(command_func, on_success, on_error))
        thread.start()

    def _execute_model_command(self, command_func, on_success, on_error):
        try:
            returncode, output_lines = command_func()
            if returncode == 0:
                if on_success:
                    self.after(0, lambda: on_success(returncode, output_lines))
            else:
                if on_error:
                    self.after(0, lambda: on_error(returncode, output_lines))
                self.log_message(f"Command failed with exit code {returncode}\n")
        except Exception as e:
            self.log_message(f"\nError executing command: {e}\n")
            if on_error:
                self.after(0, lambda: on_error(1, []))
        finally:
            self.after(100, self.enable_buttons)

    def log_message(self, message):
        def _log():
            self.output_text.config(state='normal')
            self.output_text.insert(tk.END, message)
            self.output_text.see(tk.END)
            self.output_text.config(state='disabled')
        self.after(0, _log)

    def _reset_spatial_pipeline_buttons_state(self):
        self.hierarchical_analysis_button.config(state='normal')
        self.visualize_distribution_button.config(state='disabled')
        self.analyze_tendency_button.config(state='disabled')
        self.identify_factors_button.config(state='disabled')
        self.generate_factor_map_button.config(state='disabled')

    def disable_buttons(self):
        self.import_button.config(state='disabled')
        self.import_ground_truth_button.config(state='disabled')
        self.create_comparison_csv_button.config(state='disabled')
        self.export_local_metrics_button.config(state='disabled')
        self.spatial_distribution_analysis_button.config(state='disabled') # New button
        self.extract_lfv_button.config(state='disabled')
        self.test_metrics_button.config(state='disabled')
        self.analyze_button.config(state='disabled')
        self.pdp_threshold_button.config(state='disabled')
        self.anomaly_button.config(state='disabled')
        self.spatial_analysis_button.config(state='disabled')
        self.visualize_button.config(state='disabled')
        self.comprehensive_analysis_button.config(state='disabled')
        self.find_corr_button.config(state='disabled')
        self.find_significant_button.config(state='disabled')
        self.hierarchical_analysis_button.config(state='disabled')
        self.visualize_distribution_button.config(state='disabled')
        self.analyze_tendency_button.config(state='disabled')
        self.identify_factors_button.config(state='disabled')
        self.generate_factor_map_button.config(state='disabled')

    def enable_buttons(self):
        self.import_button.config(state='normal')
        self.import_ground_truth_button.config(state='normal')
        self.create_comparison_csv_button.config(state='normal')
        self.export_local_metrics_button.config(state='normal')
        self.spatial_distribution_analysis_button.config(state='normal') # New button
        self.extract_lfv_button.config(state='normal')
        self.test_metrics_button.config(state='normal')
        self.analyze_button.config(state='normal')
        self.pdp_threshold_button.config(state='normal')
        self.anomaly_button.config(state='normal')
        self.spatial_analysis_button.config(state='normal')
        self.visualize_button.config(state='normal')
        self.comprehensive_analysis_button.config(state='normal')
        self.find_corr_button.config(state='normal')
        self.find_significant_button.config(state='normal')
        # Reset the state of spatial analysis pipeline buttons
        self._reset_spatial_pipeline_buttons_state()

if __name__ == "__main__":
    app = App()
    app.mainloop()
