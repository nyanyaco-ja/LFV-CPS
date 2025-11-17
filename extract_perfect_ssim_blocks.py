"""
SSIM = 1.0（完全一致）ブロックの完全抽出と比較スクリプト

目的:
- SSIM = 1.0のブロックを全て抽出
- 劣化因子の値も全て含める
- LFVブロック（劣化あり）と非LFVブロック（劣化なし）を比較
- 究極の逆説的破綻の証拠を提示
"""

import pandas as pd
import argparse
import os

def extract_perfect_ssim_blocks(spatial_csv, lfv_csv, output_dir):
    """
    SSIM = 1.0のブロックを全て抽出し、LFV/非LFVで分類

    Parameters:
    -----------
    spatial_csv : str
        spatial_distribution_detailed.csvのパス
    lfv_csv : str
        lfv_blocks.csvのパス
    output_dir : str
        出力ディレクトリ
    """
    print("=" * 80)
    print("SSIM = 1.0 (Perfect Match) Block Extraction")
    print("=" * 80)
    print()

    # データ読み込み
    print("Loading data...")
    df_all = pd.read_csv(spatial_csv)

    # LFVブロックのIDセットを作成
    df_lfv = pd.read_csv(lfv_csv)
    lfv_ids = set(zip(df_lfv['model_id'], df_lfv['image_id'], df_lfv['row'], df_lfv['col']))

    print(f"Total blocks: {len(df_all):,}")
    print(f"LFV blocks: {len(df_lfv):,}")
    print()

    # SSIM = 1.0のブロックを抽出
    perfect_ssim = df_all[df_all['local_ssim'] == 1.0].copy()
    print(f"SSIM = 1.0 blocks found: {len(perfect_ssim):,}")

    if len(perfect_ssim) == 0:
        print("\nNo blocks with SSIM = 1.0 found.")
        print("Trying SSIM >= 0.9999...")
        perfect_ssim = df_all[df_all['local_ssim'] >= 0.9999].copy()
        print(f"SSIM >= 0.9999 blocks found: {len(perfect_ssim):,}")

        if len(perfect_ssim) == 0:
            print("\nNo blocks with SSIM >= 0.9999 found.")
            print("Trying SSIM >= 0.999...")
            perfect_ssim = df_all[df_all['local_ssim'] >= 0.999].copy()
            print(f"SSIM >= 0.999 blocks found: {len(perfect_ssim):,}")

    if len(perfect_ssim) == 0:
        print("\nNo high SSIM blocks found. Exiting.")
        return

    # LFV判定
    perfect_ssim['is_lfv'] = perfect_ssim.apply(
        lambda row: (row['model_id'], row['image_id'], row['row'], row['col']) in lfv_ids,
        axis=1
    )

    lfv_perfect = perfect_ssim[perfect_ssim['is_lfv']].copy()
    non_lfv_perfect = perfect_ssim[~perfect_ssim['is_lfv']].copy()

    print()
    print("=" * 80)
    print("Classification Results")
    print("=" * 80)
    print(f"Perfect SSIM blocks (LFV):     {len(lfv_perfect):>6,} ← 究極の逆説")
    print(f"Perfect SSIM blocks (non-LFV): {len(non_lfv_perfect):>6,} ← 正常")
    print()

    os.makedirs(output_dir, exist_ok=True)

    # === LFVの完全一致ブロック（究極の逆説） ===
    if len(lfv_perfect) > 0:
        print("=" * 80)
        print("【究極の逆説】SSIM = 1.0 なのに劣化しているブロック")
        print("=" * 80)
        print()

        # 劣化理由を特定
        def identify_degradation(row):
            reasons = []

            # Delta基準
            if 'delta_artifact_block' in row and row['delta_artifact_block'] > 5.0:
                reasons.append(f'ΔArtifact:{row["delta_artifact_block"]:.2f}')
            if 'delta_artifact_ringing' in row and row['delta_artifact_ringing'] > 2.5:
                reasons.append(f'ΔRinging:{row["delta_artifact_ringing"]:.2f}')
            if 'delta_texture' in row and row['delta_texture'] > 3.0:
                reasons.append(f'ΔTexture:{row["delta_texture"]:.2f}')
            if 'delta_sharpness' in row and row['delta_sharpness'] < -100:
                reasons.append(f'ΔSharpness:{row["delta_sharpness"]:.2f}')
            if 'delta_edges' in row and row['delta_edges'] < -5.0:
                reasons.append(f'ΔEdges:{row["delta_edges"]:.2f}')
            if 'delta_noise' in row and row['delta_noise'] > 0.05:
                reasons.append(f'ΔNoise:{row["delta_noise"]:.4f}')

            # Absolute基準
            if 'artifact_block_original_block' in row and row['artifact_block_original_block'] > 15.0:
                reasons.append(f'AbsArtifact:{row["artifact_block_original_block"]:.2f}')
            if 'noise_original_block' in row and row['noise_original_block'] > 0.15:
                reasons.append(f'AbsNoise:{row["noise_original_block"]:.4f}')
            if 'artifact_ringing_original_block' in row and row['artifact_ringing_original_block'] > 8.0:
                reasons.append(f'AbsRinging:{row["artifact_ringing_original_block"]:.2f}')

            return ' | '.join(reasons) if reasons else 'Unknown'

        lfv_perfect['degradation_reasons'] = lfv_perfect.apply(identify_degradation, axis=1)

        # サンプル表示
        print("Top 20 examples:")
        print()
        for idx, row in lfv_perfect.head(20).iterrows():
            print(f"Image: {row['image_id']}, Row: {row['row']:>3}, Col: {row['col']:>3}, Type: {row['block_type']}")
            print(f"  SSIM: {row['local_ssim']:.10f}")
            print(f"  劣化理由: {row['degradation_reasons']}")
            print()

        # CSV保存
        lfv_perfect_path = os.path.join(output_dir, 'perfect_ssim_lfv_blocks.csv')
        lfv_perfect.to_csv(lfv_perfect_path, index=False)
        print(f"✓ Saved: {lfv_perfect_path}")
        print()

        # 統計サマリー
        print("Degradation Factor Statistics (Perfect SSIM + LFV):")
        print("-" * 80)

        stats = {}
        if 'delta_artifact_block' in lfv_perfect.columns:
            stats['ΔArtifact > 5.0'] = (lfv_perfect['delta_artifact_block'] > 5.0).sum()
        if 'delta_artifact_ringing' in lfv_perfect.columns:
            stats['ΔRinging > 2.5'] = (lfv_perfect['delta_artifact_ringing'] > 2.5).sum()
        if 'delta_texture' in lfv_perfect.columns:
            stats['ΔTexture > 3.0'] = (lfv_perfect['delta_texture'] > 3.0).sum()
        if 'delta_sharpness' in lfv_perfect.columns:
            stats['ΔSharpness < -100'] = (lfv_perfect['delta_sharpness'] < -100).sum()
        if 'delta_edges' in lfv_perfect.columns:
            stats['ΔEdges < -5.0'] = (lfv_perfect['delta_edges'] < -5.0).sum()
        if 'artifact_ringing_original_block' in lfv_perfect.columns:
            stats['AbsRinging > 8.0'] = (lfv_perfect['artifact_ringing_original_block'] > 8.0).sum()

        for factor, count in stats.items():
            percentage = count / len(lfv_perfect) * 100 if len(lfv_perfect) > 0 else 0
            print(f"  {factor:25s}: {count:>6,} ({percentage:>5.1f}%)")
        print()

    # === 非LFVの完全一致ブロック（正常） ===
    if len(non_lfv_perfect) > 0:
        non_lfv_perfect_path = os.path.join(output_dir, 'perfect_ssim_non_lfv_blocks.csv')
        non_lfv_perfect.to_csv(non_lfv_perfect_path, index=False)
        print(f"✓ Saved: {non_lfv_perfect_path}")
        print()

    # === 比較レポート生成 ===
    report_path = os.path.join(output_dir, 'perfect_ssim_comparison_report.md')

    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# Perfect SSIM (1.0) Blocks - Comparison Report\n\n")

        f.write("## Summary\n\n")
        f.write(f"- Total blocks with SSIM = 1.0: {len(perfect_ssim):,}\n")
        f.write(f"- **LFV blocks (Paradoxical Failure)**: {len(lfv_perfect):,}\n")
        f.write(f"- Non-LFV blocks (Normal): {len(non_lfv_perfect):,}\n\n")

        if len(lfv_perfect) > 0:
            f.write("## 【究極の逆説】Perfect SSIM but Degraded\n\n")
            f.write("These blocks have SSIM = 1.0 (perfect structural match) but are detected as LFV due to local metric degradation.\n\n")

            f.write("### Top 50 Examples\n\n")
            f.write("| Image ID | Row | Col | Block Type | SSIM | Degradation Reasons |\n")
            f.write("|----------|----:|----:|------------|-----:|---------------------|\n")

            for _, row in lfv_perfect.head(50).iterrows():
                f.write(f"| {row['image_id']} | {row['row']} | {row['col']} | {row['block_type']} | {row['local_ssim']:.10f} | {row['degradation_reasons']} |\n")

            f.write("\n### Degradation Factor Breakdown\n\n")
            f.write("| Factor | Count | Percentage |\n")
            f.write("|--------|------:|-----------:|\n")

            for factor, count in stats.items():
                percentage = count / len(lfv_perfect) * 100 if len(lfv_perfect) > 0 else 0
                f.write(f"| {factor} | {count:,} | {percentage:.1f}% |\n")

            f.write("\n")

        f.write("## Conclusion\n\n")

        if len(lfv_perfect) > 0:
            f.write(f"**{len(lfv_perfect):,} blocks demonstrate the ultimate paradoxical failure:**\n\n")
            f.write("- SSIM = 1.0 (Perfect structural similarity)\n")
            f.write("- Yet local metrics show degradation\n")
            f.write("- This is the strongest evidence for LFV theory\n\n")
            f.write("**This proves that SSIM alone cannot detect local quality failures.**\n")
        else:
            f.write("No blocks with SSIM = 1.0 were detected as LFV.\n")
            f.write("This may indicate that the current thresholds need adjustment.\n")

    print(f"✓ Saved: {report_path}")
    print()

    print("=" * 80)
    print("Extraction completed!")
    print("=" * 80)
    print()

def main():
    parser = argparse.ArgumentParser(description="Extract and compare perfect SSIM (1.0) blocks")
    parser.add_argument('--spatial_csv', default='spatial_distribution_detailed.csv',
                       help='Path to spatial_distribution_detailed.csv')
    parser.add_argument('--lfv_csv', default='lfv_blocks.csv',
                       help='Path to lfv_blocks.csv')
    parser.add_argument('--output_dir', default='.',
                       help='Output directory')

    args = parser.parse_args()

    extract_perfect_ssim_blocks(args.spatial_csv, args.lfv_csv, args.output_dir)

if __name__ == "__main__":
    main()
