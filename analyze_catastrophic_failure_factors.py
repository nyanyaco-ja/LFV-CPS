"""
破綻モード（Catastrophic Failure）の主要因子分析

失敗支配係数（FDC: Failure Dominance Coefficient）を計算し、
中心ブロックでの破綻の主要因を客観的に特定します。

FDC定義:
  FDC_i = |Delta_i| / Σ|Delta_j|

  各劣化因子の絶対値の寄与度（0～1）
  支配因子: 最大FDCを持つ因子
"""

import pandas as pd
import argparse
import os
import hashlib
import numpy as np

def calculate_sha256(file_path):
    """ファイルのSHA-256ハッシュ値を計算"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def save_checksums(output_dir, file_list):
    """チェックサムファイルを保存"""
    checksums_path = os.path.join(output_dir, 'checksums_catastrophic_fdc.txt')
    with open(checksums_path, 'w', encoding='utf-8') as f:
        f.write("SHA-256 Checksums for Data Integrity Verification\n")
        f.write("=" * 60 + "\n")
        f.write(f"Generated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")

        for file_path in file_list:
            if os.path.exists(file_path):
                filename = os.path.basename(file_path)
                hash_value = calculate_sha256(file_path)
                f.write(f"SHA256({filename}) = {hash_value}\n")
                print(f"✓ SHA256({filename}) = {hash_value}")

    print(f"\n✓ Checksums saved to: {checksums_path}")
    return checksums_path

def save_script_manifest(output_dir, script_path):
    """
    分析スクリプトのハッシュ値を保存（再現性保証）

    Parameters:
    -----------
    output_dir : str
        出力ディレクトリ
    script_path : str
        実行中のスクリプトパス（通常は __file__）
    """
    manifest_path = os.path.join(output_dir, 'analysis_script_manifest.txt')

    script_name = os.path.basename(script_path)
    script_hash = calculate_sha256(script_path)

    print(f"\n{'='*60}")
    print("Recording analysis script for reproducibility...")
    print(f"{'='*60}")

    # 既存のマニフェストがあれば読み込む
    existing_entries = []
    if os.path.exists(manifest_path):
        with open(manifest_path, 'r', encoding='utf-8') as f:
            existing_entries = f.readlines()

    # 新しいエントリを追加
    with open(manifest_path, 'a', encoding='utf-8') as f:
        # 初回のみヘッダーを書き込む
        if not existing_entries:
            f.write("=" * 80 + "\n")
            f.write("ANALYSIS SCRIPT MANIFEST\n")
            f.write("Complete Record of Analysis Scripts for Reproducibility\n")
            f.write("=" * 80 + "\n\n")

        f.write(f"[{pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}]\n")
        f.write(f"Script: {script_name}\n")
        f.write(f"SHA-256: {script_hash}\n\n")

    print(f"✓ Script: {script_name}")
    print(f"✓ SHA-256: {script_hash}")
    print(f"✓ Manifest saved to: {manifest_path}")
    print(f"{'='*60}\n")

    return manifest_path

def analyze_catastrophic_failure_factors(catastrophic_csv, output_dir):
    """
    破綻モードの主要因子を分析（FDC: Failure Dominance Coefficient）

    Parameters:
    -----------
    catastrophic_csv : str
        catastrophic_blocks.csv のパス
    output_dir : str
        出力ディレクトリ
    """
    # Record analysis script before starting (for reproducibility)
    os.makedirs(output_dir, exist_ok=True)
    save_script_manifest(output_dir, __file__)

    print("=" * 80)
    print("CATASTROPHIC FAILURE FACTOR ANALYSIS")
    print("Failure Dominance Coefficient (FDC) Calculation")
    print("=" * 80)
    print()

    # Load catastrophic blocks
    print(f"Loading catastrophic blocks from: {catastrophic_csv}")
    df = pd.read_csv(catastrophic_csv)
    print(f"Total catastrophic blocks: {len(df):,}")

    # Filter center blocks only
    center_blocks = df[df['block_type'] == 'center'].copy()
    print(f"Center catastrophic blocks: {len(center_blocks):,}")
    print()

    if len(center_blocks) == 0:
        print("No center catastrophic blocks found. Analysis cannot proceed.")
        return

    # Define degradation factors
    delta_factors = [
        'delta_entropy',
        'delta_artifact_block',
        'delta_contrast',
        'delta_sharpness',
        'delta_texture',
        'delta_noise',
        'delta_edges',
        'delta_artifact_ringing',
        'delta_low_freq_ratio',
        'delta_high_freq_ratio'
    ]

    # Calculate absolute values
    print("Calculating absolute delta values...")
    for factor in delta_factors:
        center_blocks[f'abs_{factor}'] = center_blocks[factor].abs()

    # Calculate total absolute delta for each block
    abs_cols = [f'abs_{factor}' for factor in delta_factors]
    center_blocks['total_abs_delta'] = center_blocks[abs_cols].sum(axis=1)

    # Calculate FDC for each factor
    print("Calculating Failure Dominance Coefficient (FDC)...")
    for factor in delta_factors:
        fdc_col = f'fdc_{factor}'
        abs_col = f'abs_{factor}'
        # FDC = |Delta_i| / Σ|Delta_j|
        center_blocks[fdc_col] = center_blocks[abs_col] / center_blocks['total_abs_delta']

    # Identify dominant factor for each block
    fdc_cols = [f'fdc_{factor}' for factor in delta_factors]
    center_blocks['dominant_factor'] = center_blocks[fdc_cols].idxmax(axis=1).str.replace('fdc_', '')
    center_blocks['dominant_fdc'] = center_blocks[fdc_cols].max(axis=1)

    print(f"✓ FDC calculation complete for {len(center_blocks):,} blocks")
    print()

    # === OUTPUT 1: FDC by block ===
    fdc_by_block_path = os.path.join(output_dir, 'catastrophic_fdc_by_block.csv')
    output_cols = ['model_id', 'image_id', 'row', 'col', 'local_ssim', 'block_type'] + \
                  delta_factors + abs_cols + ['total_abs_delta'] + fdc_cols + \
                  ['dominant_factor', 'dominant_fdc']
    center_blocks[output_cols].to_csv(fdc_by_block_path, index=False)
    print(f"✓ Saved: {fdc_by_block_path}")
    print(f"  Rows: {len(center_blocks):,}")
    print()

    # === OUTPUT 2: FDC Summary Statistics ===
    print("=" * 80)
    print("FDC SUMMARY STATISTICS")
    print("=" * 80)
    print()

    summary_data = []
    for factor in delta_factors:
        fdc_col = f'fdc_{factor}'
        factor_data = {
            'factor': factor.replace('delta_', ''),
            'mean_fdc': center_blocks[fdc_col].mean(),
            'median_fdc': center_blocks[fdc_col].median(),
            'std_fdc': center_blocks[fdc_col].std(),
            'min_fdc': center_blocks[fdc_col].min(),
            'max_fdc': center_blocks[fdc_col].max(),
            'dominant_count': (center_blocks['dominant_factor'] == factor).sum(),
            'dominant_percentage': (center_blocks['dominant_factor'] == factor).sum() / len(center_blocks) * 100
        }
        summary_data.append(factor_data)

    summary_df = pd.DataFrame(summary_data)
    # Sort by mean FDC descending
    summary_df = summary_df.sort_values('mean_fdc', ascending=False)

    print(summary_df.to_string(index=False))
    print()

    fdc_summary_path = os.path.join(output_dir, 'catastrophic_fdc_summary.csv')
    summary_df.to_csv(fdc_summary_path, index=False)
    print(f"✓ Saved: {fdc_summary_path}")
    print()

    # === OUTPUT 3: Dominant Factors Distribution ===
    dominant_factors_path = os.path.join(output_dir, 'catastrophic_dominant_factors.csv')
    dominant_counts = center_blocks['dominant_factor'].value_counts().reset_index()
    dominant_counts.columns = ['factor', 'count']
    dominant_counts['percentage'] = dominant_counts['count'] / len(center_blocks) * 100
    dominant_counts = dominant_counts.sort_values('count', ascending=False)
    dominant_counts.to_csv(dominant_factors_path, index=False)
    print(f"✓ Saved: {dominant_factors_path}")
    print()

    # === OUTPUT 4: Markdown Report ===
    report_path = os.path.join(output_dir, 'catastrophic_fdc_report.md')
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# Catastrophic Failure Factor Analysis\n\n")
        f.write("## Failure Dominance Coefficient (FDC) Analysis\n\n")

        f.write("### Overview\n\n")
        f.write(f"- **Total catastrophic blocks**: {len(df):,}\n")
        f.write(f"- **Center catastrophic blocks**: {len(center_blocks):,}\n")
        f.write(f"- **Boundary catastrophic blocks**: {len(df) - len(center_blocks):,}\n")
        f.write(f"- **Analysis focus**: Center blocks only (境界効果なし)\n\n")

        f.write("### FDC Definition\n\n")
        f.write("```\n")
        f.write("FDC_i = |Delta_i| / Σ|Delta_j|\n")
        f.write("```\n\n")
        f.write("- **FDC_i**: Failure Dominance Coefficient for factor i\n")
        f.write("- **|Delta_i|**: Absolute value of delta for factor i\n")
        f.write("- **Σ|Delta_j|**: Sum of absolute deltas for all factors\n")
        f.write("- **Range**: 0 (no contribution) to 1 (complete dominance)\n\n")

        f.write("### Factor Rankings (by Mean FDC)\n\n")
        f.write("| Rank | Factor | Mean FDC | Median FDC | Dominant Count | Dominant % |\n")
        f.write("|------|--------|----------|------------|----------------|------------|\n")
        for idx, row in summary_df.iterrows():
            f.write(f"| {idx+1} | {row['factor']} | {row['mean_fdc']:.4f} | {row['median_fdc']:.4f} | {int(row['dominant_count'])} | {row['dominant_percentage']:.1f}% |\n")
        f.write("\n")

        f.write("### Dominant Factor Distribution\n\n")
        f.write("| Factor | Count | Percentage |\n")
        f.write("|--------|------:|-----------:|\n")
        for _, row in dominant_counts.iterrows():
            f.write(f"| {row['factor'].replace('delta_', '')} | {int(row['count'])} | {row['percentage']:.1f}% |\n")
        f.write("\n")

        # Top 3 factors
        top3 = summary_df.head(3)
        f.write("### Key Findings\n\n")
        f.write(f"**Top 3 Contributing Factors (by Mean FDC):**\n\n")
        for idx, row in top3.iterrows():
            f.write(f"{idx+1}. **{row['factor']}**: Mean FDC = {row['mean_fdc']:.4f}, Dominant in {row['dominant_percentage']:.1f}% of blocks\n")
        f.write("\n")

        # Top dominant factor
        top_dominant = dominant_counts.iloc[0]
        f.write(f"**Most Frequently Dominant Factor:**\n\n")
        f.write(f"- **{top_dominant['factor'].replace('delta_', '')}**: Dominant in {int(top_dominant['count'])} blocks ({top_dominant['percentage']:.1f}%)\n\n")

        f.write("### Interpretation\n\n")
        f.write("中心ブロックでの破綻は境界効果とは無関係な**純粋な処理失敗**です。\n\n")
        f.write("FDCが高い因子が主要な失敗要因であり、改善の優先順位を示します。\n\n")

        f.write("### Statistical Summary\n\n")
        f.write("```\n")
        f.write(summary_df.to_string(index=False))
        f.write("\n```\n\n")

    print(f"✓ Saved: {report_path}")
    print()

    # Calculate and save SHA-256 checksums for data integrity
    print("=" * 80)
    print("Calculating SHA-256 checksums for data integrity...")
    print("=" * 80)
    output_files = [
        fdc_by_block_path,
        fdc_summary_path,
        dominant_factors_path,
        report_path
    ]
    save_checksums(output_dir, output_files)

    print()
    print("=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80)
    print()
    print("Generated files:")
    print(f"  1. {os.path.basename(fdc_by_block_path)} - Detailed FDC by block")
    print(f"  2. {os.path.basename(fdc_summary_path)} - Factor summary statistics")
    print(f"  3. {os.path.basename(dominant_factors_path)} - Dominant factor distribution")
    print(f"  4. {os.path.basename(report_path)} - Comprehensive report")
    print(f"  5. checksums_catastrophic_fdc.txt - SHA-256 checksums")
    print(f"  6. analysis_script_manifest.txt - Script hash")
    print()

def main():
    parser = argparse.ArgumentParser(
        description="Analyze catastrophic failure factors using Failure Dominance Coefficient (FDC)"
    )
    parser.add_argument('--catastrophic_csv', required=True,
                       help='Path to catastrophic_blocks.csv')
    parser.add_argument('--output_dir', default='.',
                       help='Output directory for analysis results')

    args = parser.parse_args()

    if not os.path.exists(args.catastrophic_csv):
        print(f"Error: File not found: {args.catastrophic_csv}")
        return

    analyze_catastrophic_failure_factors(args.catastrophic_csv, args.output_dir)

if __name__ == "__main__":
    main()
