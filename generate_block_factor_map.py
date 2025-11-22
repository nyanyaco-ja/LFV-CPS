#!/usr/bin/env python3
"""
ブロック単位の因子マップ生成スクリプト
analyze_boundary_bias_cause.pyの出力CSVからMermaid図を生成する
"""

import pandas as pd
import argparse
from pathlib import Path

# 表示名マッピング
DISPLAY_NAMES = {
    'delta_artifact_block': 'Artifact (ブロックノイズ)',
    'delta_noise': 'Noise (ノイズ)',
    'delta_texture': 'Texture (テクスチャ)',
    'delta_sharpness': 'Sharpness (シャープネス)',
    'delta_edges': 'Edges (エッジ)',
}

def get_trigger_analysis(csv_path):
    """CSVからトリガー因子分析結果を読み込む"""

    df = pd.read_csv(csv_path)

    results = []
    for _, row in df.iterrows():
        results.append({
            'metric': row['metric'],
            'display_name': DISPLAY_NAMES.get(row['metric'], row['metric']),
            'boundary_pct': row['boundary_pct'],
            'center_pct': row['center_pct'],
            'ratio': row['ratio'],
        })

    return results

def generate_mermaid(results, output_path):
    """分析結果からMermaid図を生成"""

    # 境界寄り（ratio > 1.0）と中央寄り（ratio < 1.0）に分類
    boundary_factors = sorted([r for r in results if r['ratio'] > 1.0],
                              key=lambda x: x['ratio'], reverse=True)
    center_factors = sorted([r for r in results if r['ratio'] < 1.0],
                            key=lambda x: x['ratio'])

    mermaid_code = [
        "# ブロック単位 空間因子マップ",
        "",
        "この図は、LFV（局所的破綻）のトリガー因子が「境界部」と「中央部」でどのように異なるかを示しています。",
        "データソース: LFVブロックの分析結果（検出条件: SSIM ≥ 0.95 かつ Delta閾値超過）",
        "",
        "```mermaid",
        "graph TD",
        '    A["<strong>LFV空間因子マップ</strong><br/>(ブロック単位分析)"]',
        ""
    ]

    # 境界部サブグラフ
    mermaid_code.extend([
        "    subgraph 境界部で多いトリガー",
        "        direction TB",
        '        B_Header["<strong>境界バイアス因子</strong>"]',
        "        style B_Header fill:#ffadad,stroke:#a40000",
        ""
    ])

    for i, factor in enumerate(boundary_factors):
        node_id = f"B{i}"
        label = f"{factor['display_name']}<br/>境界{factor['boundary_pct']:.1f}% vs 中央{factor['center_pct']:.1f}%<br/>({factor['ratio']:.2f}x)"
        mermaid_code.append(f'        B_Header --> {node_id}["{label}"]')

    mermaid_code.append("    end")
    mermaid_code.append("")

    # 中央部サブグラフ
    mermaid_code.extend([
        "    subgraph 中央部で多いトリガー",
        "        direction TB",
        '        C_Header["<strong>中央バイアス因子</strong>"]',
        "        style C_Header fill:#a0c4ff,stroke:#0047ab",
        ""
    ])

    for i, factor in enumerate(center_factors):
        node_id = f"C{i}"
        center_ratio = 1.0 / factor['ratio'] if factor['ratio'] > 0 else float('inf')
        label = f"{factor['display_name']}<br/>中央{factor['center_pct']:.1f}% vs 境界{factor['boundary_pct']:.1f}%<br/>(中央が{center_ratio:.2f}x)"
        mermaid_code.append(f'        C_Header --> {node_id}["{label}"]')

    mermaid_code.append("    end")
    mermaid_code.append("")

    # メインリンク
    mermaid_code.append("    A --> B_Header")
    mermaid_code.append("    A --> C_Header")
    mermaid_code.append("```")
    mermaid_code.append("")

    # 結論セクション
    mermaid_code.extend([
        "## 結論",
        "",
        "### 境界部のLFV主要因",
        ""
    ])

    if boundary_factors:
        top = boundary_factors[0]
        mermaid_code.append(f"**{top['display_name']}** が最も境界偏りが大きい（{top['ratio']:.2f}x）")
        mermaid_code.append("")
        mermaid_code.append("原因: パディング処理、境界条件、オーバーラップ処理の問題")

    mermaid_code.extend([
        "",
        "### 中央部のLFV主要因",
        ""
    ])

    if center_factors:
        top = center_factors[0]
        center_ratio = 1.0 / top['ratio'] if top['ratio'] > 0 else float('inf')
        mermaid_code.append(f"**{top['display_name']}** が最も中央偏りが大きい（中央が{center_ratio:.2f}x）")
        mermaid_code.append("")
        mermaid_code.append("原因: 複雑なテクスチャ領域の処理劣化")

    # ファイル出力
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(mermaid_code))

    print(f"Mermaid因子マップを生成しました: {output_path}")
    return mermaid_code

def main():
    parser = argparse.ArgumentParser(
        description='ブロック単位のLFV因子マップを生成'
    )
    parser.add_argument('--csv_path', required=True,
                        help='boundary_trigger_analysis_*.csvのパス')
    parser.add_argument('--output_path', default='block_factor_map.md',
                        help='出力Markdownファイルのパス')

    args = parser.parse_args()

    # CSV存在確認
    if not Path(args.csv_path).exists():
        print(f"エラー: CSVファイルが見つかりません: {args.csv_path}")
        return

    print(f"入力CSV: {args.csv_path}")
    print("Mermaid図を生成中...")

    # 分析結果読み込み
    results = get_trigger_analysis(args.csv_path)

    # 結果表示
    print("\n=== トリガー因子分析結果 ===")
    print(f"{'因子':<30} {'境界%':>10} {'中央%':>10} {'比率':>10}")
    print("-" * 65)

    for r in sorted(results, key=lambda x: x['ratio'], reverse=True):
        print(f"{r['display_name']:<30} {r['boundary_pct']:>9.2f}% {r['center_pct']:>9.2f}% {r['ratio']:>9.2f}x")

    # Mermaid図生成
    print("\nMermaid図を生成中...")
    generate_mermaid(results, args.output_path)

if __name__ == '__main__':
    main()
