import pandas as pd

try:
    df = pd.read_csv('hierarchical_analysis_results/ssim_factor_trends.csv')
    unique_bins = df['ssim_bin'].unique()
    print("Available SSIM bins in ssim_factor_trends.csv:")
    # Sort the bins for easier reading
    try:
        unique_bins_sorted = sorted(unique_bins, key=lambda x: float(x.split('-')[0]) if '-' in x else float(x), reverse=True)
        for b in unique_bins_sorted:
            print(b)
    except:
        print(unique_bins)
except FileNotFoundError:
    print("Error: ssim_factor_trends.csv not found.")
except Exception as e:
    print(f"An error occurred: {e}")
