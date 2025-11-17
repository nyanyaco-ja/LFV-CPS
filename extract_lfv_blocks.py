"""
LFV（局所破綻）ブロック抽出スクリプト（高精度版 - Option B）

LFVの定義:
- SSIM < threshold（構造的類似度が低い = 劣化が大きい）
- かつ、以下のいずれかが真:
  【増加基準】（Delta値）
  - delta_artifact_block > threshold（アーティファクトが増加）
  - delta_noise > noise_threshold（ノイズが増加）
  - delta_ringing > threshold * 0.5（リンギングが増加）
  【絶対値基準】（Original値）
  - artifact_block_original_block > absolute_artifact_threshold（絶対的に高いアーティファクト）
  - noise_original_block > absolute_noise_threshold（絶対的に高いノイズ）
  - artifact_ringing_original_block > absolute_ringing_threshold（絶対的に高いリンギング）

閾値のデフォルト値と根拠:
【Delta閾値】
- SSIM < 0.7: SSIM論文で「Poor」品質とされる閾値
- Delta Artifact > 5.0: 明確に知覚可能なブロッキングアーティファクトの増加
- Delta Noise > 0.05: 5%以上のノイズ増加（視覚的に検出可能）
- Delta Ringing > 2.5: リンギングアーティファクトの増加
【Absolute閾値】
- Absolute Artifact > 15.0: 絶対的に高いブロッキングアーティファクト
- Absolute Noise > 0.15: 絶対的に高いノイズレベル（15%）
- Absolute Ringing > 8.0: 絶対的に高いリンギング
"""

import pandas as pd
import argparse
import os

