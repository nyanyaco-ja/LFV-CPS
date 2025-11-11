# 空間法則の因子マップ

この図は、画像の破綻が「中心寄り」になるか「周辺寄り」になるかの傾向と、それに関連する因子を階層的にまとめたものです。

```mermaid
graph TD
    A["<strong>空間法則の因子マップ</strong>"]

    subgraph 中心寄り傾向
        direction TB
        C_Strong["<strong>■ 強い因子 (平均・分布)</strong>"]
        C_Aux_T["<strong>■ 補助因子 (平均値)</strong>"]
        C_Aux_KS["<strong>■ 補助因子 (分布形状)</strong>"]

        style C_Strong fill:#ffadad,stroke:#a40000
        style C_Aux_T fill:#ffd6a5,stroke:#b05c00
        style C_Aux_KS fill:#caffbf,stroke:#2b6e19

        C_Strong --> FSC0["lab_L_mean (明るさ) 高"]
        C_Strong --> FSC1["lpips (知覚品質) 高"]
        C_Strong --> FSC2["ms_ssim (多尺度SSIM) 低"]
        C_Strong --> FSC3["histogram_corr (ヒストグラム相関) 高"]
        C_Strong --> FSC4["contrast_diff_pct (コントラスト変化率) 高"]
        C_Strong --> FSC5["psnr (S/N比) 低"]
        C_Aux_T --> FTC6["local_quality_min (局所品質の最小値) 高"]
        C_Aux_T --> FTC7["noise (ノイズ) 高"]
        C_Aux_T --> FTC8["high_freq_ratio (高周波成分) 高"]
        C_Aux_KS --> FKC10["contrast (コントラスト) 低"]
        C_Aux_KS --> FKC12["entropy (エントロピー) 低"]
        C_Aux_KS --> FKC18["edge_diff_pct (エッジ変化率) 高"]
    end

    subgraph 周辺寄り傾向
        direction TB
        P_Strong["<strong>■ 強い因子 (平均・分布)</strong>"]
        P_Aux_T["<strong>■ 補助因子 (平均値)</strong>"]
        P_Aux_KS["<strong>■ 補助因子 (分布形状)</strong>"]

        style P_Strong fill:#ffadad,stroke:#a40000
        style P_Aux_T fill:#ffd6a5,stroke:#b05c00
        style P_Aux_KS fill:#caffbf,stroke:#2b6e19

        P_Strong --> FSP0["lab_L_mean (明るさ) 低"]
        P_Strong --> FSP1["lpips (知覚品質) 低"]
        P_Strong --> FSP2["ms_ssim (多尺度SSIM) 高"]
        P_Strong --> FSP3["histogram_corr (ヒストグラム相関) 低"]
        P_Strong --> FSP4["contrast_diff_pct (コントラスト変化率) 低"]
        P_Strong --> FSP5["psnr (S/N比) 高"]
        P_Aux_T --> FTP6["local_quality_min (局所品質の最小値) 低"]
        P_Aux_T --> FTP7["noise (ノイズ) 低"]
        P_Aux_T --> FTP8["high_freq_ratio (高周波成分) 低"]
        P_Aux_KS --> FKP10["contrast (コントラスト) 高"]
        P_Aux_KS --> FKP12["entropy (エントロピー) 高"]
        P_Aux_KS --> FKP18["edge_diff_pct (エッジ変化率) 低"]
    end

    A --> C_Strong
    A --> P_Strong
```