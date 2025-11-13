import os
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter
from sklearn.inspection import partial_dependence
import pandas as pd
import numpy as np
import statsmodels.api as sm
import traceback
import plotly.graph_objects as go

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

def generate_pdp_plots(model, X_data, feature_names, output_dir, model_id, plot_type="Z_Nonlinear", save_html=False):
    """Generates and saves Partial Dependence Plots and their data for each given feature."""
    if model is None or X_data.empty or not feature_names:
        print(f"  > Warning: Skipping PDP generation for {model_id} due to insufficient data or model.")
        return

    print(f"  > Generating PDPs for {model_id} ({plot_type})...")
    pdp_dir = os.path.join(output_dir, "pdp_plots")
    os.makedirs(pdp_dir, exist_ok=True)

    # Convert relevant integer columns to float to avoid scikit-learn FutureWarning
    # Specifically target columns that might be quadratic terms of integer features
    # and resolution-related columns that might be used in PDPs.
    X_processed = X_data.copy() # Work on a copy to avoid modifying the original DataFrame
    for col in X_processed.columns:
        # Check if column is numeric and integer type
        if pd.api.types.is_integer_dtype(X_processed[col]):
            # Convert to float if it's a resolution-related column or a quadratic term
            if ('_width' in col or '_height' in col or col.endswith('_sq')):
                X_processed[col] = X_processed[col].astype(float)

    valid_features = [f for f in feature_names if f in X_processed.columns]
    if not valid_features:
        print(f"  > Warning: No valid features found in X_data for PDP generation for {model_id}.")
        return

    try:
        wrapped_model = StatsmodelsWrapper(model)
        wrapped_model.fit(X_processed) # Fit with processed X_data

        for feature in valid_features:
            if feature == 'const':
                continue

            pdp_results = partial_dependence(
                wrapped_model,
                X=X_processed, # Use the processed DataFrame here
                features=[feature],
                kind='average'
            )

            # Calculate slope
            x_values = pdp_results['grid_values'][0]
            y_values = pdp_results['average'][0]

            # ガード節: x_valuesの要素が2未満の場合、傾き計算をスキップ
            if len(x_values) < 2:
                print(f"  > Warning: Skipping slope calculation and plot for '{feature}' as it has only one unique value.")
                continue

            slopes = np.gradient(y_values, x_values)

            # --- Dynamic Slope Scaling ---
            max_abs_slope = np.max(np.abs(slopes))
            scaled_slopes = slopes
            slope_axis_label = "Slope"

            if 0 < max_abs_slope < 1.0:
                exponent = int(np.floor(np.log10(max_abs_slope)))
                # Choose a 'nice' exponent, a multiple of 3
                nice_exponent = 3 * (exponent // 3)
                if nice_exponent > 0: # handle edge cases
                    nice_exponent = 0
                
                scaling_factor = 10**(-nice_exponent)
                scaled_slopes = slopes * scaling_factor
                # Use superscript for the exponent in the label
                slope_axis_label = f"Slope (x 10⁻³)" if nice_exponent == -3 else f"Slope (x 10⁻⁶)" if nice_exponent == -6 else f"Slope (x 10⁻⁹)" if nice_exponent == -9 else f"Slope (x 1e{nice_exponent})"

            # Define title before using it in both plots
            title = f"Partial Dependence and Slope for {feature} on {model_id} ({plot_type})"

            # --- Matplotlib (PNG) Plotting ---
            fig, ax = plt.subplots(figsize=(12, 8))
            
            line1, = ax.plot(x_values, y_values, color='blue', label='Partial Dependence')
            ax.set_xlabel(feature, fontsize=12)
            ax.set_ylabel('Partial Dependence', color='blue', fontsize=12)
            ax.tick_params(axis='y', labelcolor='blue')

            ax2 = ax.twinx()
            
            # --- Dynamic Precision Formatting ---
            # Determine appropriate precision for display
            # Fixed precision of 2 decimal places for scaled values, as requested for paper presentation.
            precision = 2
            
            from matplotlib.ticker import FormatStrFormatter
            formatter = FormatStrFormatter(f'%.{precision}f')
            ax2.yaxis.set_major_formatter(formatter)
            # ------------------------------------

            line2, = ax2.plot(x_values, scaled_slopes, color='red', linestyle='--', label='Slope')
            ax2.set_ylabel(slope_axis_label, color='red', fontsize=12)
            ax2.tick_params(axis='y', labelcolor='red')
            
            ax.legend(handles=[line1, line2], loc='upper left')
            fig.suptitle(title, y=0.03, va='bottom', ha='center', fontsize=14)
            
            plt.tight_layout(rect=[0, 0.05, 1, 1])
            
            slope_tick_vals = ax2.get_yticks()
            slope_tick_text = [label.get_text() for label in ax2.get_yticklabels()]

            image_path = os.path.join(pdp_dir, f"pdp_{model_id}_{plot_type}_{feature}.png")
            plt.savefig(image_path)
            plt.close()
            print(f"  > Saved Matplotlib PNG to {image_path}")

            # --- Plotly (HTML) Plotting ---
            if save_html: # Conditional saving
                plotly_fig = go.Figure()

                plotly_fig.add_trace(go.Scatter(
                    x=x_values, y=y_values,
                    mode='lines',
                    name='Partial Dependence',
                    yaxis='y1',
                    line=dict(color='blue'),
                    hovertemplate=f'<b>{feature}</b>: %{{x}}<br><b>Partial Dependence</b>: %{{y:.4f}}<extra></extra>'
                ))

                plotly_fig.add_trace(go.Scatter(
                    x=x_values, y=scaled_slopes,
                    mode='lines',
                    name='Slope',
                    yaxis='y2',
                    line=dict(color='red', dash='dash'),
                    hovertemplate=f'<b>{feature}</b>: %{{x}}<br><b>Slope</b>: %{{y:.4f}}<extra></extra>'
                ))

                plotly_fig.update_layout(
                    title=dict(
                        text=title,
                        y=0.05,
                        x=0.5,
                        xanchor='center',
                        yanchor='bottom'
                    ),
                    xaxis_title=feature,
                    yaxis=dict(
                        title=dict(
                            text='Partial Dependence',
                            font=dict(color='blue')
                        ),
                        tickfont=dict(color='blue')
                    ),
                    yaxis2=dict(
                        title=dict(
                            text=slope_axis_label,
                            font=dict(color='red')
                        ),
                        tickfont=dict(color='red'),
                        overlaying='y',
                        side='right',
                        tickvals=slope_tick_vals,
                        ticktext=slope_tick_text
                    ),
                    legend=dict(x=0.01, y=0.99, xanchor='left', yanchor='top'),
                    hovermode='x unified'
                )
                
                html_path = os.path.join(pdp_dir, f"pdp_{model_id}_{plot_type}_{feature}.html")
                plotly_fig.write_html(html_path)
                print(f"  > Saved Plotly HTML to {html_path}")

            # Save data (original, unscaled slopes)
            pdp_data = pd.DataFrame({
                'feature': feature,
                'x_value': x_values,
                'y_value': y_values,
                'slope': slopes
            })
            csv_path = os.path.join(pdp_dir, f"pdp_{model_id}_{plot_type}_{feature}.csv")
            pdp_data.to_csv(csv_path, index=False)
            print(f"  > Saved PDP data with slopes to {csv_path}")

    except Exception as e:
        print(f"  > Error generating PDPs for {model_id} ({plot_type}):")
        traceback.print_exc()