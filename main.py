import tkinter as tk
from tkinter import filedialog, scrolledtext
import subprocess
import threading
import os
import sys
import glob
import datetime

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("LFV-CPS: AI Forgery Proof System")
        self.geometry("800x600")

        # --- Variables ---
        self.local_dir = tk.StringVar()
        self.global_csv = tk.StringVar()
        self.db_path = tk.StringVar(value=os.path.join(os.getcwd(), 'lfv_analysis.db'))
        self.p_value_threshold = tk.DoubleVar(value=0.05) # Default p-value threshold

        # --- Widgets ---
        # Frame for inputs
        input_frame = tk.Frame(self, padx=10, pady=10)
        input_frame.pack(fill='x', side='top')

        # Local Dir
        tk.Label(input_frame, text="Local CSV Root Dir:").grid(row=0, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(input_frame, textvariable=self.local_dir, width=80).grid(row=0, column=1, sticky='ew')
        tk.Button(input_frame, text="Browse...", command=self.browse_local_dir).grid(row=0, column=2, padx=5)

        # Global CSV
        tk.Label(input_frame, text="Global CSV Path:").grid(row=1, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(input_frame, textvariable=self.global_csv, width=80).grid(row=1, column=1, sticky='ew')
        tk.Button(input_frame, text="Browse...", command=self.browse_global_csv).grid(row=1, column=2, padx=5)

        # DB Path
        tk.Label(input_frame, text="Database Path:").grid(row=2, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(input_frame, textvariable=self.db_path, width=80).grid(row=2, column=1, sticky='ew')

        # P-value Threshold for Ranking
        tk.Label(input_frame, text="P-value Threshold (for Ranking):").grid(row=3, column=0, sticky='w', padx=5, pady=2)
        tk.Entry(input_frame, textvariable=self.p_value_threshold, width=10).grid(row=3, column=1, sticky='w')

        input_frame.grid_columnconfigure(1, weight=1)

        # Frame for buttons
        button_frame = tk.Frame(self, pady=5)
        button_frame.pack(fill='x', side='top')

        self.import_button = tk.Button(button_frame, text="1. Run Data Import", command=self.run_import, width=20, height=2)
        self.import_button.pack(side='left', padx=10)

        self.analyze_button = tk.Button(button_frame, text="2. Run Analysis", command=self.run_analysis, width=20, height=2)
        self.analyze_button.pack(side='left', padx=10)

        self.pdp_threshold_button = tk.Button(button_frame, text="3. Run PDP Threshold Analysis", command=self.run_pdp_threshold_analysis, width=30, height=2)
        self.pdp_threshold_button.pack(side='left', padx=10)

        # The rank_features_button is now redundant as ranking is automated after PDP threshold analysis
        # self.rank_features_button = tk.Button(button_frame, text="4. Generate Feature Ranking", command=self.run_feature_ranking, width=30, height=2)
        # self.rank_features_button.pack(side='left', padx=10)

        # Frame for output
        output_frame = tk.Frame(self, padx=10, pady=10)
        output_frame.pack(fill='both', expand=True)

        self.output_text = scrolledtext.ScrolledText(output_frame, wrap=tk.WORD, state='disabled')
        self.output_text.pack(fill='both', expand=True)

    def browse_local_dir(self):
        path = filedialog.askdirectory(title="Select Local CSV Root Directory")
        if path:
            self.local_dir.set(path)

    def browse_global_csv(self):
        path = filedialog.askopenfilename(title="Select Global CSV File", filetypes=[("CSV files", "*.csv"), ("All files", "*.*")] )
        if path:
            self.global_csv.set(path)

    def run_import(self):
        cmd = [
            sys.executable, # Use the current python interpreter
            'cli.py', 'import',
            '--local_root_dir', self.local_dir.get(),
            '--global_csv_path', self.global_csv.get(),
            '--db_path', self.db_path.get()
        ]
        self.run_command(cmd)

    def run_analysis(self):
        cmd = [
            sys.executable,
            'cli.py', 'analyze',
            '--db_path', self.db_path.get(),
            '--output_csv', 'LFV_Proof_Summary.csv'
        ]
        self.run_command(cmd)

    def run_pdp_threshold_analysis(self):
        # Find the latest analysis results directory
        list_of_dirs = glob.glob('analysis_results_*/')
        if not list_of_dirs:
            self.log_message("Error: No analysis results directories found. Please run 'Run Analysis' first.\n")
            return
        latest_analysis_dir = max(list_of_dirs, key=os.path.getmtime)
        
        # Assuming 'model_model3' is the relevant model output directory
        pdp_csv_dir = os.path.join(latest_analysis_dir, 'model_model3', 'pdp_plots')
        if not os.path.exists(pdp_csv_dir):
            self.log_message(f"Error: PDP CSV directory not found: {pdp_csv_dir}. Please ensure analysis ran successfully.\n")
            return

        threshold_output_dir = os.path.join(latest_analysis_dir, 'model_model3', 'threshold_results')
        os.makedirs(threshold_output_dir, exist_ok=True)

        cmd = [
            sys.executable,
            'cli.py', 'pdp_threshold_analyze',
            '--pdp_csv_dir', pdp_csv_dir,
            '--output_dir', threshold_output_dir
            # --threshold_sensitivity is optional, using default for now
        ]
        self.run_command(cmd)

    def run_feature_ranking(self):
        # Find the latest analysis results directory
        list_of_dirs = glob.glob('analysis_results_*/')
        if not list_of_dirs:
            self.log_message("Error: No analysis results directories found. Please run 'Run Analysis' first.\n")
            return
        latest_analysis_dir = max(list_of_dirs, key=os.path.getmtime)

        # Output CSV will be in the same directory as input_csv by default
        # The cli.py command will handle timestamping if output_csv is not provided
        cmd = [
            sys.executable,
            'cli.py', 'rank_features',
            '--base_analysis_dir', latest_analysis_dir
        ]
        # Add p-value threshold if set
        try:
            p_val = self.p_value_threshold.get()
            if p_val is not None and p_val >= 0 and p_val <= 1:
                cmd.extend(['--p_value_threshold', str(p_val)])
        except tk.TclError:
            self.log_message("Warning: Invalid p-value threshold. Using default (no filtering).\n")
            
        self.run_command(cmd)

    def run_command(self, cmd):
        # Simplified check, assuming db_path is always set by default value
        if not self.db_path.get(): 
            self.log_message("Error: Database path is not set.\n")
            return
        if "import" in cmd and (not self.local_dir.get() or not self.global_csv.get()):
            self.log_message("Error: Please provide Local CSV Root Dir and Global CSV Path for import.\n")
            return

        self.log_message(f"Running command: {' '.join(cmd)}\n")
        self.import_button.config(state='disabled')
        self.analyze_button.config(state='disabled')
        self.pdp_threshold_button.config(state='disabled')
        # self.rank_features_button.config(state='disabled') # This button is now redundant

        # Run the command in a separate thread to keep the GUI responsive
        thread = threading.Thread(target=self._execute_subprocess, args=(cmd,))
        thread.start()

    def _execute_subprocess(self, cmd):
        try:
            # Force the subprocess to use UTF-8 for its output
            env = os.environ.copy()
            env['PYTHONIOENCODING'] = 'utf-8'

            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', creationflags=subprocess.CREATE_NO_WINDOW, env=env)
            
            for line in iter(process.stdout.readline, ''):
                self.log_message(line)
            
            process.stdout.close()
            process.wait()
            
            # If pdp_threshold_analyze was successful, automatically run feature ranking
            if "pdp_threshold_analyze" in cmd and process.returncode == 0:
                self.after(0, self.run_feature_ranking) # Schedule on main thread
            
        except Exception as e:
            self.log_message(f"\nError executing command: {e}\n")
        finally:
            self.after(100, self.enable_buttons)

    def log_message(self, message):
        def _log():
            self.output_text.config(state='normal')
            self.output_text.insert(tk.END, message)
            self.output_text.see(tk.END)
            self.output_text.config(state='disabled')
        # Schedule the GUI update on the main thread
        self.after(0, _log)

    def enable_buttons(self):
        self.import_button.config(state='normal')
        self.analyze_button.config(state='normal')
        self.pdp_threshold_button.config(state='normal')
        # self.rank_features_button.config(state='normal') # This button is now redundant

if __name__ == "__main__":
    app = App()
    app.mainloop()
