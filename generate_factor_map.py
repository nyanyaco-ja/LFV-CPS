import pandas as pd
import numpy as np
import argparse
from pathlib import Path

def get_display_name(factor_name):
    """Returns a more readable name for a given factor."""
    display_map = {
        'lab_L_mean': "lab_L_mean (明るさ)",
        'lpips': "lpips (知覚品質)",
        'ms_ssim': "ms_ssim (多尺度SSIM)",
        'psnr': "psnr (S/N比)",
        'histogram_corr': "histogram_corr (ヒストグラム相関)",
        'contrast_diff_pct': "contrast_diff_pct (コントラスト変化率)",
        'local_quality_min': "local_quality_min (局所品質の最小値)",
        'noise': "noise (ノイズ)",
        'high_freq_ratio': "high_freq_ratio (高周波成分)",
        'contrast': "contrast (コントラスト)",
        'entropy': "entropy (エントロピー)",
        'edge_diff_pct': "edge_diff_pct (エッジ変化率)"
    }
    return display_map.get(factor_name, factor_name)

def generate_factor_map(analysis_csv_path, output_md_path):
    """
    Generates a Mermaid-formatted factor map with a revised layout.
    """
    try:
        df_results = pd.read_csv(analysis_csv_path)
    except FileNotFoundError:
        print(f"Error: Analysis results file not found at {analysis_csv_path}")
        return

    if df_results.empty:
        print("Analysis results CSV is empty. Cannot generate factor map.")
        return

    # --- Classify factors ---
    strong_factors = df_results[(df_results['significant_t']) & (df_results['significant_ks'])]
    aux_t_factors = df_results[(df_results['significant_t']) & (~df_results['significant_ks'])]
    aux_ks_factors = df_results[(~df_results['significant_t']) & (df_results['significant_ks'])]

    # --- Build Mermaid Code ---
    mermaid_code = [
        "# 空間法則の因子マップ\n",
        "この図は、画像の破綻が「中心寄り」になるか「周辺寄り」になるかの傾向と、それに関連する因子を階層的にまとめたものです。\n",
        "```mermaid",
        "graph TD", # Changed to TD for Top Down layout
        "    A[\"<strong>空間法則の因子マップ</strong>\"]",
        ""
    ]

    # --- 中心寄り傾向のサブグラフ ---
    mermaid_code.extend([
        "    subgraph 中心寄り傾向",
        "        direction TB", # Top Down within subgraph
        "        C_Strong[\"<strong>■ 強い因子 (平均・分布)</strong>\"]",
        "        C_Aux_T[\"<strong>■ 補助因子 (平均値)</strong>\"]",
        "        C_Aux_KS[\"<strong>■ 補助因子 (分布形状)</strong>\"]",
        "",
        "        style C_Strong fill:#ffadad,stroke:#a40000",
        "        style C_Aux_T fill:#ffd6a5,stroke:#b05c00",
        "        style C_Aux_KS fill:#caffbf,stroke:#2b6e19",
        ""
    ])

    def add_factor_nodes_and_links(df, parent_node_prefix, group_prefix, is_central_leaning=True):
        links = []
        for i, row in df.iterrows():
            factor_name = get_display_name(row['factor'])
            node_id = f"{group_prefix}{i}"
            
            # Determine direction for central-leaning
            if is_central_leaning:
                direction = "高" if row['mean_central'] > row['mean_peripheral'] else "低"
            else: # For peripheral-leaning, it's the inverse
                direction = "低" if row['mean_central'] > row['mean_peripheral'] else "高"
            
            links.append(f"        {parent_node_prefix} --> {node_id}[\"{factor_name} {direction}\"]")
        return links

    mermaid_code.extend(add_factor_nodes_and_links(strong_factors, "C_Strong", "FSC", is_central_leaning=True))
    mermaid_code.extend(add_factor_nodes_and_links(aux_t_factors, "C_Aux_T", "FTC", is_central_leaning=True))
    mermaid_code.extend(add_factor_nodes_and_links(aux_ks_factors, "C_Aux_KS", "FKC", is_central_leaning=True))
    mermaid_code.append("    end")
    mermaid_code.append("")

    # --- 周辺寄り傾向のサブグラフ ---
    mermaid_code.extend([
        "    subgraph 周辺寄り傾向",
        "        direction TB", # Top Down within subgraph
        "        P_Strong[\"<strong>■ 強い因子 (平均・分布)</strong>\"]",
        "        P_Aux_T[\"<strong>■ 補助因子 (平均値)</strong>\"]",
        "        P_Aux_KS[\"<strong>■ 補助因子 (分布形状)</strong>\"]",
        "",
        "        style P_Strong fill:#ffadad,stroke:#a40000",
        "        style P_Aux_T fill:#ffd6a5,stroke:#b05c00",
        "        style P_Aux_KS fill:#caffbf,stroke:#2b6e19",
        ""
    ])

    mermaid_code.extend(add_factor_nodes_and_links(strong_factors, "P_Strong", "FSP", is_central_leaning=False))
    mermaid_code.extend(add_factor_nodes_and_links(aux_t_factors, "P_Aux_T", "FTP", is_central_leaning=False))
    mermaid_code.extend(add_factor_nodes_and_links(aux_ks_factors, "P_Aux_KS", "FKP", is_central_leaning=False))
    mermaid_code.append("    end")
    mermaid_code.append("")

    # --- メインのリンク ---
    mermaid_code.append("    A --> C_Strong") # Link to the first node in the Central subgraph
    mermaid_code.append("    A --> P_Strong") # Link to the first node in the Peripheral subgraph
    mermaid_code.append("```")

    with open(output_md_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(mermaid_code))
    
    print(f"Revised factor map (vertical layout, fixed links) generated and saved to {output_md_path}")

def main():
    parser = argparse.ArgumentParser(description="Generate a revised Mermaid-formatted factor map from analysis results.")
    parser.add_argument('--analysis_csv_path', required=True, help='Path to the spatial_factor_analysis.csv file.')
    parser.add_argument('--output_md_path', default='spatial_factor_map.md', help='Path to save the generated Markdown file with Mermaid code.')
    args = parser.parse_args()

    generate_factor_map(args.analysis_csv_path, args.output_md_path)

if __name__ == "__main__":
    main()