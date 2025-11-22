"""
境界バイアスの原因分析スクリプト

目的:
- LFVが境界部に集中する原因を特定
- 境界と中央でどのメトリクスが異なるかを分析
- 元画像の特性も考慮した多角的分析
"""

import pandas as pd
import numpy as np
import argparse
from datetime import datetime

def analyze_boundary_bias_cause(lfv_csv_path, output_dir='.'):
    """境界バイアスの原因を分析"""

    print("Loading LFV data...")
    df = pd.read_csv(lfv_csv_path)
    print(f"Loaded {len(df):,} LFV blocks")

    # 境界と中央に分割
    boundary = df[df['block_type'] == 'boundary']
    center = df[df['block_type'] == 'center']

    print(f"\nBlock distribution:")
    print(f"  Boundary: {len(boundary):,} ({len(boundary)/len(df)*100:.1f}%)")
    print(f"  Center:   {len(center):,} ({len(center)/len(df)*100:.1f}%)")

    # Delta メトリクス一覧
    delta_metrics = [
        'delta_artifact_block',
        'delta_noise',
        'delta_artifact_ringing',
        'delta_texture',
        'delta_sharpness',
        'delta_edges',
        'delta_entropy',
        'delta_contrast',
        'delta_low_freq_ratio',
        'delta_high_freq_ratio'
    ]

    # 元画像メトリクス一覧
    original_metrics = [
        'artifact_block_original_block',
        'noise_original_block',
        'artifact_ringing_original_block',
        'texture_original_block',
        'sharpness_original_block',
        'edges_original_block',
        'entropy_original_block',
        'contrast_original_block',
        'low_freq_ratio_original_block',
        'high_freq_ratio_original_block'
    ]

    # 結果を格納
    results = []

    print("\n" + "="*80)
    print("1. Delta値の比較（処理による変化）")
    print("="*80)
    print("\n境界部と中央部でDelta値がどれだけ違うか：")
    print("-" * 80)
    print(f"{'メトリクス':<30} {'境界平均':>12} {'中央平均':>12} {'差分':>12} {'比率':>8}")
    print("-" * 80)

    for metric in delta_metrics:
        if metric in df.columns:
            boundary_mean = boundary[metric].mean()
            center_mean = center[metric].mean()
            diff = boundary_mean - center_mean
            ratio = boundary_mean / center_mean if center_mean != 0 else float('inf')

            results.append({
                'category': 'Delta',
                'metric': metric,
                'boundary_mean': boundary_mean,
                'center_mean': center_mean,
                'difference': diff,
                'ratio': ratio
            })

            # 差が大きいものをハイライト
            highlight = " ***" if abs(ratio) > 1.5 or abs(ratio) < 0.67 else ""
            print(f"{metric:<30} {boundary_mean:>12.4f} {center_mean:>12.4f} {diff:>12.4f} {ratio:>7.2f}x{highlight}")

    print("\n" + "="*80)
    print("2. 元画像の特性比較")
    print("="*80)
    print("\n境界部と中央部で元画像の特性がどれだけ違うか：")
    print("-" * 80)
    print(f"{'メトリクス':<35} {'境界平均':>12} {'中央平均':>12} {'差分':>12} {'比率':>8}")
    print("-" * 80)

    for metric in original_metrics:
        if metric in df.columns:
            boundary_mean = boundary[metric].mean()
            center_mean = center[metric].mean()
            diff = boundary_mean - center_mean
            ratio = boundary_mean / center_mean if center_mean != 0 else float('inf')

            results.append({
                'category': 'Original',
                'metric': metric,
                'boundary_mean': boundary_mean,
                'center_mean': center_mean,
                'difference': diff,
                'ratio': ratio
            })

            highlight = " ***" if abs(ratio) > 1.2 or abs(ratio) < 0.83 else ""
            print(f"{metric:<35} {boundary_mean:>12.4f} {center_mean:>12.4f} {diff:>12.4f} {ratio:>7.2f}x{highlight}")

    print("\n" + "="*80)
    print("3. LFV検出閾値との関係")
    print("="*80)

    # 各メトリクスが閾値を超えている割合
    thresholds = {
        'delta_artifact_block': (4.38, '>'),
        'delta_noise': (0.0009, '>'),
        'delta_texture': (4.65, '>'),
        'delta_sharpness': (-556.6, '<'),
        'delta_edges': (-4.74, '<')
    }

    print("\n各メトリクスが閾値を超えている割合：")
    print("-" * 80)
    print(f"{'メトリクス':<30} {'境界 %':>10} {'中央 %':>10} {'境界/中央':>12}")
    print("-" * 80)

    trigger_analysis = []

    for metric, (threshold, op) in thresholds.items():
        if metric in df.columns:
            if op == '>':
                boundary_exceed = (boundary[metric] > threshold).sum() / len(boundary) * 100
                center_exceed = (center[metric] > threshold).sum() / len(center) * 100
            else:
                boundary_exceed = (boundary[metric] < threshold).sum() / len(boundary) * 100
                center_exceed = (center[metric] < threshold).sum() / len(center) * 100

            ratio = boundary_exceed / center_exceed if center_exceed > 0 else float('inf')

            trigger_analysis.append({
                'metric': metric,
                'boundary_pct': boundary_exceed,
                'center_pct': center_exceed,
                'ratio': ratio
            })

            highlight = " ***" if ratio > 1.5 else ""
            print(f"{metric:<30} {boundary_exceed:>9.2f}% {center_exceed:>9.2f}% {ratio:>11.2f}x{highlight}")

    print("\n" + "="*80)
    print("4. 主要な原因の特定")
    print("="*80)

    # 境界で特に高いDelta値を特定
    print("\n境界部で特に大きな変化（Delta）が見られるメトリクス：")

    delta_results = [r for r in results if r['category'] == 'Delta']
    delta_results.sort(key=lambda x: abs(x['ratio'] - 1), reverse=True)

    for i, r in enumerate(delta_results[:5], 1):
        direction = "増加" if r['difference'] > 0 else "減少"
        print(f"  {i}. {r['metric']}: 境界部で{direction} (比率: {r['ratio']:.2f}x)")

    # 元画像の特性で境界部が異なるものを特定
    print("\n元画像の特性で境界部と中央部が異なるもの：")

    original_results = [r for r in results if r['category'] == 'Original']
    original_results.sort(key=lambda x: abs(x['ratio'] - 1), reverse=True)

    for i, r in enumerate(original_results[:5], 1):
        direction = "高い" if r['difference'] > 0 else "低い"
        print(f"  {i}. {r['metric']}: 境界部が{direction} (比率: {r['ratio']:.2f}x)")

    # トリガー因子で境界偏りが大きいもの
    print("\n【境界部で多いトリガー因子】（境界/中央 > 1.0）：")
    boundary_triggers = [t for t in trigger_analysis if t['ratio'] > 1.0]
    boundary_triggers.sort(key=lambda x: x['ratio'], reverse=True)

    for i, t in enumerate(boundary_triggers, 1):
        print(f"  {i}. {t['metric']}: 境界{t['boundary_pct']:.1f}% vs 中央{t['center_pct']:.1f}% (比率: {t['ratio']:.2f}x)")

    # 中央部で多いトリガー因子
    print("\n【中央部で多いトリガー因子】（境界/中央 < 1.0）：")
    center_triggers = [t for t in trigger_analysis if t['ratio'] < 1.0]
    center_triggers.sort(key=lambda x: x['ratio'])

    for i, t in enumerate(center_triggers, 1):
        center_ratio = 1.0 / t['ratio'] if t['ratio'] > 0 else float('inf')
        print(f"  {i}. {t['metric']}: 中央{t['center_pct']:.1f}% vs 境界{t['boundary_pct']:.1f}% (中央が{center_ratio:.2f}x多い)")

    print("\n" + "="*80)
    print("5. 結論と考察")
    print("="*80)

    # 最も影響力のあるメトリクスを特定
    top_boundary_trigger = max(trigger_analysis, key=lambda x: x['ratio'])
    top_center_trigger = min(trigger_analysis, key=lambda x: x['ratio'])
    top_delta = max(delta_results, key=lambda x: abs(x['ratio'] - 1))
    top_original = max(original_results, key=lambda x: abs(x['ratio'] - 1))

    print("\n【境界部のLFV主要因】")
    print(f"\n1. 最も境界偏りが大きいトリガー因子:")
    print(f"   → {top_boundary_trigger['metric']} ({top_boundary_trigger['ratio']:.2f}x)")

    print(f"\n2. 元画像で最も境界/中央差が大きい特性:")
    print(f"   → {top_original['metric']} ({top_original['ratio']:.2f}x)")

    print("\n【中央部のLFV主要因】")
    center_ratio = 1.0 / top_center_trigger['ratio'] if top_center_trigger['ratio'] > 0 else float('inf')
    print(f"\n1. 最も中央偏りが大きいトリガー因子:")
    print(f"   → {top_center_trigger['metric']} (中央が{center_ratio:.2f}x多い)")
    print(f"      境界{top_center_trigger['boundary_pct']:.1f}% vs 中央{top_center_trigger['center_pct']:.1f}%")

    # 考察
    print("\n【考察】")

    # パターン1: 元画像の境界が特殊
    if abs(top_original['ratio'] - 1) > 0.3:
        print("\n■ 元画像の境界部が中央部と異なる特性を持っている")
        print(f"   → {top_original['metric']}が境界部で{'高い' if top_original['difference'] > 0 else '低い'}")
        print("   → これが処理時に劣化しやすい原因の可能性")

    # パターン2: 処理アルゴリズムの境界処理の問題
    if top_delta['ratio'] > 1.3 or top_delta['ratio'] < 0.7:
        print("\n■ 処理アルゴリズムが境界部を劣化させている")
        print(f"   → {top_delta['metric']}が境界部で大きく変化")
        print("   → パディング、オーバーラップ処理、または境界条件の問題")

    # パターン3: 特定のメトリクスが境界で問題
    if top_boundary_trigger['ratio'] > 2.0:
        print("\n■ 特定のメトリクスが境界で著しく閾値超過")
        print(f"   → {top_boundary_trigger['metric']}が境界部で{top_boundary_trigger['ratio']:.1f}倍高い閾値超過率")

    # パターン4: 中央部で特定のメトリクスが問題
    if top_center_trigger['ratio'] < 0.5:
        center_ratio = 1.0 / top_center_trigger['ratio'] if top_center_trigger['ratio'] > 0 else float('inf')
        print("\n■ 中央部で特定のメトリクスが著しく閾値超過")
        print(f"   → {top_center_trigger['metric']}が中央部で{center_ratio:.1f}倍高い閾値超過率")
        print(f"      境界{top_center_trigger['boundary_pct']:.1f}% vs 中央{top_center_trigger['center_pct']:.1f}%")
        print("   → 画像中央の複雑なテクスチャ領域が処理で劣化している可能性")

    # 結果をCSVに保存
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = f"{output_dir}/boundary_bias_analysis_{timestamp}.csv"

    results_df = pd.DataFrame(results)
    results_df.to_csv(output_path, index=False)
    print(f"\n\n詳細結果を保存: {output_path}")

    # トリガー分析も保存
    trigger_output_path = f"{output_dir}/boundary_trigger_analysis_{timestamp}.csv"
    trigger_df = pd.DataFrame(trigger_analysis)
    trigger_df.to_csv(trigger_output_path, index=False)
    print(f"トリガー分析を保存: {trigger_output_path}")

    return results, trigger_analysis

def main():
    parser = argparse.ArgumentParser(description='Analyze boundary bias causes in LFV detection')
    parser.add_argument('--lfv_csv', required=True, help='Path to lfv_blocks.csv')
    parser.add_argument('--output_dir', default='.', help='Output directory for results')

    args = parser.parse_args()
    analyze_boundary_bias_cause(args.lfv_csv, args.output_dir)

if __name__ == '__main__':
    main()