def extract_lfv_blocks(input_csv_path, output_dir,
                       ssim_threshold=0.7,
                       artifact_threshold=5.0,
                       noise_threshold=0.05,
                       absolute_artifact_threshold=15.0,
                       absolute_noise_threshold=0.15,
                       absolute_ringing_threshold=8.0):
    """
    LFVブロックを抽出し、統計情報とともに保存（高精度版）

    Parameters:
    -----------
    input_csv_path : str
        spatial_distribution_detailed.csv のパス
    output_dir : str
        出力ディレクトリ
    ssim_threshold : float
        SSIM閾値（この値未満でLFV候補）
    artifact_threshold : float
        デルタアーティファクトブロック閾値
    noise_threshold : float
        デルタノイズ増加閾値
    absolute_artifact_threshold : float
        絶対アーティファクト閾値
    absolute_noise_threshold : float
        絶対ノイズ閾値
    absolute_ringing_threshold : float
        絶対リンギング閾値
    """
    print(f"Reading input CSV from {input_csv_path}...")
    try:
        df = pd.read_csv(input_csv_path)
    except FileNotFoundError:
        print(f"Error: Input CSV file not found at {input_csv_path}")
        return
    except Exception as e:
        print(f"Error reading CSV file: {e}")
        return

    print(f"\nLFV Detection Parameters (Option B - Dual Criteria):")
    print(f"  SSIM Threshold: < {ssim_threshold}")
    print(f"  === Delta Thresholds (Increase Detection) ===")
    print(f"  Delta Artifact: > {artifact_threshold}")
    print(f"  Delta Noise: > {noise_threshold}")
    print(f"  Delta Ringing: > {artifact_threshold * 0.5}")
    print(f"  === Absolute Thresholds (High Value Detection) ===")
    print(f"  Absolute Artifact: > {absolute_artifact_threshold}")
    print(f"  Absolute Noise: > {absolute_noise_threshold}")
    print(f"  Absolute Ringing: > {absolute_ringing_threshold}")

    # LFV条件の定義
    # 1. SSIM が低い（構造的劣化）
    ssim_condition = df['local_ssim'] < ssim_threshold

    # 2. 品質劣化の証拠（増加基準 + 絶対値基準の包括的アプローチ）
    degradation_conditions = []

    # === 増加基準（Delta値） ===
    # delta_artifact_block: アーティファクトが増加している
    if 'delta_artifact_block' in df.columns:
        artifact_increase = df['delta_artifact_block'] > artifact_threshold
        degradation_conditions.append(artifact_increase)
        print(f"  ✓ Delta artifact detection enabled")

    # delta_noise: ノイズが増加している
    if 'delta_noise' in df.columns:
        noise_increase = df['delta_noise'] > noise_threshold
        degradation_conditions.append(noise_increase)
        print(f"  ✓ Delta noise detection enabled")

    # delta_artifact_ringing: リンギングが増加している
    if 'delta_artifact_ringing' in df.columns:
        ringing_increase = df['delta_artifact_ringing'] > (artifact_threshold * 0.5)
        degradation_conditions.append(ringing_increase)
        print(f"  ✓ Delta ringing detection enabled")

    # === 絶対値基準（Original値） ===
    # artifact_block_original_block: 絶対的に高いアーティファクト
    if 'artifact_block_original_block' in df.columns:
        high_artifact = df['artifact_block_original_block'] > absolute_artifact_threshold
        degradation_conditions.append(high_artifact)
        print(f"  ✓ Absolute artifact detection enabled")

    # noise_original_block: 絶対的に高いノイズ
    if 'noise_original_block' in df.columns:
        high_noise = df['noise_original_block'] > absolute_noise_threshold
        degradation_conditions.append(high_noise)
        print(f"  ✓ Absolute noise detection enabled")

    # artifact_ringing_original_block: 絶対的に高いリンギング
    if 'artifact_ringing_original_block' in df.columns:
        high_ringing = df['artifact_ringing_original_block'] > absolute_ringing_threshold
        degradation_conditions.append(high_ringing)
        print(f"  ✓ Absolute ringing detection enabled")

    # 劣化条件がない場合はSSIMのみで判定
    if not degradation_conditions:
        degradation_condition = pd.Series([True] * len(df), index=df.index)
        print("Warning: No degradation metrics found. Using SSIM threshold only.")
    else:
        # いずれかの劣化条件が真（増加 OR 絶対値が高い）
        degradation_condition = pd.concat(degradation_conditions, axis=1).any(axis=1)

    # LFV = SSIM低い AND 劣化証拠あり
    lfv_mask = ssim_condition & degradation_condition

    # LFVブロックを抽出
    lfv_blocks = df[lfv_mask].copy()
    non_lfv_blocks = df[~lfv_mask].copy()

    print(f"\n{'='*60}")
    print(f"LFV Detection Results:")
    print(f"{'='*60}")
    print(f"Total Blocks:     {len(df):,}")
    print(f"LFV Blocks:       {len(lfv_blocks):,} ({len(lfv_blocks)/len(df)*100:.2f}%)")
    print(f"Non-LFV Blocks:   {len(non_lfv_blocks):,} ({len(non_lfv_blocks)/len(df)*100:.2f}%)")

    # 空間分布の分析
    if 'block_type' in lfv_blocks.columns:
        boundary_lfv = (lfv_blocks['block_type'] == 'boundary').sum()
        center_lfv = (lfv_blocks['block_type'] == 'center').sum()

        print(f"\nSpatial Distribution of LFV:")
        print(f"  Boundary LFV:   {boundary_lfv:,} ({boundary_lfv/len(lfv_blocks)*100:.2f}%)")
        print(f"  Center LFV:     {center_lfv:,} ({center_lfv/len(lfv_blocks)*100:.2f}%)")

        # Boundary bias の計算
        boundary_total = (df['block_type'] == 'boundary').sum()
        center_total = (df['block_type'] == 'center').sum()

        boundary_lfv_rate = boundary_lfv / boundary_total if boundary_total > 0 else 0
        center_lfv_rate = center_lfv / center_total if center_total > 0 else 0

        print(f"\nLFV Rate by Region:")
        print(f"  Boundary LFV Rate: {boundary_lfv_rate*100:.2f}% ({boundary_lfv}/{boundary_total})")
        print(f"  Center LFV Rate:   {center_lfv_rate*100:.2f}% ({center_lfv}/{center_total})")

        if center_lfv_rate > 0:
            bias_ratio = boundary_lfv_rate / center_lfv_rate
            print(f"  Boundary Bias Ratio: {bias_ratio:.2f}x")
            if bias_ratio > 1.5:
                print(f"  → Strong boundary bias detected! (境界部に{bias_ratio:.1f}倍集中)")

    # モデル・画像ごとの統計
    if 'model_id' in df.columns and 'image_id' in df.columns:
        print(f"\nLFV Statistics by Model/Image:")
        lfv_summary = lfv_blocks.groupby(['model_id', 'image_id']).size().reset_index(name='lfv_count')
        total_blocks = df.groupby(['model_id', 'image_id']).size().reset_index(name='total_blocks')
        summary = lfv_summary.merge(total_blocks, on=['model_id', 'image_id'])
        summary['lfv_rate'] = summary['lfv_count'] / summary['total_blocks'] * 100

        print(summary.to_string(index=False))

    # 出力ファイルの保存
    os.makedirs(output_dir, exist_ok=True)

    # 1. LFVブロック詳細
    lfv_output_path = os.path.join(output_dir, 'lfv_blocks.csv')
    lfv_blocks.to_csv(lfv_output_path, index=False)
    print(f"\n✓ LFV blocks saved to: {lfv_output_path}")

    # 2. サマリー統計
    summary_output_path = os.path.join(output_dir, 'lfv_summary.csv')
    summary_data = {
        'metric': [
            'total_blocks',
            'lfv_blocks',
            'lfv_rate_percent',
            'boundary_lfv',
            'center_lfv',
            'boundary_lfv_rate_percent',
            'center_lfv_rate_percent',
            'boundary_bias_ratio',
            'ssim_threshold',
            'delta_artifact_threshold',
            'delta_noise_threshold',
            'absolute_artifact_threshold',
            'absolute_noise_threshold',
            'absolute_ringing_threshold'
        ],
        'value': [
            len(df),
            len(lfv_blocks),
            len(lfv_blocks)/len(df)*100,
            boundary_lfv if 'block_type' in lfv_blocks.columns else 0,
            center_lfv if 'block_type' in lfv_blocks.columns else 0,
            boundary_lfv_rate*100 if 'block_type' in lfv_blocks.columns else 0,
            center_lfv_rate*100 if 'block_type' in lfv_blocks.columns else 0,
            bias_ratio if 'block_type' in lfv_blocks.columns and center_lfv_rate > 0 else 0,
            ssim_threshold,
            artifact_threshold,
            noise_threshold,
            absolute_artifact_threshold,
            absolute_noise_threshold,
            absolute_ringing_threshold
        ]
    }
    summary_df = pd.DataFrame(summary_data)
    summary_df.to_csv(summary_output_path, index=False)
    print(f"✓ Summary statistics saved to: {summary_output_path}")

    # 3. 画像ごとのLFV統計（存在する場合）
    if 'model_id' in df.columns and 'image_id' in df.columns:
        image_summary_path = os.path.join(output_dir, 'lfv_by_image.csv')
        summary.to_csv(image_summary_path, index=False)
        print(f"✓ Per-image LFV statistics saved to: {image_summary_path}")

    print(f"\n{'='*60}")
    print(f"LFV extraction completed successfully!")
    print(f"{'='*60}")

