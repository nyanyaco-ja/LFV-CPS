"""
データ完全性検証スクリプト

SHA-256チェックサムを使用してCSVファイルの完全性を検証します。
学術データの改ざん防止・検証に使用します。

使用方法:
    python verify_checksums.py --checksums_file checksums.txt
"""

import argparse
import hashlib
import os
import sys

def calculate_sha256(file_path):
    """ファイルのSHA-256ハッシュ値を計算"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def verify_checksums(checksums_file):
    """
    チェックサムファイルを読み込んで検証

    Parameters:
    -----------
    checksums_file : str
        checksums.txtのパス

    Returns:
    --------
    bool
        全ファイルが検証OKならTrue
    """
    if not os.path.exists(checksums_file):
        print(f"❌ Checksums file not found: {checksums_file}")
        return False

    checksums_dir = os.path.dirname(checksums_file)

    print("=" * 60)
    print("Data Integrity Verification")
    print("=" * 60)
    print(f"Checksums file: {checksums_file}")
    print()

    all_ok = True
    verified_count = 0
    failed_count = 0
    missing_count = 0

    with open(checksums_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()

            # SHA256(filename) = hash の形式を解析
            if line.startswith('SHA256(') and ') = ' in line:
                parts = line.split(') = ')
                if len(parts) == 2:
                    filename = parts[0].replace('SHA256(', '')
                    expected_hash = parts[1].strip()

                    file_path = os.path.join(checksums_dir, filename)

                    if not os.path.exists(file_path):
                        print(f"⚠️  {filename}: FILE NOT FOUND")
                        missing_count += 1
                        all_ok = False
                        continue

                    actual_hash = calculate_sha256(file_path)

                    if actual_hash == expected_hash:
                        print(f"✓ {filename}: OK")
                        verified_count += 1
                    else:
                        print(f"❌ {filename}: FAILED")
                        print(f"   Expected: {expected_hash}")
                        print(f"   Actual:   {actual_hash}")
                        failed_count += 1
                        all_ok = False

    print()
    print("=" * 60)
    print("Verification Summary")
    print("=" * 60)
    print(f"✓ Verified:  {verified_count}")
    print(f"❌ Failed:    {failed_count}")
    print(f"⚠️  Missing:   {missing_count}")
    print()

    if all_ok:
        print("✓ All files verified successfully!")
        print("  Data integrity confirmed.")
        return True
    else:
        print("❌ Verification failed!")
        print("  Data may have been modified or corrupted.")
        return False

def main():
    parser = argparse.ArgumentParser(
        description="Verify data integrity using SHA-256 checksums."
    )
    parser.add_argument('--checksums_file', required=True,
                       help='Path to the checksums file (e.g., checksums.txt)')

    args = parser.parse_args()

    success = verify_checksums(args.checksums_file)

    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
