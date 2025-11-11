# `ssim_hierarchical_analyzer.py` 説明書

このスクリプトは、`lfv_analysis.db` データベース内の局所SSIM（local_ssim）データを分析し、SSIM値に基づいた階層的な空間分布を明らかにすることを目的としています。

## 主な機能

1.  **SSIMヒートマップの生成**:
    *   データベース内の画像（`image_id`）ごとに、128x128のSSIMヒートマップを生成します。
    *   生成されたヒートマップは、指定された出力ディレクトリ内の `ssim_heatmaps/` フォルダにPNG画像として保存されます。

2.  **SSIM値の階層分類**:
    *   各ピクセルブロックのSSIM値を、以下の4つの階層に分類します。
        *   **Excellent**: SSIM >= 0.95
        *   **Good**: 0.90 <= SSIM < 0.95
        *   **Moderate**: 0.85 <= SSIM < 0.90
        *   **Poor**: SSIM < 0.85

3.  **空間分布の集計**:
    *   モデルごと、SSIM階層ごと、そして空間的な位置（`row`, `col`）ごとに、いくつの画像パッチがそのカテゴリに属するかを集計します。
    *   この集計結果は、`ssim_hierarchical_distribution.csv` という名前のCSVファイルに出力されます。このCSVは、後の可視化ステップ（`visualize_hierarchical_distribution.py`）で使用されます。

## 実行方法

```bash
python ssim_hierarchical_analyzer.py --db_path lfv_analysis.db --output_dir ./analysis_results
```

*   `--db_path`: 分析対象のSQLiteデータベースファイルへのパス。
*   `--output_dir`: 分析結果（CSVとヒートマップ画像）を保存するディレクトリ。

## 出力ファイル

*   `{output_dir}/ssim_hierarchical_distribution.csv`: モデル・階層・空間位置ごとのパッチ数を集計したデータ。
*   `{output_dir}/ssim_heatmaps/`: 画像ごとのSSIMヒートマップ画像（例: `heatmap_model1_image1_normal.png`）。
