"""
LFV（局所破綻）ブロック抽出スクリプト

LFVの定義:
- SSIM < threshold（構造的類似度が低い = 劣化が大きい）
- かつ、以下のいずれかが真:
  - delta_artifact_block > threshold（アーティファクトが増加）
  - delta_noise > noise_threshold（ノイズが増加）
  - delta_ringing > threshold * 0.5（リンギングが増加）

閾値のデフォルト値と根拠:
- SSIM < 0.7: SSIM論文で「Poor」品質とされる閾値
- Delta Artifact > 5.0: 明確に知覚可能なブロッキングアーティファクトの増加
- Delta Noise > 0.05: 5%以上のノイズ増加（視覚的に検出可能）
- Delta Ringing > 2.5: リンギングアーティファクトの増加
"""

import pandas as pd
import argparse
import os

def extract_lfv_blocks(input_csv_path, output_dir,
                       ssim_threshold=0.7,
                       artifact_threshold=5.0,
                       noise_threshold=0.05):
    """
    LFVブロックを抽出し、統計情報とともに保存

    Parameters:
    -----------
    input_csv_path : str
        spatial_distribution_detailed.csv のパス
    output_dir : str
        出力ディレクトリ
    ssim_threshold : float
        SSIM閾値（この値未満でLFV候補）
    artifact_threshold : float
        アーティファクトブロック閾値
    noise_threshold : float
        ノイズ増加閾値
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

    print(f"\nLFV Detection Parameters:")
    print(f"  SSIM Threshold: < {ssim_threshold}")
    print(f"  Artifact Threshold: > {artifact_threshold}")
    print(f"  Noise Increase Threshold: > {noise_threshold}")

    # LFV条件の定義
    # 1. SSIM が低い（構造的劣化）
    ssim_condition = df['local_ssim'] < ssim_threshold

    # 2. 品質劣化の証拠（差分メトリクスベース）
    degradation_conditions = []

    # delta_artifact_block: アーティファクトが増加している
    if 'delta_artifact_block' in df.columns:
        artifact_increase = df['delta_artifact_block'] > artifact_threshold
        degradation_conditions.append(artifact_increase)

    # delta_noise: ノイズが増加している
    if 'delta_noise' in df.columns:
        noise_increase = df['delta_noise'] > noise_threshold
        degradation_conditions.append(noise_increase)

    # delta_ringing: リンギングが増加している
    if 'delta_ringing' in df.columns:
        ringing_increase = df['delta_ringing'] > (artifact_threshold * 0.5)
        degradation_conditions.append(ringing_increase)

    # 劣化条件がない場合はSSIMのみで判定
    if not degradation_conditions:
        degradation_condition = pd.Series([True] * len(df), index=df.index)
        print("Warning: No delta metrics found. Using SSIM threshold only.")
    else:
        # いずれかの劣化条件が真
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
            'artifact_threshold',
            'noise_threshold'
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
            noise_threshold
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
    parser = argparse.ArgumentParser(description="Extract LFV (Local Failure Verification) blocks from spatial analysis.")
    parser.add_argument('--input_csv_path', default='spatial_distribution_detailed.csv',
                       help='Path to spatial_distribution_detailed.csv')
    parser.add_argument('--output_dir', default='.',
                       help='Output directory for LFV analysis results')
    parser.add_argument('--ssim_threshold', type=float, default=0.7,
                       help='SSIM threshold (blocks with SSIM < this value are LFV candidates)')
    parser.add_argument('--artifact_threshold', type=float, default=5.0,
                       help='Artifact block threshold')
    parser.add_argument('--noise_threshold', type=float, default=0.05,
                       help='Noise increase threshold')

    args = parser.parse_args()

    extract_lfv_blocks(
        args.input_csv_path,
        args.output_dir,
        args.ssim_threshold,
        args.artifact_threshold,
        args.noise_threshold
    )

if __name__ == "__main__":
    main()
