"""
LFV分析結果の可視化とレポート生成スクリプト

LFVブロックの検証結果を図とリストで表示・保存します：
- SSIM分布ヒストグラム
- 劣化因子別の棒グラフ
- 検出基準別の円グラフ
- 画像ごとのLFV率比較
- 空間分布の可視化
- 典型的LFV例のリスト
- 詳細分析レポート（Markdown）
"""

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
import argparse
import os
import numpy as np

# 日本語フォント設定
matplotlib.rcParams['font.family'] = 'DejaVu Sans'
matplotlib.rcParams['axes.unicode_minus'] = False

def analyze_lfv_results(lfv_blocks_csv, lfv_summary_csv, lfv_by_image_csv, output_dir):
    """
    LFV結果を分析し、図とレポートを生成

    Parameters:
    -----------
    lfv_blocks_csv : str
        lfv_blocks.csvのパス
    lfv_summary_csv : str
        lfv_summary.csvのパス
    lfv_by_image_csv : str
        lfv_by_image.csvのパス
    output_dir : str
        出力ディレクトリ
    """
    print("=" * 70)
    print("LFV Analysis Results - Visualization and Report Generation")
    print("=" * 70)

    # データ読み込み
    print("\nLoading data...")
    df_blocks = pd.read_csv(lfv_blocks_csv)
    df_summary = pd.read_csv(lfv_summary_csv)
    df_by_image = pd.read_csv(lfv_by_image_csv)

    os.makedirs(output_dir, exist_ok=True)

    # レポート生成
    report_lines = []
    report_lines.append("# LFV Analysis Report\n")
    report_lines.append(f"Generated from: {os.path.basename(lfv_blocks_csv)}\n\n")

    # ========================================
    # 1. SSIM統計と分布
    # ========================================
    print("\n1. Analyzing SSIM distribution...")
    ssim_min = df_blocks['local_ssim'].min()
    ssim_max = df_blocks['local_ssim'].max()
    ssim_mean = df_blocks['local_ssim'].mean()
    ssim_median = df_blocks['local_ssim'].median()
    ssim_below_09 = (df_blocks['local_ssim'] < 0.9).sum()

    report_lines.append("## 1. SSIM Statistics\n\n")
    report_lines.append(f"- Total LFV Blocks: {len(df_blocks):,}\n")
    report_lines.append(f"- SSIM Min: {ssim_min:.4f}\n")
    report_lines.append(f"- SSIM Max: {ssim_max:.4f}\n")
    report_lines.append(f"- SSIM Mean: {ssim_mean:.4f}\n")
    report_lines.append(f"- SSIM Median: {ssim_median:.4f}\n")
    report_lines.append(f"- SSIM < 0.9: {ssim_below_09} blocks (Error check)\n\n")

    if ssim_below_09 > 0:
        report_lines.append("**WARNING**: Some blocks have SSIM < 0.9. This may indicate an error.\n\n")
    else:
        report_lines.append("**VERIFIED**: All LFV blocks have SSIM >= 0.9 (Correct implementation)\n\n")

    # SSIM分布ヒストグラム
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(df_blocks['local_ssim'], bins=50, edgecolor='black', alpha=0.7)
    ax.axvline(0.9, color='red', linestyle='--', linewidth=2, label='SSIM Threshold (>= 0.9)')
    ax.axvline(ssim_mean, color='green', linestyle='--', linewidth=2, label=f'Mean: {ssim_mean:.4f}')
    ax.set_xlabel('SSIM Value', fontsize=12)
    ax.set_ylabel('Number of Blocks', fontsize=12)
    ax.set_title('LFV Blocks - SSIM Distribution\n(High SSIM but Locally Degraded)', fontsize=14)
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    ssim_dist_path = os.path.join(output_dir, 'lfv_ssim_distribution.png')
    plt.savefig(ssim_dist_path, dpi=150)
    plt.close()
    print(f"  Saved: {ssim_dist_path}")

    # ========================================
    # 2. 劣化因子別の検出数
    # ========================================
    print("\n2. Analyzing degradation factors...")

    degradation_factors = {}

    # Delta基準
    if 'delta_artifact_block' in df_blocks.columns:
        degradation_factors['Delta Artifact > 5.0'] = (df_blocks['delta_artifact_block'] > 5.0).sum()
    if 'delta_artifact_ringing' in df_blocks.columns:
        degradation_factors['Delta Ringing > 2.5'] = (df_blocks['delta_artifact_ringing'] > 2.5).sum()
    if 'delta_texture' in df_blocks.columns:
        degradation_factors['Delta Texture > 3.0'] = (df_blocks['delta_texture'] > 3.0).sum()
    if 'delta_sharpness' in df_blocks.columns:
        degradation_factors['Delta Sharpness < -100'] = (df_blocks['delta_sharpness'] < -100).sum()
    if 'delta_edges' in df_blocks.columns:
        degradation_factors['Delta Edges < -5.0'] = (df_blocks['delta_edges'] < -5.0).sum()
    if 'delta_noise' in df_blocks.columns:
        degradation_factors['Delta Noise > 0.05'] = (df_blocks['delta_noise'] > 0.05).sum()

    # Absolute基準
    if 'artifact_block_original_block' in df_blocks.columns:
        degradation_factors['Abs Artifact > 15.0'] = (df_blocks['artifact_block_original_block'] > 15.0).sum()
    if 'noise_original_block' in df_blocks.columns:
        degradation_factors['Abs Noise > 0.15'] = (df_blocks['noise_original_block'] > 0.15).sum()
    if 'artifact_ringing_original_block' in df_blocks.columns:
        degradation_factors['Abs Ringing > 8.0'] = (df_blocks['artifact_ringing_original_block'] > 8.0).sum()

    report_lines.append("## 2. Degradation Factors Detection\n\n")
    report_lines.append("| Factor | Count | Percentage |\n")
    report_lines.append("|--------|------:|-----------:|\n")

    for factor, count in degradation_factors.items():
        percentage = count / len(df_blocks) * 100
        report_lines.append(f"| {factor} | {count:,} | {percentage:.2f}% |\n")

    report_lines.append("\n")

    # 劣化因子別の棒グラフ
    fig, ax = plt.subplots(figsize=(12, 6))
    factors = list(degradation_factors.keys())
    counts = list(degradation_factors.values())
    colors = ['#FF6B6B' if 'Delta' in f else '#4ECDC4' for f in factors]

    bars = ax.barh(factors, counts, color=colors, edgecolor='black')
    ax.set_xlabel('Number of Blocks', fontsize=12)
    ax.set_title('LFV Blocks - Degradation Factors Detection\n(Multi-Factor Analysis)', fontsize=14)
    ax.grid(True, axis='x', alpha=0.3)

    # 値ラベル追加
    for bar, count in zip(bars, counts):
        width = bar.get_width()
        ax.text(width, bar.get_y() + bar.get_height()/2,
                f' {count:,} ({count/len(df_blocks)*100:.1f}%)',
                va='center', fontsize=9)

    plt.tight_layout()
    degradation_path = os.path.join(output_dir, 'lfv_degradation_factors.png')
    plt.savefig(degradation_path, dpi=150)
    plt.close()
    print(f"  Saved: {degradation_path}")

    # ========================================
    # 3. 検出基準の内訳
    # ========================================
    print("\n3. Analyzing detection criteria breakdown...")

    # Delta基準
    delta_conditions = pd.Series([False] * len(df_blocks))
    if 'delta_artifact_block' in df_blocks.columns:
        delta_conditions |= (df_blocks['delta_artifact_block'] > 5.0)
    if 'delta_artifact_ringing' in df_blocks.columns:
        delta_conditions |= (df_blocks['delta_artifact_ringing'] > 2.5)
    if 'delta_texture' in df_blocks.columns:
        delta_conditions |= (df_blocks['delta_texture'] > 3.0)
    if 'delta_sharpness' in df_blocks.columns:
        delta_conditions |= (df_blocks['delta_sharpness'] < -100)
    if 'delta_edges' in df_blocks.columns:
        delta_conditions |= (df_blocks['delta_edges'] < -5.0)
    if 'delta_noise' in df_blocks.columns:
        delta_conditions |= (df_blocks['delta_noise'] > 0.05)

    # Absolute基準
    absolute_conditions = pd.Series([False] * len(df_blocks))
    if 'artifact_block_original_block' in df_blocks.columns:
        absolute_conditions |= (df_blocks['artifact_block_original_block'] > 15.0)
    if 'noise_original_block' in df_blocks.columns:
        absolute_conditions |= (df_blocks['noise_original_block'] > 0.15)
    if 'artifact_ringing_original_block' in df_blocks.columns:
        absolute_conditions |= (df_blocks['artifact_ringing_original_block'] > 8.0)

    delta_only = delta_conditions & ~absolute_conditions
    absolute_only = ~delta_conditions & absolute_conditions
    both = delta_conditions & absolute_conditions

    criteria_counts = {
        'Delta Only\n(AI-induced)': delta_only.sum(),
        'Absolute Only\n(Original high)': absolute_only.sum(),
        'Both Criteria\n(Original + AI)': both.sum()
    }

    report_lines.append("## 3. Detection Criteria Breakdown\n\n")
    report_lines.append("| Criteria | Count | Percentage |\n")
    report_lines.append("|----------|------:|-----------:|\n")
    for criteria, count in criteria_counts.items():
        percentage = count / len(df_blocks) * 100
        report_lines.append(f"| {criteria.replace(chr(10), ' ')} | {count:,} | {percentage:.2f}% |\n")
    report_lines.append("\n")

    # 円グラフ
    fig, ax = plt.subplots(figsize=(10, 8))
    colors_pie = ['#FF6B6B', '#4ECDC4', '#95E1D3']
    wedges, texts, autotexts = ax.pie(
        criteria_counts.values(),
        labels=criteria_counts.keys(),
        autopct='%1.1f%%',
        colors=colors_pie,
        startangle=90,
        textprops={'fontsize': 11}
    )

    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_weight('bold')

    ax.set_title('LFV Detection Criteria Breakdown\n(Dual-Criteria Approach)', fontsize=14)
    plt.tight_layout()
    criteria_path = os.path.join(output_dir, 'lfv_detection_criteria.png')
    plt.savefig(criteria_path, dpi=150)
    plt.close()
    print(f"  Saved: {criteria_path}")

    # ========================================
    # 4. 画像ごとのLFV率
    # ========================================
    print("\n4. Analyzing LFV rate by image...")

    report_lines.append("## 4. LFV Rate by Image\n\n")
    report_lines.append("| Image ID | LFV Count | Total Blocks | LFV Rate |\n")
    report_lines.append("|----------|----------:|-------------:|---------:|\n")

    for _, row in df_by_image.iterrows():
        report_lines.append(f"| {row['image_id']} | {row['lfv_count']:,} | {row['total_blocks']:,} | {row['lfv_rate']:.2f}% |\n")

    report_lines.append("\n")

    # 画像ごとの棒グラフ
    fig, ax = plt.subplots(figsize=(10, 6))
    x_pos = np.arange(len(df_by_image))
    bars = ax.bar(x_pos, df_by_image['lfv_rate'], color='#FF6B6B', edgecolor='black')
    ax.set_xlabel('Image ID', fontsize=12)
    ax.set_ylabel('LFV Rate (%)', fontsize=12)
    ax.set_title('LFV Rate by Image\n(Image Content Dependency)', fontsize=14)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(df_by_image['image_id'], rotation=45, ha='right')
    ax.grid(True, axis='y', alpha=0.3)

    # 値ラベル
    for bar, rate in zip(bars, df_by_image['lfv_rate']):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2, height,
                f'{rate:.2f}%',
                ha='center', va='bottom', fontsize=10)

    plt.tight_layout()
    by_image_path = os.path.join(output_dir, 'lfv_by_image.png')
    plt.savefig(by_image_path, dpi=150)
    plt.close()
    print(f"  Saved: {by_image_path}")

    # ========================================
    # 5. 空間分布
    # ========================================
    print("\n5. Analyzing spatial distribution...")

    if 'block_type' in df_blocks.columns:
        boundary_count = (df_blocks['block_type'] == 'boundary').sum()
        center_count = (df_blocks['block_type'] == 'center').sum()

        boundary_rate = df_summary[df_summary['metric'] == 'boundary_lfv_rate_percent']['value'].values[0]
        center_rate = df_summary[df_summary['metric'] == 'center_lfv_rate_percent']['value'].values[0]
        bias_ratio = df_summary[df_summary['metric'] == 'boundary_bias_ratio']['value'].values[0]

        report_lines.append("## 5. Spatial Distribution\n\n")
        report_lines.append(f"- Boundary LFV: {boundary_count:,} blocks ({boundary_rate:.2f}%)\n")
        report_lines.append(f"- Center LFV: {center_count:,} blocks ({center_rate:.2f}%)\n")
        report_lines.append(f"- Boundary Bias Ratio: {bias_ratio:.2f}x\n\n")

        if bias_ratio < 1.0:
            report_lines.append("**VERIFIED**: Center-concentrated distribution (Correct LFV theory)\n\n")
        else:
            report_lines.append("**WARNING**: Boundary-biased distribution (May indicate absolute degradation)\n\n")

        # 空間分布の棒グラフ
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

        # 左: ブロック数
        regions = ['Boundary', 'Center']
        counts = [boundary_count, center_count]
        colors_spatial = ['#FF6B6B', '#4ECDC4']

        bars1 = ax1.bar(regions, counts, color=colors_spatial, edgecolor='black')
        ax1.set_ylabel('Number of Blocks', fontsize=12)
        ax1.set_title('LFV Blocks by Region', fontsize=12)
        ax1.grid(True, axis='y', alpha=0.3)

        for bar, count in zip(bars1, counts):
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2, height,
                    f'{count:,}',
                    ha='center', va='bottom', fontsize=11)

        # 右: LFV率
        rates = [boundary_rate, center_rate]
        bars2 = ax2.bar(regions, rates, color=colors_spatial, edgecolor='black')
        ax2.set_ylabel('LFV Rate (%)', fontsize=12)
        ax2.set_title('LFV Rate by Region', fontsize=12)
        ax2.grid(True, axis='y', alpha=0.3)

        for bar, rate in zip(bars2, rates):
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2, height,
                    f'{rate:.2f}%',
                    ha='center', va='bottom', fontsize=11)

        plt.suptitle(f'Spatial Distribution (Bias Ratio: {bias_ratio:.2f}x)', fontsize=14)
        plt.tight_layout()
        spatial_path = os.path.join(output_dir, 'lfv_spatial_distribution.png')
        plt.savefig(spatial_path, dpi=150)
        plt.close()
        print(f"  Saved: {spatial_path}")

    # ========================================
    # 6. 典型的LFV例のリスト
    # ========================================
    print("\n6. Extracting typical LFV examples...")

    # SSIM > 0.95 のブロック（逆説的破綻の典型例）
    high_ssim_lfv = df_blocks[df_blocks['local_ssim'] > 0.95].copy()

    if len(high_ssim_lfv) > 0:
        # 劣化理由を特定
        def identify_degradation_reasons(row):
            reasons = []
            if 'delta_artifact_block' in row and row['delta_artifact_block'] > 5.0:
                reasons.append(f'Artifact:{row["delta_artifact_block"]:.2f}')
            if 'delta_artifact_ringing' in row and row['delta_artifact_ringing'] > 2.5:
                reasons.append(f'Ringing:{row["delta_artifact_ringing"]:.2f}')
            if 'delta_texture' in row and row['delta_texture'] > 3.0:
                reasons.append(f'Texture:{row["delta_texture"]:.2f}')
            if 'delta_sharpness' in row and row['delta_sharpness'] < -100:
                reasons.append(f'Sharpness:{row["delta_sharpness"]:.2f}')
            if 'delta_edges' in row and row['delta_edges'] < -5.0:
                reasons.append(f'Edges:{row["delta_edges"]:.2f}')
            return ' | '.join(reasons) if reasons else 'Unknown'

        high_ssim_lfv['degradation_reasons'] = high_ssim_lfv.apply(identify_degradation_reasons, axis=1)

        # 上位20件を抽出
        typical_examples = high_ssim_lfv.nlargest(20, 'local_ssim')[
            ['image_id', 'row', 'col', 'block_type', 'local_ssim', 'degradation_reasons']
        ]

        typical_path = os.path.join(output_dir, 'lfv_typical_examples.csv')
        typical_examples.to_csv(typical_path, index=False)
        print(f"  Saved: {typical_path}")

        report_lines.append("## 6. Typical LFV Examples (SSIM > 0.95)\n\n")
        report_lines.append("Top 10 examples showing paradoxical failure:\n\n")
        report_lines.append("| Image ID | Row | Col | SSIM | Degradation Reasons |\n")
        report_lines.append("|----------|----:|----:|-----:|---------------------|\n")

        for _, row in typical_examples.head(10).iterrows():
            report_lines.append(f"| {row['image_id']} | {row['row']} | {row['col']} | {row['local_ssim']:.4f} | {row['degradation_reasons']} |\n")

        report_lines.append("\n")

    # ========================================
    # レポート保存
    # ========================================
    print("\n7. Saving analysis report...")
    report_path = os.path.join(output_dir, 'lfv_analysis_report.md')
    with open(report_path, 'w', encoding='utf-8') as f:
        f.writelines(report_lines)
    print(f"  Saved: {report_path}")

    print("\n" + "=" * 70)
    print("LFV Analysis completed successfully!")
    print("=" * 70)
    print(f"\nGenerated files in: {output_dir}")
    print("  - lfv_ssim_distribution.png")
    print("  - lfv_degradation_factors.png")
    print("  - lfv_detection_criteria.png")
    print("  - lfv_by_image.png")
    print("  - lfv_spatial_distribution.png")
    print("  - lfv_typical_examples.csv")
    print("  - lfv_analysis_report.md")
    print()

def main():
    parser = argparse.ArgumentParser(description="Analyze and visualize LFV detection results")
    parser.add_argument('--lfv_blocks_csv', default='lfv_blocks.csv',
                       help='Path to lfv_blocks.csv')
    parser.add_argument('--lfv_summary_csv', default='lfv_summary.csv',
                       help='Path to lfv_summary.csv')
    parser.add_argument('--lfv_by_image_csv', default='lfv_by_image.csv',
                       help='Path to lfv_by_image.csv')
    parser.add_argument('--output_dir', default='.',
                       help='Output directory for analysis results')

    args = parser.parse_args()

    analyze_lfv_results(
        args.lfv_blocks_csv,
        args.lfv_summary_csv,
        args.lfv_by_image_csv,
        args.output_dir
    )

if __name__ == "__main__":
    main()
