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
