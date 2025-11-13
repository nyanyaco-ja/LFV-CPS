import sqlite3

def get_db_connection(db_path):
    """データベース接続を取得します。"""
    return sqlite3.connect(db_path)

def create_tables(conn):
    """データベース内に必要なテーブルを作成します。"""
    cursor = conn.cursor()
    
    # local_analysis テーブル
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS local_analysis (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        condition_name TEXT,
        model_id TEXT,
        image_id TEXT,
        processing_type TEXT,
        row INTEGER,
        col INTEGER,
        local_ssim REAL
    );
    """)
    
    # global_analysis テーブル
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS global_analysis (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        condition_name TEXT,
        model_id TEXT,
        image_id TEXT,
        processing_type TEXT,
        original_path TEXT,
        upscaled_path TEXT,
        original_width INTEGER,
        original_height INTEGER,
        original_format TEXT,
        upscaled_width INTEGER,
        upscaled_height INTEGER,
        upscaled_format TEXT,
        ssim REAL,
        ms_ssim REAL,
        psnr REAL,
        lpips REAL,
        sharpness REAL,
        sharpness_diff_pct REAL,
        contrast REAL,
        contrast_diff_pct REAL,
        entropy REAL,
        noise REAL,
        edge_density REAL,
        edge_diff_pct REAL,
        artifact_block REAL,
        artifact_ringing REAL,
        artifact_total REAL,
        delta_e REAL,
        high_freq_ratio REAL,
        texture_complexity REAL,
        local_quality_mean REAL,
        local_quality_std REAL,
        local_quality_min REAL,
        histogram_corr REAL,
        lab_L_mean REAL,
        total_score REAL,
        UNIQUE(condition_name, model_id, image_id, processing_type)
    );
    """)
    
    # インデックスの作成
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_local_identifiers ON local_analysis (condition_name, model_id, image_id, processing_type);")
    
    conn.commit()
    print("Tables 'local_analysis' and 'global_analysis' are ready.")