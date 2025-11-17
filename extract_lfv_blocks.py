"""
LFV（局所破綻）ブロック抽出スクリプト（正しい理論実装）

LFVの本質:
「構造的類似度は高い（SSIM ≥ threshold）のに、局所的メトリクスが破綻している」
→ 人間の目には気づきにくいが、計測すると品質劣化が検出される逆説的破綻

LFVの定義:
- SSIM ≥ threshold（構造的類似度は高い = 見た目は似ている）
- かつ、以下のいずれかが真（多因子的劣化検出）:
  【増加基準】（Delta値）
  - delta_artifact_block > threshold（アーティファクトが増加）
  - delta_noise > noise_threshold（ノイズが増加）
  - delta_artifact_ringing > threshold * 0.5（リンギングが増加）
  - delta_texture > texture_threshold（テクスチャが劣化）
  - delta_sharpness < -sharpness_threshold（シャープネスが低下）
  - delta_edges < -edges_threshold（エッジが劣化）
  【絶対値基準】（Original値）
  - artifact_block_original_block > absolute_artifact_threshold（元画像が高アーティファクト）
  - noise_original_block > absolute_noise_threshold（元画像が高ノイズ）
  - artifact_ringing_original_block > absolute_ringing_threshold（元画像が高リンギング）

閾値のデフォルト値と根拠:
【SSIM閾値】
- SSIM ≥ 0.9: 「構造的には良好」だが局所的に破綻している領域を検出
  （注意: SSIM < 0.7は絶対的劣化であり、LFVではない）

【Delta閾値】（多因子的検出）
- Delta Artifact > 5.0: 明確に知覚可能なブロッキングアーティファクトの増加
- Delta Noise > 0.05: 5%以上のノイズ増加（視覚的に検出可能）
- Delta Ringing > 2.5: リンギングアーティファクトの増加
- Delta Texture > 3.0: テクスチャの複雑化/劣化
- Delta Sharpness < -100: シャープネスの大幅低下
- Delta Edges < -5.0: エッジ情報の劣化

【Absolute閾値】
- Absolute Artifact > 15.0: 絶対的に高いブロッキングアーティファクト
- Absolute Noise > 0.15: 絶対的に高いノイズレベル（15%）
- Absolute Ringing > 8.0: 絶対的に高いリンギング
"""

import pandas as pd
import argparse
import os

