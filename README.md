# LFV-CPS: Local Failure Verification - Causality & Proof System

**A comprehensive system for detecting and analyzing local quality failures in AI-generated images through multi-scale block-wise analysis.**

> **日本語版:** [Readme_jp.txt](Readme_jp.txt) | **English Translation:** [Readme_en_translated.txt](Readme_en_translated.txt)

## Overview

LFV-CPS identifies the **Local Failure Verification (LFV) paradox**: blocks with high structural similarity (SSIM) but significant perceptual degradation. This system provides:

- **Ground Truth Database**: SQLite-based storage for 7GB+ of analysis data
- **Multi-scale Analysis**: 8×8 pixel block-level metrics with spatial distribution
- **Catastrophic Failure Detection**: SSIM ≤ 0.01 collapse mode analysis
- **Statistical Proof**: ROC curves, FDC analysis, boundary bias verification
- **Data Integrity**: SHA-256 checksums for reproducibility

---

## Key Features

### 1. LFV Detection
- High SSIM (≥0.95) + Degradation (Δartifact, Δnoise, etc.)
- Boundary vs Center spatial distribution
- Perfect SSIM (=1.0) paradox analysis

### 2. Catastrophic Failure Analysis
- SSIM ≤ 0.01 extreme failures
- Failure Dominance Coefficient (FDC)
- ROC curve threshold optimization
- Engineering proof for collapse triggers

### 3. Data Integrity
- SHA-256 checksums for all outputs
- Script hash recording for reproducibility
- Complete manifest with source file hashes
- Verification tools included

### 4. Dual Interface
- **CLI**: Complete workflow with all analysis scripts
- **GUI**: User-friendly Tkinter interface (`main.py`)

---

## Quick Start

### Installation

```bash
# Clone repository
git clone https://github.com/nyanyaco-ja/LFV-CPS.git
cd LFV-CPS

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### Basic Workflow (CLI)

```bash
# 1. Import ground truth data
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
  --artifact_threshold 0.05

# 4. Catastrophic failure analysis
python extract_catastrophic_blocks_db.py \
  --db_path ground_truth_analysis.db \
  --output_dir output

python analyze_catastrophic_thresholds.py \
  --db_path ground_truth_analysis.db \
  --output_dir output

# 5. Verify data integrity
python verify_checksums.py --checksums_file output/checksums.txt
```

### GUI Interface

```bash
python main.py
```

The GUI provides:
- 2-column layout for Ground Truth analysis
- One-click execution of all analysis steps
- Auto-detection of latest analysis folders
- Real-time log output

---

## Documentation

### Core Guides
- **[CLI_ANALYSIS_GUIDE.md](CLI_ANALYSIS_GUIDE.md)** - Complete CLI workflow and commands
- **[DATA_INTEGRITY_GUIDE.md](DATA_INTEGRITY_GUIDE.md)** - SHA-256 checksums and verification
- **[GROUND_TRUTH_ANALYSIS_GUIDE.md](GROUND_TRUTH_ANALYSIS_GUIDE.md)** - Detailed methodology

### Data Specifications
- **[LFV_INPUT_DATA_SPECIFICATION.md](LFV_INPUT_DATA_SPECIFICATION.md)** - Required data format
- **[LFV_THRESHOLD_RATIONALE.md](LFV_THRESHOLD_RATIONALE.md)** - Threshold justification

### Analysis Methods
- **[ANALYSIS_METHODS.md](ANALYSIS_METHODS.md)** - Statistical methods overview
- **[gui_operation_guide.md](gui_operation_guide.md)** - GUI usage instructions

---

## Project Structure

```
LFV-CPS/
├── main.py                                    # GUI application
├── import_ground_truth_data.py                # Database import
├── extract_lfv_blocks_db.py                   # LFV detection
├── extract_perfect_ssim_blocks_db.py          # Perfect SSIM analysis
├── extract_catastrophic_blocks_db.py          # Catastrophic failure extraction
├── analyze_catastrophic_failure_factors.py    # FDC analysis
├── analyze_catastrophic_thresholds.py         # ROC threshold analysis
├── analyze_spatial_distribution_db.py         # Spatial distribution
├── analyze_delta_statistics.py                # Delta threshold calculation
├── analyze_boundary_bias_causes.py            # Boundary bias analysis
├── verify_checksums.py                        # Data integrity verification
├── requirements.txt                           # Python dependencies
├── .gitignore                                 # Git ignore rules
├── README.md                                  # This file
├── CLI_ANALYSIS_GUIDE.md                      # CLI workflow guide
├── DATA_INTEGRITY_GUIDE.md                    # Integrity verification guide
└── docs_archive/                              # Old documentation (not tracked)
```

---

## Analysis Pipeline

```mermaid
graph LR
    A[Original Images] --> B[Processed Images]
    A --> C[import_ground_truth_data.py]
    B --> C
    C --> D[ground_truth_analysis.db]

    D --> E1[extract_lfv_blocks_db.py]
    D --> E2[extract_perfect_ssim_blocks_db.py]
    D --> E3[extract_catastrophic_blocks_db.py]
    D --> E4[analyze_spatial_distribution_db.py]
    D --> E5[analyze_delta_statistics.py]

    E3 --> F1[analyze_catastrophic_failure_factors.py]
    E3 --> F2[analyze_catastrophic_thresholds.py]
    E1 --> F3[analyze_boundary_bias_causes.py]

    E1 --> G[verify_checksums.py]
    E2 --> G
    E3 --> G
    F1 --> G
    F2 --> G
