import pandas as pd
import numpy as np

# データ読み込み
tta_df = pd.read_csv('/mnt/c/Users/a9515/Desktop/DOIdata/20251113_161602/results_with_26pattern_detection.csv')
std_df = pd.read_csv('/mnt/c/Users/a9515/Desktop/DOIdata/20251114_190946/results_with_26pattern_detection.csv')

print("=" * 80)
print("TTAモード vs 標準モード - 因子値比較分析")
print("=" * 80)

# 全体の因子値平均
print("\n【全体の因子値平均比較】")
print("-" * 80)
factors = ['artifact_block', 'artifact_ringing', 'artifact_total', 'noise',
           'delta_e', 'texture_complexity', 'sharpness', 'edge_density']

for factor in factors:
    tta_mean = tta_df[factor].mean()
    std_mean = std_df[factor].mean()
    diff_pct = ((tta_mean - std_mean) / std_mean * 100) if std_mean != 0 else 0
    print(f"{factor:20s}: TTA={tta_mean:8.2f}, STD={std_mean:8.2f}, 差異={diff_pct:+6.2f}%")

# 主要パターン（P1, P2, P4, P6, P7, P9）ごとの因子値分析
main_patterns = ['P1', 'P2', 'P4', 'P6', 'P7', 'P9']

for pattern in main_patterns:
    print(f"\n【パターン {pattern} の因子値比較】")
    print("-" * 80)

    # パターン検出された画像を抽出
    tta_pattern = tta_df[tta_df['detected_patterns'].str.contains(pattern, na=False)]
    std_pattern = std_df[std_df['detected_patterns'].str.contains(pattern, na=False)]

    print(f"検出数: TTA={len(tta_pattern)}, STD={len(std_pattern)}")

    if len(tta_pattern) > 0 and len(std_pattern) > 0:
        for factor in factors:
            tta_mean = tta_pattern[factor].mean()
            std_mean = std_pattern[factor].mean()
            diff_pct = ((tta_mean - std_mean) / std_mean * 100) if std_mean != 0 else 0

            # 5%以上の差があれば強調
            marker = " ★" if abs(diff_pct) >= 5.0 else ""
            print(f"  {factor:20s}: TTA={tta_mean:8.2f}, STD={std_mean:8.2f}, 差異={diff_pct:+6.2f}%{marker}")

print("\n" + "=" * 80)
print("分析完了")
print("=" * 80)
