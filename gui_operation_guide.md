# LFV-CPS GUI 操作ガイド

このガイドでは、LFV-CPSアプリケーションのGUIの基本的な操作方法を、データインポートから分析の実行まで順を追って説明します。

## ステップ0: データの準備

GUIを起動する前に、以下のデータが準備されていることを確認してください。

*   **Local CSV Root Directory (ローカルCSVルートディレクトリ):** 各画像ごとのサブフォルダを含み、その各画像フォルダ内に `p6_local_quality_data.csv` (または類似のローカル品質CSV) ファイルが格納されているルートディレクトリ。
*   **Global CSV Path (グローバルCSVパス):** すべての画像に対するグローバル特徴量を含む単一のCSVファイル (例: `batch_analysis.csv`)。

## ステップ1: データインポートの実行

このステップでは、ローカルおよびグローバルCSVデータをSQLiteデータベース (`lfv_analysis.db`) にインポートします。

1.  **「Local CSV Root Dir」フィールド:**
    *   このフィールドの横にある「Browse...」ボタンをクリックします。
    *   すべてのローカルCSVデータが格納されているルートディレクトリを選択します (例: `/path/to/your/local_data_root`)。
2.  **「Global CSV Path」フィールド:**
    *   このフィールドの横にある「Browse...」ボタンをクリックします。
    *   グローバルCSVファイルを選択します (例: `/path/to/your/global_data.csv`)。
3.  **「Database Path」フィールド:**
    *   このフィールドは通常、現在の作業ディレクトリの `lfv_analysis.db` がデフォルトで設定されています。別のデータベースファイルや場所を使用したい場合は変更できます。
4.  **「1. Run Data Import」ボタンをクリック:**
    *   これによりインポートプロセスが開始されます。GUIの出力ログに進行状況が表示されます。
    *   ログに「Data import process finished.」と表示されるまで待ちます。

## ステップ2: 分析の実行

このステップでは、主要な分析パイプラインを実行し、特徴量を抽出し、初期分析を実行します。

1.  **「2. Run Analysis」ボタンをクリック:**
    *   これにより主要な分析が実行されます。タイムスタンプ付きフォルダ (例: `analysis_results_YYYYMMDD_HHMMSS`) が作成され、さまざまな分析出力がそこに保存されます。
    *   出力ログに進行状況が表示されます。
    *   正常に完了すると、「Feature Data for Anomaly」フィールドに `global_features_for_anomaly.csv` へのパスが自動的に入力されます。

## ステップ3: PDP閾値分析の実行

このステップでは、Partial Dependence Plot (PDP) CSVを分析して、有意な閾値を特定します。

1.  **「3. Run PDP Threshold Analysis」ボタンをクリック:**
    *   これにより、最新の分析結果からのPDPデータが分析されます。
    *   出力ログに進行状況が表示されます。
    *   正常に完了すると、自動的に「特徴量ランキングの生成」がトリガーされます。

## ステップ4: 異常検出の実行

このステップでは、ランキングルールに基づいて特徴量データ内の異常を検出します。

1.  **「Ranking CSV for Anomaly」フィールド:**
    *   このフィールドは、「Run PDP Threshold Analysis」と「Generate Feature Ranking」が完了すると自動的に入力されます。入力されない場合は、最新の分析結果ディレクトリ内の `threshold_results` フォルダから特徴量ランキングCSV (例: `feature_ranking_YYYYMMDD_HHMMSS.csv`) を手動で参照して選択できます。
2.  **「Feature Data for Anomaly」フィールド:**
    *   このフィールドは、「Run Analysis」が完了すると自動的に入力されます。入力されない場合は、最新の分析結果ディレクトリからグローバル特徴量CSV (例: `global_features_for_anomaly.csv`) を手動で参照して選択できます。
3.  **「4. Run Anomaly Detection」ボタンをクリック:**
    *   これにより異常検出が実行されます。結果は、最新の分析結果の `anomaly_results` サブディレクトリ内のタイムスタンプ付きCSVに保存されます。

## ステップ5: 空間分析の実行

この新しいステップでは、ローカルSSIMデータから空間メトリックを計算し、それらをグローバル特徴量と統合します。

1.  **「5. Run Spatial Analysis」ボタンをクリック:**
    *   これにより空間分析パイプラインが実行されます。最新の `analysis_results_YYYYMMDD_HHMMSS` ディレクトリ内にタイムスタンプ付きフォルダ (例: `spatial_analysis_results_YYYYMMDD_HHMMSS`) が作成されます。
    *   出力ログに進行状況が表示されます。
    *   正常に完了すると、ログに `spatial_analysis_insights.md` と `integrated_analysis_results.csv` へのパスが表示され、`spatial_analysis_insights.md` の内容がGUIのテキストエリアに直接表示されます。

## ステップ6: 空間的洞察の可視化

このステップでは、空間分析の結果に基づいて、特徴量間の相関関係を視覚化します。P値の計算とCSVへの保存も行われます。

1.  **「6. Visualize Spatial Insights」ボタンをクリック:**
    *   これにより、`integrated_analysis_results.csv` を使用して、空間メトリックと他の特徴量との間の相関関係が分析・視覚化されます。
    *   出力ディレクトリ (例: `analysis_results_YYYYMMDD_HHMMSS/spatial_insight_plots/`) に以下のファイルが生成されます。
        *   **相関プロット**: 強相関および中程度の相関を持つ特徴量ペアごとに散布図が生成されます。各プロットのタイトルには、ピアソン相関係数 (r)、決定係数 (R²)、および**P値 (p)** が表示されます。P値が0.05未満であれば、その相関は統計的に有意であると判断できます。
        *   **相関ヒートマップ**: 全特徴量間の相関を示す静的なPNG画像とインタラクティブなHTMLファイルが生成されます。
        *   **`correlation_summary.csv`**: 検出されたすべての相関ペアについて、`feature_1`、`feature_2`、`correlation` (r)、`r_squared` (R²)、`p_value` (p)、および `strength` (相関の強さ: strong/moderate) が一覧で含まれるCSVファイルです。このファイルは、網羅的な多変量分析の次のステップで利用されます。
    *   出力ログに進行状況が表示されます。
    *   正常に完了すると、ログに生成されたファイルのパスが表示されます。

## ステップ7: 包括的な多変量分析の実行

このステップでは、GUIの「6. Visualize Spatial Insights」で特定された強い相関を持つ特徴量に基づき、網羅的な多変量回帰分析と部分依存プロット（PDP）分析を自動的に実行します。これにより、各因子の相対的な影響度を定量的に評価できます。

1.  **「7. Run Comprehensive Multivariate Analysis」ボタンをクリック:**
    *   これにより、最新の分析結果ディレクトリから `correlation_summary.csv` が読み込まれます。
    *   R²が0.5以上の「強い相関」を持つ特徴量が自動的に目的変数として特定されます。
    *   特定された各目的変数について、多変量回帰分析とPDP閾値分析が順次実行されます。
    *   各分析結果（回帰の詳細CSV、PDPプロット、特徴量ランキングなど）は、対応する出力ディレクトリ（例: `analysis_results_YYYYMMDD_HHMMSS/model_model3/model_目的変数名/`）に保存されます。
    *   出力ログに進行状況が表示されます。
    *   正常に完了すると、ログに各分析の完了メッセージが表示されます。