```

---

## Key Concepts

### LFV Paradox
Blocks with **high structural similarity (SSIM ≥ 0.95)** but **significant perceptual degradation**:
- Increased artifacts
- Increased noise
- Decreased texture
- Decreased sharpness
- Decreased edge clarity

### Boundary Definition (2-block margin)
- **Boundary blocks**: First/last 2 layers (16 pixels)
  - `row ∈ {0, 1, 126, 127}`
  - `col ∈ {0, 1, 126, 127}`
- **Center blocks**: All other blocks
  - Pure processing failures (no boundary effects)

### Catastrophic Failure
Extreme processing failures with **SSIM ≤ 0.01**:
- Complete structural collapse
- Dominated by ΔSharpness (98% in typical datasets)
- Predictable via ROC curve thresholds

### Failure Dominance Coefficient (FDC)
```
FDC_i = |Δ_i| / Σ|Δ_j|
```
Quantifies which delta factor dominates failures (range: 0-1).

---

## Requirements

- Python 3.8+
- 8GB+ RAM (recommended)
- 10GB+ free disk space
- SSD recommended for database operations

### Key Dependencies
- pandas
- numpy
- scikit-learn
- scipy
- Pillow
- opencv-python
- tkinter (for GUI)

---

## Output Files

All analysis scripts generate:
- **CSV files**: Analysis results
- **Checksums**: SHA-256 for data integrity
- **Script manifest**: Hash of analysis script
- **Reports**: Markdown summaries (where applicable)

Example output structure:
```
output/
├── lfv_blocks.csv
├── lfv_summary.csv
├── catastrophic_blocks.csv
├── catastrophic_fdc_summary.csv
├── catastrophic_thresholds_summary.csv
├── checksums*.txt
└── analysis_script_manifest.txt
```

---

## Data Integrity

All outputs include SHA-256 checksums for verification:

```bash
python verify_checksums.py --checksums_file output/checksums.txt
```

Output:
```
✓ lfv_blocks.csv: OK
✓ lfv_summary.csv: OK
✓ All files verified successfully!
```

See [DATA_INTEGRITY_GUIDE.md](DATA_INTEGRITY_GUIDE.md) for details.

---

## Performance

### Database Import
- 1817 images: ~10-30 minutes
- Output: ~7GB database + manifest

### Analysis Scripts
- LFV extraction: ~2-10 minutes
- Catastrophic analysis: ~1-3 minutes
- ROC threshold analysis: ~10-30 seconds (DB direct access)
- Spatial distribution: ~2-5 minutes (summary only)

---

## Citation

If you use this system in your research, please cite:

```bibtex
@software{lfv_cps_2025,
  title={LFV-CPS: Local Failure Verification - Causality \& Proof System},
  author={mohumohu neco},
  year={2025},
  url={https://github.com/nyanyaco-ja/LFV-CPS},
  license={CC BY-NC 4.0}
}
```

**Attribution Example:**
"Based on LFV-CPS by mohumohu neco (https://github.com/nyanyaco-ja/LFV-CPS), licensed under CC BY-NC 4.0"

---

## License

[![License: CC BY-NC 4.0](https://img.shields.io/badge/License-CC%20BY--NC%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-nc/4.0/)

**CC BY-NC 4.0 (Creative Commons Attribution-NonCommercial 4.0 International)**

This project is licensed under CC BY-NC 4.0. See [LICENSE](LICENSE) file for details.

### ✅ Free for Non-Commercial Use
- Academic research and publications
- Educational purposes
- Personal projects
- Open-source contributions

### ❌ Commercial Use Requires License
- Corporate/Enterprise use
- Manufacturing QA systems
- Commercial services (SaaS, consulting)
- Internal business operations
- Industry-academia collaborations by for-profit companies

**Commercial Licensing Contact:** s.shiny.n.works@gmail.com

**Full License Details:**
- English: [LICENSE](LICENSE)
- Japanese: [Readme_jp.txt](Readme_jp.txt)
- English Translation: [Readme_en_translated.txt](Readme_en_translated.txt)

---

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Commit with descriptive messages
4. Submit a pull request

---

## Support

For questions or issues:
- Open an issue on GitHub
- Refer to documentation in `/docs` directory
- Check [CLI_ANALYSIS_GUIDE.md](CLI_ANALYSIS_GUIDE.md) for command examples

---

## Acknowledgments

**Copyright © 2025 mohumohu neco**

This system is developed for rigorous analysis of AI-generated image quality with focus on:
- Reproducibility (SHA-256 checksums)
- Statistical rigor (ROC curves, Mann-Whitney U tests)
- Engineering proof (FDC, threshold analysis)
- Academic transparency (complete source file manifests)

**Repository:** https://github.com/nyanyaco-ja/LFV-CPS