def extract_lfv_blocks(input_csv_path, output_dir,
                       ssim_threshold=0.9,
                       artifact_threshold=5.0,
                       noise_threshold=0.05,
                       texture_threshold=3.0,
                       sharpness_threshold=100.0,
                       edges_threshold=5.0,
                       absolute_artifact_threshold=15.0,
                       absolute_noise_threshold=0.15,
                       absolute_ringing_threshold=8.0):
    """
    LFVブロックを抽出し、統計情報とともに保存（正しい理論実装）

    Parameters:
    -----------
    input_csv_path : str
        spatial_distribution_detailed.csv のパス
    output_dir : str
        出力ディレクトリ
    ssim_threshold : float
        SSIM閾値（この値以上でLFV候補）デフォルト0.9
    artifact_threshold : float
        デルタアーティファクトブロック閾値
    noise_threshold : float
        デルタノイズ増加閾値
    texture_threshold : float
        デルタテクスチャ閾値
    sharpness_threshold : float
        デルタシャープネス低下閾値（負の値で判定）
    edges_threshold : float
        デルタエッジ劣化閾値（負の値で判定）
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

    print(f"\n{'='*70}")
    print(f"LFV Detection Parameters (Correct Theory - Multi-Factor)")
    print(f"{'='*70}")
    print(f"LFV本質: 構造的類似度は高いのに、局所的メトリクスが破綻")
    print(f"  SSIM Threshold: ≥ {ssim_threshold} (高SSIM)")
    print(f"\n=== Delta Thresholds (Multi-Factor Degradation Detection) ===")
    print(f"  Delta Artifact: > {artifact_threshold}")
    print(f"  Delta Noise: > {noise_threshold}")
    print(f"  Delta Ringing: > {artifact_threshold * 0.5}")
    print(f"  Delta Texture: > {texture_threshold}")
    print(f"  Delta Sharpness: < -{sharpness_threshold}")
    print(f"  Delta Edges: < -{edges_threshold}")
    print(f"\n=== Absolute Thresholds (High Value Detection) ===")
    print(f"  Absolute Artifact: > {absolute_artifact_threshold}")
    print(f"  Absolute Noise: > {absolute_noise_threshold}")
    print(f"  Absolute Ringing: > {absolute_ringing_threshold}")
    print(f"{'='*70}\n")

    # LFV条件の定義（正しい理論）
    # 1. SSIM が高い（構造的には良好）
    ssim_condition = df['local_ssim'] >= ssim_threshold
    print(f"SSIM ≥ {ssim_threshold} のブロック数: {ssim_condition.sum():,}")

    # 2. 品質劣化の証拠（多因子的検出：増加基準 + 絶対値基準）
    degradation_conditions = []

    # === 増加基準（Delta値：多因子的検出） ===

    # delta_artifact_block: アーティファクトが増加している
    if 'delta_artifact_block' in df.columns:
        artifact_increase = df['delta_artifact_block'] > artifact_threshold
        degradation_conditions.append(artifact_increase)
        print(f"  ✓ Delta artifact > {artifact_threshold}: {artifact_increase.sum():,} blocks")

    # delta_noise: ノイズが増加している
    if 'delta_noise' in df.columns:
        noise_increase = df['delta_noise'] > noise_threshold
        degradation_conditions.append(noise_increase)
        print(f"  ✓ Delta noise > {noise_threshold}: {noise_increase.sum():,} blocks")

    # delta_artifact_ringing: リンギングが増加している
    if 'delta_artifact_ringing' in df.columns:
        ringing_increase = df['delta_artifact_ringing'] > (artifact_threshold * 0.5)
        degradation_conditions.append(ringing_increase)
        print(f"  ✓ Delta ringing > {artifact_threshold * 0.5}: {ringing_increase.sum():,} blocks")

    # delta_texture: テクスチャが劣化している
    if 'delta_texture' in df.columns:
        texture_increase = df['delta_texture'] > texture_threshold
        degradation_conditions.append(texture_increase)
        print(f"  ✓ Delta texture > {texture_threshold}: {texture_increase.sum():,} blocks")

    # delta_sharpness: シャープネスが低下している
    if 'delta_sharpness' in df.columns:
        sharpness_decrease = df['delta_sharpness'] < -sharpness_threshold
        degradation_conditions.append(sharpness_decrease)
        print(f"  ✓ Delta sharpness < -{sharpness_threshold}: {sharpness_decrease.sum():,} blocks")

    # delta_edges: エッジが劣化している
    if 'delta_edges' in df.columns:
        edges_decrease = df['delta_edges'] < -edges_threshold
        degradation_conditions.append(edges_decrease)
        print(f"  ✓ Delta edges < -{edges_threshold}: {edges_decrease.sum():,} blocks")

    # === 絶対値基準（Original値） ===

    # artifact_block_original_block: 絶対的に高いアーティファクト
    if 'artifact_block_original_block' in df.columns:
        high_artifact = df['artifact_block_original_block'] > absolute_artifact_threshold
        degradation_conditions.append(high_artifact)
        print(f"  ✓ Absolute artifact > {absolute_artifact_threshold}: {high_artifact.sum():,} blocks")

    # noise_original_block: 絶対的に高いノイズ
    if 'noise_original_block' in df.columns:
        high_noise = df['noise_original_block'] > absolute_noise_threshold
        degradation_conditions.append(high_noise)
        print(f"  ✓ Absolute noise > {absolute_noise_threshold}: {high_noise.sum():,} blocks")

    # artifact_ringing_original_block: 絶対的に高いリンギング
    if 'artifact_ringing_original_block' in df.columns:
        high_ringing = df['artifact_ringing_original_block'] > absolute_ringing_threshold
        degradation_conditions.append(high_ringing)
        print(f"  ✓ Absolute ringing > {absolute_ringing_threshold}: {high_ringing.sum():,} blocks")

    # 劣化条件がない場合は警告
    if not degradation_conditions:
        degradation_condition = pd.Series([False] * len(df), index=df.index)
        print("\nWARNING: No degradation metrics found. No LFV will be detected.")
    else:
        # いずれかの劣化条件が真（多因子的OR検出）
        degradation_condition = pd.concat(degradation_conditions, axis=1).any(axis=1)
        print(f"\n劣化条件を満たすブロック数（いずれか）: {degradation_condition.sum():,}")

    # LFV = SSIM高い AND 劣化証拠あり（逆説的破綻）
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
            'ssim_threshold_geq',
            'delta_artifact_threshold',
            'delta_noise_threshold',
            'delta_texture_threshold',
            'delta_sharpness_threshold',
            'delta_edges_threshold',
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
            texture_threshold,
            sharpness_threshold,
            edges_threshold,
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
    parser = argparse.ArgumentParser(description="Extract LFV (Local Failure Verification) blocks - Correct Theory Implementation.")
    parser.add_argument('--input_csv_path', default='spatial_distribution_detailed.csv',
                       help='Path to spatial_distribution_detailed.csv')
    parser.add_argument('--output_dir', default='.',
                       help='Output directory for LFV analysis results')
    parser.add_argument('--ssim_threshold', type=float, default=0.9,
                       help='SSIM threshold (blocks with SSIM >= this value are LFV candidates). Default: 0.9')
    parser.add_argument('--artifact_threshold', type=float, default=5.0,
                       help='Delta artifact block threshold (increase detection). Default: 5.0')
    parser.add_argument('--noise_threshold', type=float, default=0.05,
                       help='Delta noise increase threshold. Default: 0.05')
    parser.add_argument('--texture_threshold', type=float, default=3.0,
                       help='Delta texture threshold. Default: 3.0')
    parser.add_argument('--sharpness_threshold', type=float, default=100.0,
                       help='Delta sharpness decrease threshold (negative). Default: 100.0')
    parser.add_argument('--edges_threshold', type=float, default=5.0,
                       help='Delta edges decrease threshold (negative). Default: 5.0')
    parser.add_argument('--absolute_artifact_threshold', type=float, default=15.0,
                       help='Absolute artifact threshold (high value detection). Default: 15.0')
    parser.add_argument('--absolute_noise_threshold', type=float, default=0.15,
                       help='Absolute noise threshold. Default: 0.15')
    parser.add_argument('--absolute_ringing_threshold', type=float, default=8.0,
                       help='Absolute ringing threshold. Default: 8.0')

    args = parser.parse_args()

    extract_lfv_blocks(
        args.input_csv_path,
        args.output_dir,
        args.ssim_threshold,
        args.artifact_threshold,
        args.noise_threshold,
        args.texture_threshold,
        args.sharpness_threshold,
        args.edges_threshold,
        args.absolute_artifact_threshold,
        args.absolute_noise_threshold,
        args.absolute_ringing_threshold
    )

if __name__ == "__main__":
    main()
