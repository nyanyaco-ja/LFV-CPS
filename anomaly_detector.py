import argparse
import pandas as pd
import os

def get_base_feature_name(feature_name):
    """Removes '_sq' suffix from a feature name if present."""
    if feature_name.endswith('_sq'):
        return feature_name[:-3] # Remove '_sq'
    return feature_name

def detect_anomalies(ranking_csv_path, feature_data_path, output_csv):
    """
    Detects anomalies in image feature data based on rules derived from a feature ranking CSV.
    """
    print(f"Loading anomaly rules from: {ranking_csv_path}")
    try:
        ranking_df = pd.read_csv(ranking_csv_path)
    except FileNotFoundError:
        print(f"Error: Ranking CSV not found at {ranking_csv_path}")
        return
    except Exception as e:
        print(f"Error reading ranking CSV: {e}")
        return

    if ranking_df.empty:
        print("No rules found in the ranking CSV. Aborting anomaly detection.")
        return

    print(f"Loading feature data from: {feature_data_path}")
    try:
        feature_data_df = pd.read_csv(feature_data_path)
    except FileNotFoundError:
        print(f"Error: Feature data CSV not found at {feature_data_path}")
        return
    except Exception as e:
        print(f"Error reading feature data CSV: {e}")
        return

    if feature_data_df.empty:
        print("No feature data found. Aborting anomaly detection.")
        return

    # Prepare rules
    anomaly_rules = []
    for _, row in ranking_df.iterrows():
        feature = row['feature']
        threshold = row['threshold_x_value']
        slope = row['slope_at_threshold']

        # Determine anomaly condition based on slope
        # If slope is negative, lower feature value means worse Z-law quality (anomaly)
        # If slope is positive, higher feature value means worse Z-law quality (anomaly)
        # For simplicity, let's assume we are looking for values that indicate *worse* quality
        # A negative slope means Z-law decreases as feature increases. So, if feature is high, Z-law is low.
        # A positive slope means Z-law increases as feature increases. So, if feature is low, Z-law is low.
        # This needs careful consideration based on the actual PDPs.
        # For now, let's assume we are looking for values that push Z-law quality *down*.
        # If slope is negative, and feature value is *above* threshold, Z-law is lower.
        # If slope is positive, and feature value is *below* threshold, Z-law is lower.
        
        # Re-evaluating: The threshold_x_value is where the *change* happens.
        # We want to detect when the feature value is in the "bad" region relative to the threshold.
        # If slope_at_threshold is negative (Z-law decreases as feature increases):
        #   Values *above* threshold_x_value are "bad".
        # If slope_at_threshold is positive (Z-law increases as feature increases):
        #   Values *below* threshold_x_value are "bad".
        
        # Let's refine this based on the PDP interpretation:
        # If slope_at_threshold is negative, it means as feature_value increases, Z-law decreases.
        # So, if feature_value > threshold_x_value, it's in the region where Z-law is lower.
        # If slope_at_threshold is positive, it means as feature_value increases, Z-law increases.
        # So, if feature_value < threshold_x_value, it's in the region where Z-law is lower.
        
        # This assumes Z-law quality is "better" when higher.
        # If Z-law quality is "worse" when higher (e.g., an error metric), then the logic flips.
        # Given Z-law is "quality", higher is better. So, we want to detect low Z-law.

        if slope < 0: # Z-law decreases as feature increases
            anomaly_condition = f"{feature} > {threshold}"
            check_func = lambda val, th=threshold: val > th
        else: # Z-law increases as feature increases
            anomaly_condition = f"{feature} < {threshold}"
            check_func = lambda val, th=threshold: val < th
        
        anomaly_rules.append({
            'feature': feature,
            'threshold': threshold,
            'slope': slope,
            'condition_str': anomaly_condition,
            'check_func': check_func
        })

    # Apply rules to feature data
    results = []
    # Assuming feature_data_df has columns like 'image_id', 'feature_name', 'feature_value'
    # Or, if it's wide format, 'image_id' and then columns for each feature.
    # Let's assume wide format for simplicity: 'image_id', 'ms_ssim', 'local_quality_mean', etc.
    
    # Need to pivot feature_data_df if it's in long format
    if 'feature_name' in feature_data_df.columns and 'feature_value' in feature_data_df.columns:
        # Assuming 'image_id' is the identifier
        id_col = 'image_id' if 'image_id' in feature_data_df.columns else feature_data_df.columns[0]
        feature_data_pivot = feature_data_df.pivot(index=id_col, columns='feature_name', values='feature_value')
    else:
        # Assume it's already in wide format
        id_col = feature_data_df.columns[0] # First column is ID
        feature_data_pivot = feature_data_df.set_index(id_col)

    for img_id, img_features in feature_data_pivot.iterrows():
        triggered_rules = []
        for rule in anomaly_rules:
            feature_name = rule['feature']
            if feature_name in img_features.index: # Check if feature exists for this image
                feature_value = img_features[feature_name]
                if rule['check_func'](feature_value):
                    triggered_rules.append(rule['condition_str'])
        
        status = "Anomaly" if triggered_rules else "Normal"
        severity_score = len(triggered_rules)
        
        results.append({
            'image_id': img_id,
            'status': status,
            'triggered_rules': "; ".join(triggered_rules),
            'severity_score': severity_score
        })

    results_df = pd.DataFrame(results)
    try:
        results_df.to_csv(output_csv, index=False)
        print(f"Anomaly detection results saved to: {output_csv}")
    except Exception as e:
        print(f"Error saving anomaly detection results: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Detect anomalies in image feature data.")
    parser.add_argument('--ranking_csv_path', required=True, help='Path to the feature ranking CSV (e.g., p-value filtered).')
    parser.add_argument('--feature_data_path', required=True, help='Path to a CSV containing feature data for images to analyze.')
    parser.add_argument('--output_csv', required=True, help='Path to save the anomaly detection results.')
    args = parser.parse_args()

    detect_anomalies(args.ranking_csv_path, args.feature_data_path, args.output_csv)
