# CLI Analysis Guide - Complete Workflow

This guide provides step-by-step CLI commands for the complete LFV analysis workflow.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Database Import](#1-database-import)
3. [Basic Analysis](#2-basic-analysis)
4. [LFV Detection](#3-lfv-detection)
5. [Perfect SSIM Analysis](#4-perfect-ssim-analysis)
6. [Catastrophic Failure Analysis](#5-catastrophic-failure-analysis)
7. [Spatial Distribution Analysis](#6-spatial-distribution-analysis)
8. [Data Integrity Verification](#7-data-integrity-verification)

---

## Prerequisites

### Environment Setup

```bash
# Activate virtual environment
.\venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### Required Data Structure

```
project_root/
├── images_base/              # Original images
│   ├── 00000001_000.png
│   ├── 00000002_000.png
│   └── ...
└── detailed_YYYYMMDD_HHMMSS/ # Processed images + analysis
    ├── 00000001_000_LR_bicubic_x0.50.png
    ├── 00000001_000_analysis.json
    ├── 00000001_000_analysis.csv
    └── ...
```

---

## 1. Database Import

Import ground truth data (original + processed images) into SQLite database.

```bash
python import_ground_truth_data.py \
  --root_dir detailed_20251115_060653 \
  --images_base_dir images_base \
  --db_path ground_truth_analysis.db
```

**Generated Files:**
- `ground_truth_analysis.db` - SQLite database (6-7GB)
- `db_checksum.txt` - SHA-256 checksum
- `ground_truth_manifest.txt` - Complete manifest (recommended)

**Manifest includes:**
- Database SHA-256 hash and metadata
- All source file hashes (PNG, JSON, CSV)
- Import statistics
- System information
- Verification instructions

**Time:** ~10-30 minutes (depends on dataset size)

---

## 2. Basic Analysis

### 2.1 Delta Threshold Calculation

Calculate optimal thresholds for delta metrics (SSIM ≥ 0.95).

```bash
python analyze_delta_statistics.py \
  --db_path ground_truth_analysis.db \
  --ssim_threshold 0.95 \
  --output_dir output
```

**Generated Files:**
- `delta_thresholds_ssim0.95_YYYYMMDD_HHMMSS.csv` - Recommended thresholds
- `delta_statistics_report_ssim0.95_YYYYMMDD_HHMMSS.txt` - Detailed report
- `checksums_delta_statistics.txt` - SHA-256 checksums
- `analysis_script_manifest.txt` - Script hash

**Time:** ~1-5 minutes

---

## 3. LFV Detection

### 3.1 Extract LFV Blocks

Extract blocks with **high SSIM + degradation** (LFV paradox).

```bash
python extract_lfv_blocks_db.py \
  --db_path ground_truth_analysis.db \
  --output_dir output \
  --ssim_threshold 0.95 \
  --artifact_threshold 0.05 \
  --noise_threshold 0.02 \
  --texture_threshold -0.03 \
  --sharpness_threshold -0.5 \
  --edges_threshold -2.0
```

**Generated Files:**
- `lfv_blocks.csv` - LFV block details
- `lfv_summary.csv` - Summary statistics
- `checksums.txt` - SHA-256 checksums
- `analysis_script_manifest.txt` - Script hash

**Time:** ~2-10 minutes

### 3.2 Boundary Bias Analysis

Analyze why LFV occurs more at image boundaries.

```bash
python analyze_boundary_bias_causes.py \
  --lfv_csv output/lfv_blocks.csv \
  --output_dir output
```

**Generated Files:**
- `boundary_bias_analysis.csv` - Factor-by-factor comparison
- `boundary_bias_report.md` - Comprehensive report
- `checksums_boundary_bias.txt` - SHA-256 checksums

**Time:** ~30 seconds

---

## 4. Perfect SSIM Analysis

Extract blocks with **SSIM = 1.0** (perfect reconstruction).

```bash
python extract_perfect_ssim_blocks_db.py \
  --db_path ground_truth_analysis.db \
  --lfv_csv output/lfv_blocks.csv \
  --output_dir output
```

**Generated Files:**
- `perfect_ssim_lfv_blocks.csv` - SSIM=1.0 LFV blocks
- `perfect_ssim_non_lfv_blocks.csv` - SSIM=1.0 non-LFV blocks
- `perfect_ssim_summary.csv` - Summary statistics
- `perfect_ssim_comparison_report.md` - Comparison report
- `checksums_perfect_ssim.txt` - SHA-256 checksums
- `analysis_script_manifest.txt` - Script hash

**Key Insight:** Even with perfect reconstruction (SSIM=1.0), degradation can occur.

**Time:** ~2-5 minutes

---

## 5. Catastrophic Failure Analysis

Analyze extreme failures (SSIM ≤ 0.01).

### 5.1 Extract Catastrophic Blocks

```bash
python extract_catastrophic_blocks_db.py \
  --db_path ground_truth_analysis.db \
  --output_dir output \
  --ssim_threshold 0.01
```

**Generated Files:**
- `catastrophic_blocks.csv` - Block details (SSIM ≤ 0.01)
- `catastrophic_summary.csv` - Summary statistics
- `catastrophic_by_image.csv` - Per-image aggregation
- `checksums_catastrophic.txt` - SHA-256 checksums
- `analysis_script_manifest.txt` - Script hash

**Time:** ~1-3 minutes

### 5.2 FDC Analysis (Failure Dominance Coefficient)

Identify which delta factors dominate catastrophic failures.

```bash
python analyze_catastrophic_failure_factors.py \
  --catastrophic_csv output/catastrophic_blocks.csv \
  --output_dir output
```

**FDC Definition:**
```
FDC_i = |Delta_i| / Σ|Delta_j|
```

**Generated Files:**
- `catastrophic_fdc_by_block.csv` - Per-block FDC details
- `catastrophic_fdc_summary.csv` - Factor statistics
- `catastrophic_dominant_factors.csv` - Dominant factor distribution
- `catastrophic_fdc_report.md` - Comprehensive report
- `checksums_catastrophic_fdc.txt` - SHA-256 checksums
- `analysis_script_manifest.txt` - Script hash

**Time:** ~30 seconds

### 5.3 Threshold Analysis (ROC Curves)

Calculate optimal collapse thresholds for all delta factors.

```bash
python analyze_catastrophic_thresholds.py \
  --db_path ground_truth_analysis.db \
  --output_dir output
```

**Analysis Method:**
- ROC curve analysis for all 10 delta factors
- Youden Index optimization (Sensitivity + Specificity - 1)
- Mann-Whitney U test for statistical significance
- AUC ranking for discriminative power

**Generated Files:**
- `catastrophic_thresholds_summary.csv` - Optimal thresholds (AUC ranked)
- `catastrophic_thresholds_report.md` - Engineering proof report
- `checksums_catastrophic_thresholds.txt` - SHA-256 checksums
- `analysis_script_manifest.txt` - Script hash

**Benefits:**
- No 20GB CSV generation required
- Memory-efficient (DB direct access)
- Fast execution (seconds instead of minutes)

**Time:** ~10-30 seconds

---

## 6. Spatial Distribution Analysis

Analyze boundary vs center block distribution.

```bash
# Option 1: Summary only (recommended)
python analyze_spatial_distribution_db.py \
  --db_path ground_truth_analysis.db \
  --output_dir output

# Option 2: With detailed CSV (~20GB)
python analyze_spatial_distribution_db.py \
  --db_path ground_truth_analysis.db \
  --output_dir output \
  --export_detailed_csv
```

**Generated Files:**
- `spatial_distribution_analysis.csv` - Per-image summary (lightweight)
- `spatial_distribution_detailed.csv` - All blocks (optional, ~20GB)
- `checksums_spatial_distribution.txt` - SHA-256 checksums
- `analysis_script_manifest.txt` - Script hash

**Boundary Definition (2-block margin):**
- First 2 layers: `row IN (0, 1)` or `col IN (0, 1)`
- Last 2 layers: `row IN (126, 127)` or `col IN (126, 127)` (for 128×128 grid)
- Margin: 16 pixels (2 blocks × 8 pixels/block)

**Time:**
- Summary only: ~2-5 minutes
- With detailed CSV: ~10-20 minutes

---

## 7. Data Integrity Verification

### 7.1 Verify Checksums

```bash
python verify_checksums.py --checksums_file output/checksums.txt
```

**Output Example (Success):**
```
============================================================
Data Integrity Verification
============================================================
✓ lfv_blocks.csv: OK
✓ lfv_summary.csv: OK

============================================================
✓ All files verified successfully!
  Data integrity confirmed.
============================================================
```

### 7.2 Verify Database

```bash
# On Linux/Mac
sha256sum ground_truth_analysis.db

# On Windows (PowerShell)
Get-FileHash ground_truth_analysis.db -Algorithm SHA256
```

Compare with hash in `ground_truth_manifest.txt`.

---

## Complete Workflow Example

```bash
# 1. Import data
python import_ground_truth_data.py \
  --root_dir detailed_20251115_060653 \
  --images_base_dir images_base \
  --db_path ground_truth_analysis.db

# 2. Calculate delta thresholds
python analyze_delta_statistics.py \
  --db_path ground_truth_analysis.db \
  --ssim_threshold 0.95 \
  --output_dir output

# 3. Extract LFV blocks
python extract_lfv_blocks_db.py \
  --db_path ground_truth_analysis.db \
  --output_dir output \
  --ssim_threshold 0.95 \
  --artifact_threshold 0.05 \
  --noise_threshold 0.02 \
  --texture_threshold -0.03 \
  --sharpness_threshold -0.5 \
  --edges_threshold -2.0

# 4. Perfect SSIM analysis
python extract_perfect_ssim_blocks_db.py \
  --db_path ground_truth_analysis.db \
  --lfv_csv output/lfv_blocks.csv \
  --output_dir output

# 5. Catastrophic failure analysis
python extract_catastrophic_blocks_db.py \
  --db_path ground_truth_analysis.db \
  --output_dir output

python analyze_catastrophic_failure_factors.py \
  --catastrophic_csv output/catastrophic_blocks.csv \
  --output_dir output

python analyze_catastrophic_thresholds.py \
  --db_path ground_truth_analysis.db \
  --output_dir output

# 6. Spatial distribution
python analyze_spatial_distribution_db.py \
  --db_path ground_truth_analysis.db \
  --output_dir output

# 7. Boundary bias analysis
python analyze_boundary_bias_causes.py \
  --lfv_csv output/lfv_blocks.csv \
  --output_dir output

# 8. Verify data integrity
python verify_checksums.py --checksums_file output/checksums.txt
```

---

## Output File Organization

```
output/
├── lfv_blocks.csv                          # LFV detection
├── lfv_summary.csv
├── perfect_ssim_lfv_blocks.csv             # Perfect SSIM
├── perfect_ssim_summary.csv
├── catastrophic_blocks.csv                 # Catastrophic failures
├── catastrophic_fdc_by_block.csv           # FDC analysis
├── catastrophic_fdc_summary.csv
├── catastrophic_thresholds_summary.csv     # ROC thresholds
├── spatial_distribution_analysis.csv       # Spatial analysis
├── boundary_bias_analysis.csv              # Boundary bias
├── delta_thresholds_ssim0.95_*.csv         # Delta thresholds
├── checksums*.txt                          # SHA-256 checksums
└── analysis_script_manifest.txt            # Script hashes
```

---

## Troubleshooting

### Database Not Found
```
Error: Database not found: ground_truth_analysis.db
```
**Solution:** Run `import_ground_truth_data.py` first.

### Missing LFV CSV
```
Error: lfv_blocks.csv not found
```
**Solution:** Run `extract_lfv_blocks_db.py` first.

### Checksum Mismatch
```
❌ lfv_blocks.csv: FAILED
```
**Solution:** File may be modified or corrupted. Re-run extraction.

---

## Performance Tips

1. **Use SSD**: Database operations are I/O intensive
2. **Sufficient RAM**: 8GB+ recommended for large datasets
3. **Skip detailed CSV**: Use `--export_detailed_csv` only when needed
4. **DB direct access**: Prefer scripts that query DB directly (faster)

---

## See Also

- [DATA_INTEGRITY_GUIDE.md](DATA_INTEGRITY_GUIDE.md) - SHA-256 checksums and reproducibility
- [GROUND_TRUTH_ANALYSIS_GUIDE.md](GROUND_TRUTH_ANALYSIS_GUIDE.md) - Detailed analysis methodology
- [LFV_INPUT_DATA_SPECIFICATION.md](LFV_INPUT_DATA_SPECIFICATION.md) - Data format requirements
- [README.md](README.md) - Project overview