def main():
    parser = argparse.ArgumentParser(description="Extract LFV (Local Failure Verification) blocks from spatial analysis (Option B - Dual Criteria).")
    parser.add_argument('--input_csv_path', default='spatial_distribution_detailed.csv',
                       help='Path to spatial_distribution_detailed.csv')
    parser.add_argument('--output_dir', default='.',
                       help='Output directory for LFV analysis results')
    parser.add_argument('--ssim_threshold', type=float, default=0.7,
                       help='SSIM threshold (blocks with SSIM < this value are LFV candidates)')
    parser.add_argument('--artifact_threshold', type=float, default=5.0,
                       help='Delta artifact block threshold (increase detection)')
    parser.add_argument('--noise_threshold', type=float, default=0.05,
                       help='Delta noise increase threshold')
    parser.add_argument('--absolute_artifact_threshold', type=float, default=15.0,
                       help='Absolute artifact threshold (high value detection)')
    parser.add_argument('--absolute_noise_threshold', type=float, default=0.15,
                       help='Absolute noise threshold')
    parser.add_argument('--absolute_ringing_threshold', type=float, default=8.0,
                       help='Absolute ringing threshold')

    args = parser.parse_args()

    extract_lfv_blocks(
        args.input_csv_path,
        args.output_dir,
        args.ssim_threshold,
        args.artifact_threshold,
        args.noise_threshold,
        args.absolute_artifact_threshold,
        args.absolute_noise_threshold,
        args.absolute_ringing_threshold
    )

if __name__ == "__main__":
    main()
