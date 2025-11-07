import os
import matplotlib.pyplot as plt
from sklearn.inspection import partial_dependence
import pandas as pd
import numpy as np
import statsmodels.api as sm
import traceback

class StatsmodelsWrapper:
    def __init__(self, model):
        self.model = model
        self._estimator_type = "regressor"
        self.exog_names = getattr(model.model, "exog_names", [])

    def fit(self, X, y=None):
        self.is_fitted_ = True
        return self

    def predict(self, X):
        X_pred = X.copy()
        if "const" in self.exog_names and "const" not in X_pred.columns:
            X_pred = sm.add_constant(X_pred, has_constant='add')
        
        if self.exog_names:
            X_pred = X_pred.reindex(columns=self.exog_names, fill_value=0)
            
        preds = self.model.predict(X_pred)
        return np.asarray(preds)

def generate_pdp_plots(model, X_data, feature_names, output_dir, model_id, plot_type="Z_Nonlinear"):
    """Generates and saves Partial Dependence Plots and their data for each given feature."""
    if model is None or X_data.empty or not feature_names:
        print(f"  > Warning: Skipping PDP generation for {model_id} due to insufficient data or model.")
        return

    print(f"  > Generating PDPs for {model_id} ({plot_type})...")
    pdp_dir = os.path.join(output_dir, "pdp_plots")
    os.makedirs(pdp_dir, exist_ok=True)

    valid_features = [f for f in feature_names if f in X_data.columns]
    if not valid_features:
        print(f"  > Warning: No valid features found in X_data for PDP generation for {model_id}.")
        return

    try:
        wrapped_model = StatsmodelsWrapper(model)
        wrapped_model.fit(X_data)

        for feature in valid_features:
            if feature == 'const':
                continue

            pdp_results = partial_dependence(
                wrapped_model,
                X=X_data,
                features=[feature],
                kind='average'
            )

            fig, ax = plt.subplots(figsize=(10, 8))
            ax.plot(pdp_results['grid_values'][0], pdp_results['average'][0])
            ax.set_xlabel(feature)
            ax.set_ylabel('Partial Dependence')
            ax.set_title(f"Partial Dependence Plot for {feature} on {model_id} ({plot_type})")
            plt.tight_layout()
            image_path = os.path.join(pdp_dir, f"pdp_{model_id}_{plot_type}_{feature}.png")
            plt.savefig(image_path)
            plt.close()
            print(f"  > Saved PDP to {image_path}")

            pdp_data = pd.DataFrame({
                'feature': feature,
                'x_value': pdp_results['grid_values'][0],
                'y_value': pdp_results['average'][0]
            })
            csv_path = os.path.join(pdp_dir, f"pdp_{model_id}_{plot_type}_{feature}.csv")
            pdp_data.to_csv(csv_path, index=False)
            print(f"  > Saved PDP data to {csv_path}")

    except Exception as e:
        print(f"  > Error generating PDPs for {model_id} ({plot_type}):")
        traceback.print_exc()