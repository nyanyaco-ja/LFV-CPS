"""
破綻モード（Catastrophic Failure）の崩壊トリガー閾値分析

全10種類のDelta因子について、破綻群vs非破綻群の最適閾値を計算します。
ROC曲線、感度・特異度、AUC、統計的検定により工学的証明を提供します。

目的：
- ΔSharpness等の具体的な崩壊閾値を特定
- 破綻を予測可能な判定基準を提供
- 処理パラメータの最適化指針
"""

import pandas as pd
import numpy as np
import argparse
import os
import hashlib
from scipy import stats
from sklearn.metrics import roc_curve, auc
import warnings
warnings.filterwarnings('ignore')

def calculate_sha256(file_path):
    """ファイルのSHA-256ハッシュ値を計算"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def save_checksums(output_dir, file_list):
    """チェックサムファイルを保存"""
    checksums_path = os.path.join(output_dir, 'checksums_catastrophic_thresholds.txt')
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

def calculate_optimal_threshold(y_true, y_score, factor_name):
    """
    ROC曲線により最適閾値を計算（Youden Index最大化）

    Parameters:
    -----------
    y_true : array
        真のラベル（1=破綻, 0=非破綻）
    y_score : array
        スコア（Delta値）
    factor_name : str
        因子名（方向性判定用）

    Returns:
    --------
    dict : 最適閾値、感度、特異度、AUC等
    """
    # 負の閾値を持つ因子（sharpness, edges）は反転
    if 'sharpness' in factor_name or 'edges' in factor_name:
        # 小さいほど破綻 → 符号反転して大きいほど破綻に変換
        y_score = -y_score

    # ROC曲線計算
    fpr, tpr, thresholds = roc_curve(y_true, y_score)
    roc_auc = auc(fpr, tpr)

    # Youden Index = Sensitivity + Specificity - 1
    youden_index = tpr - fpr
    optimal_idx = np.argmax(youden_index)

    optimal_threshold = thresholds[optimal_idx]
    optimal_sensitivity = tpr[optimal_idx]
    optimal_specificity = 1 - fpr[optimal_idx]

    # 元の方向に戻す
    if 'sharpness' in factor_name or 'edges' in factor_name:
        optimal_threshold = -optimal_threshold

    return {
        'optimal_threshold': optimal_threshold,
        'sensitivity': optimal_sensitivity,
        'specificity': optimal_specificity,
        'auc': roc_auc,
        'youden_index': youden_index[optimal_idx],
        'fpr': fpr,
        'tpr': tpr,
        'thresholds': thresholds
    }

def analyze_catastrophic_thresholds(catastrophic_csv, all_blocks_csv, output_dir):
    """
    破綻トリガー閾値を全因子について分析

    Parameters:
    -----------
    catastrophic_csv : str
        catastrophic_blocks.csv のパス（破綻ブロック）
    all_blocks_csv : str
        全ブロックのCSV（または中心ブロックのみ）
        ※現実的には大量データなので、サンプリングまたはDB直接読み込みを推奨
    output_dir : str
        出力ディレクトリ
    """
    # Record analysis script before starting (for reproducibility)
    os.makedirs(output_dir, exist_ok=True)
    save_script_manifest(output_dir, __file__)

    print("=" * 80)
    print("CATASTROPHIC FAILURE THRESHOLD ANALYSIS")
    print("Optimal Threshold Calculation for All Delta Factors")
    print("=" * 80)
    print()

    # Load catastrophic blocks (破綻群)
    print(f"Loading catastrophic blocks from: {catastrophic_csv}")
    df_catastrophic = pd.read_csv(catastrophic_csv)

    # Filter center blocks only
    df_catastrophic_center = df_catastrophic[df_catastrophic['block_type'] == 'center'].copy()
    print(f"Total catastrophic blocks: {len(df_catastrophic):,}")
    print(f"Center catastrophic blocks: {len(df_catastrophic_center):,}")
    print()

    if len(df_catastrophic_center) == 0:
        print("Error: No center catastrophic blocks found.")
        return

    # Load all blocks (or sampled blocks)
    # Note: 実際の運用では、DBから中心ブロックのみを直接読み込むか、
    # またはサンプリングして比較することを推奨
    print(f"Loading all blocks from: {all_blocks_csv}")
    print("Note: For large datasets, consider sampling or DB-direct approach.")

    # 簡易実装：catastrophic_blocks.csvのみを使用
    # 破綻群はSSIM≤0.01の中心ブロック、非破綻群はSSIM>0.01の中心ブロック
    # ※all_blocks_csvが提供されない場合の代替案
    if not os.path.exists(all_blocks_csv):
        print(f"Warning: {all_blocks_csv} not found.")
        print("Using catastrophic_blocks.csv only (limited to catastrophic cases).")
        print("For complete analysis, provide all center blocks CSV.")
        df_all = df_catastrophic_center.copy()
    else:
        df_all = pd.read_csv(all_blocks_csv)
        print(f"Total blocks loaded: {len(df_all):,}")

    # Define delta factors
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

    # Filter center blocks and classify
    if 'block_type' in df_all.columns:
        df_all_center = df_all[df_all['block_type'] == 'center'].copy()
    else:
        df_all_center = df_all.copy()

    # Create binary label: 1 = catastrophic (SSIM ≤ 0.01), 0 = non-catastrophic
    if 'local_ssim' in df_all_center.columns:
        df_all_center['is_catastrophic'] = (df_all_center['local_ssim'] <= 0.01).astype(int)
    else:
        print("Error: 'local_ssim' column not found in all blocks CSV.")
        return

    catastrophic_count = df_all_center['is_catastrophic'].sum()
    non_catastrophic_count = len(df_all_center) - catastrophic_count

    print(f"\nData Classification:")
    print(f"  Catastrophic (SSIM ≤ 0.01): {catastrophic_count:,}")
    print(f"  Non-catastrophic (SSIM > 0.01): {non_catastrophic_count:,}")
    print()

    if catastrophic_count == 0 or non_catastrophic_count == 0:
        print("Error: Need both catastrophic and non-catastrophic samples.")
        return

    # Analyze each factor
    results = []

    print("=" * 80)
    print("ANALYZING OPTIMAL THRESHOLDS FOR EACH FACTOR")
    print("=" * 80)
    print()

    for factor in delta_factors:
        if factor not in df_all_center.columns:
            print(f"Warning: {factor} not found in data. Skipping.")
            continue

        print(f"Analyzing: {factor}")
        print("-" * 80)

        # Remove NaN values
        df_valid = df_all_center[[factor, 'is_catastrophic']].dropna()

        if len(df_valid) == 0:
            print(f"  No valid data for {factor}. Skipping.")
            continue

        # Separate groups
        catastrophic_values = df_valid[df_valid['is_catastrophic'] == 1][factor]
        non_catastrophic_values = df_valid[df_valid['is_catastrophic'] == 0][factor]

        # Basic statistics
        print(f"  Catastrophic group: n={len(catastrophic_values)}, "
              f"mean={catastrophic_values.mean():.4f}, "
              f"median={catastrophic_values.median():.4f}")
        print(f"  Non-catastrophic group: n={len(non_catastrophic_values)}, "
              f"mean={non_catastrophic_values.mean():.4f}, "
              f"median={non_catastrophic_values.median():.4f}")

        # Statistical test (Mann-Whitney U test)
        statistic, p_value = stats.mannwhitneyu(
            catastrophic_values,
            non_catastrophic_values,
            alternative='two-sided'
        )
        print(f"  Mann-Whitney U test: p-value = {p_value:.6e}")

        # Calculate optimal threshold using ROC
        y_true = df_valid['is_catastrophic'].values
        y_score = df_valid[factor].values

        threshold_result = calculate_optimal_threshold(y_true, y_score, factor)

        print(f"  Optimal threshold: {threshold_result['optimal_threshold']:.4f}")
        print(f"  Sensitivity: {threshold_result['sensitivity']:.4f}")
        print(f"  Specificity: {threshold_result['specificity']:.4f}")
        print(f"  AUC: {threshold_result['auc']:.4f}")
        print(f"  Youden Index: {threshold_result['youden_index']:.4f}")
        print()

        # Store results
        results.append({
            'factor': factor.replace('delta_', ''),
            'catastrophic_n': len(catastrophic_values),
            'catastrophic_mean': catastrophic_values.mean(),
            'catastrophic_median': catastrophic_values.median(),
            'catastrophic_std': catastrophic_values.std(),
            'non_catastrophic_n': len(non_catastrophic_values),
            'non_catastrophic_mean': non_catastrophic_values.mean(),
            'non_catastrophic_median': non_catastrophic_values.median(),
            'non_catastrophic_std': non_catastrophic_values.std(),
            'mann_whitney_u': statistic,
            'p_value': p_value,
            'optimal_threshold': threshold_result['optimal_threshold'],
            'sensitivity': threshold_result['sensitivity'],
            'specificity': threshold_result['specificity'],
            'auc': threshold_result['auc'],
            'youden_index': threshold_result['youden_index']
        })

    # Create summary DataFrame
    summary_df = pd.DataFrame(results)
    # Sort by AUC descending (best discriminators first)
    summary_df = summary_df.sort_values('auc', ascending=False)

    # === OUTPUT 1: Summary CSV ===
    summary_path = os.path.join(output_dir, 'catastrophic_thresholds_summary.csv')
    summary_df.to_csv(summary_path, index=False)
    print(f"✓ Saved: {summary_path}")
    print()

    # === OUTPUT 2: Report ===
    report_path = os.path.join(output_dir, 'catastrophic_thresholds_report.md')
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# Catastrophic Failure Threshold Analysis\n\n")
        f.write("## Overview\n\n")
        f.write(f"- **Catastrophic blocks (SSIM ≤ 0.01)**: {catastrophic_count:,}\n")
        f.write(f"- **Non-catastrophic blocks (SSIM > 0.01)**: {non_catastrophic_count:,}\n")
        f.write(f"- **Analysis**: Center blocks only (境界効果除外)\n\n")

        f.write("## Methodology\n\n")
        f.write("### Optimal Threshold Calculation\n\n")
        f.write("- **Method**: ROC curve with Youden Index maximization\n")
        f.write("- **Youden Index**: Sensitivity + Specificity - 1\n")
        f.write("- **Statistical Test**: Mann-Whitney U test\n\n")

        f.write("### Performance Metrics\n\n")
        f.write("- **AUC**: Area Under ROC Curve (discrimination power)\n")
        f.write("- **Sensitivity**: True Positive Rate (catastrophic detection rate)\n")
        f.write("- **Specificity**: True Negative Rate (false alarm avoidance)\n\n")

        f.write("## Results (Ranked by AUC)\n\n")
        f.write("| Rank | Factor | Optimal Threshold | Sensitivity | Specificity | AUC | p-value |\n")
        f.write("|------|--------|-------------------|-------------|-------------|-----|----------|\n")

        for idx, row in summary_df.iterrows():
            f.write(f"| {idx+1} | {row['factor']} | {row['optimal_threshold']:.4f} | "
                   f"{row['sensitivity']:.4f} | {row['specificity']:.4f} | "
                   f"{row['auc']:.4f} | {row['p_value']:.2e} |\n")
        f.write("\n")

        # Top factor
        top = summary_df.iloc[0]
        f.write("## Key Findings\n\n")
        f.write(f"### **Top Discriminator: {top['factor']}**\n\n")
        f.write(f"- **Optimal Threshold**: {top['optimal_threshold']:.4f}\n")
        f.write(f"- **AUC**: {top['auc']:.4f} (discrimination power)\n")
        f.write(f"- **Sensitivity**: {top['sensitivity']*100:.1f}% (detects {top['sensitivity']*100:.1f}% of catastrophic cases)\n")
        f.write(f"- **Specificity**: {top['specificity']*100:.1f}% (avoids {top['specificity']*100:.1f}% of false alarms)\n")
        f.write(f"- **Statistical Significance**: p = {top['p_value']:.2e}\n\n")

        f.write("### Engineering Implication\n\n")
        f.write(f"**{top['factor']}の値が閾値（{top['optimal_threshold']:.4f}）を超えると、\n")
        f.write(f"破綻（SSIM≤0.01）が発生する確率が極めて高い。**\n\n")
        f.write("この閾値は：\n")
        f.write("- 破綻予測に使用可能\n")
        f.write("- 処理パラメータの最適化指針\n")
        f.write("- 品質保証の判定基準\n\n")

        # Distribution comparison
        f.write("## Distribution Statistics\n\n")
        f.write("| Factor | Group | N | Mean | Median | Std |\n")
        f.write("|--------|-------|--:|-----:|-------:|----:|\n")
        for _, row in summary_df.iterrows():
            f.write(f"| {row['factor']} | Catastrophic | {int(row['catastrophic_n'])} | "
                   f"{row['catastrophic_mean']:.4f} | {row['catastrophic_median']:.4f} | "
                   f"{row['catastrophic_std']:.4f} |\n")
            f.write(f"| {row['factor']} | Non-catastrophic | {int(row['non_catastrophic_n'])} | "
                   f"{row['non_catastrophic_mean']:.4f} | {row['non_catastrophic_median']:.4f} | "
                   f"{row['non_catastrophic_std']:.4f} |\n")
        f.write("\n")

    print(f"✓ Saved: {report_path}")
    print()

    # Calculate and save SHA-256 checksums
    print("=" * 80)
    print("Calculating SHA-256 checksums for data integrity...")
    print("=" * 80)
    output_files = [summary_path, report_path]
    save_checksums(output_dir, output_files)

    print()
    print("=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80)
    print()
    print("Generated files:")
    print(f"  1. {os.path.basename(summary_path)} - Threshold summary for all factors")
    print(f"  2. {os.path.basename(report_path)} - Comprehensive report")
    print(f"  3. checksums_catastrophic_thresholds.txt - SHA-256 checksums")
    print(f"  4. analysis_script_manifest.txt - Script hash")
    print()

def main():
    parser = argparse.ArgumentParser(
        description="Analyze optimal thresholds for catastrophic failure triggers"
    )
    parser.add_argument('--catastrophic_csv', required=True,
                       help='Path to catastrophic_blocks.csv')
    parser.add_argument('--all_blocks_csv', required=True,
                       help='Path to all center blocks CSV (or sampled blocks)')
    parser.add_argument('--output_dir', default='.',
                       help='Output directory for analysis results')

    args = parser.parse_args()

    if not os.path.exists(args.catastrophic_csv):
        print(f"Error: File not found: {args.catastrophic_csv}")
        return

    analyze_catastrophic_thresholds(
        args.catastrophic_csv,
        args.all_blocks_csv,
        args.output_dir
    )

if __name__ == "__main__":
    main()
