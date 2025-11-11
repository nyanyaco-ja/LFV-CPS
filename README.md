# LFV-CPS (LFV Causality Identification and Universality Verification System)

This system aims to identify specific factors (X) related to AI-generated images through multiple regression analysis and to prove the existence of AI forgery by testing for spatial bias in Min SSIM values.

## Setup

1.  Activate the virtual environment:
    ```shell
    .\venv\Scripts\activate
    ```

2.  Install the required libraries:
    ```shell
    pip install -r requirements.txt
    ```

## Mermaid Diagram Generation (Node.js Dependency)

This project uses Mermaid diagrams to visualize analysis results. To render these diagrams into image files (e.g., PNG), Node.js and the `mermaid-cli` tool are required.

### Prerequisites

*   **Node.js and npm**: Ensure Node.js (which includes npm) is installed on your system.
    *   Download from [Node.js Official Website](https://nodejs.org/).

### Setup

1.  **Install Node.js Dependencies (Project-Local)**:
    Navigate to the project root directory in your terminal and run the following commands to initialize a Node.js project and install `mermaid-cli` locally:
    ```bash
    npm init -y
    npm install @mermaid-js/mermaid-cli
    ```

### Usage

To convert a Mermaid Markdown file (e.g., `spatial_factor_map.md`) into a high-resolution PNG image, use the locally installed `mmdc` command via `npx`:

```bash
npx mmdc -i spatial_factor_map.md -o spatial_factor_map_high_res_vertical_final.png -t neutral --width 1200 --height 1600 --scale 2
```

*   `-i spatial_factor_map.md`: Input Markdown file containing Mermaid code.
*   `-o spatial_factor_map_high_res_vertical_final.png`: Output PNG image file name.
*   `--scale 2`: Option to generate a high-resolution image.

## Usage

### GUI

Run the main application:
```shell
python main.py
```

### CLI

(Usage instructions will be added later)

## Analysis Results Files

After running the analysis pipeline (via the GUI's "Analyze" button or the CLI's `analyze` command), several CSV files are generated in the project root directory. These files provide a comprehensive summary and detailed statistical results of the AI forgery analysis.

### `LFV_Proof_Summary.csv`

This file provides a high-level overview of the analysis results, including key R-squared values and Chi-squared statistics. It serves as a quick summary of the main findings.

*   **`Z_linear_r_squared`**: R-squared value for the linear regression model explaining `Z_Shallow_Pct`.
*   **`Z_linear_adj_r_squared`**: Adjusted R-squared value for the linear regression model explaining `Z_Shallow_Pct`.
*   **`Z_nonlinear_r_squared`**: R-squared value for the non-linear regression model explaining `Z_Shallow_Pct`.
*   **`Z_nonlinear_adj_r_squared`**: Adjusted R-squared value for the non-linear regression model explaining `Z_Shallow_Pct`.
*   **`spatial_bias_chi2`**: Chi-squared statistic from the spatial bias test.
*   **`spatial_bias_p_value`**: P-value from the spatial bias test.
*   **`spatial_linear_r_squared`**: R-squared value for the linear regression model explaining `Distance from center`.
*   **`spatial_linear_adj_r_squared`**: Adjusted R-squared value for the linear regression model explaining `Distance from center`.
*   **`spatial_nonlinear_r_squared`**: R-squared value for the non-linear regression model explaining `Distance from center`.
*   **`spatial_nonlinear_adj_r_squared`**: Adjusted R-squared value for the non-linear regression model explaining `Distance from center`.

### Detailed Regression Results Files

These files provide the full statistical output for each regression model, suitable for academic reporting and detailed examination of each factor's influence. Each file contains:

*   **Factor Name**: The independent variable (e.g., `lpips`, `sharpness`, `const` for the intercept, and `_sq` for quadratic terms).
*   **`Coefficient`**: The estimated effect of the factor on the dependent variable.
*   **`Std_Error`**: The standard error of the coefficient, indicating its precision.
*   **`t_value`**: The t-statistic, used to test the significance of the coefficient.
*   **`p_value`**: The p-value associated with the t-statistic. A low p-value (typically < 0.05) indicates statistical significance.
*   **`[0.025`, `0.975]`**: The 95% confidence interval for the coefficient.

#### `Z_linear_regression_details.csv`
*   **Dependent Variable**: `Z_Shallow_Pct` (percentage of image blocks with SSIM < 0.75).
*   **Model**: Linear regression.
*   **Purpose**: Shows how each global image quality factor linearly influences the overall amount of quality degradation in an image.

#### `Z_nonlinear_regression_details.csv`
*   **Dependent Variable**: `Z_Shallow_Pct`.
*   **Model**: Non-linear regression (includes quadratic terms for independent variables).
*   **Purpose**: Shows how each global image quality factor, including its squared term, non-linearly influences the overall amount of quality degradation. This helps detect if the effect of a factor changes at different levels.

#### `spatial_linear_regression_details.csv`
*   **Dependent Variable**: `Distance from center` of the worst artifact (`X1`).
*   **Model**: Linear regression.
*   **Purpose**: Shows how each global image quality factor linearly influences *where* the worst artifact appears in the image (closer to center vs. further to edge).

#### `spatial_nonlinear_regression_details.csv`
*   **Dependent Variable**: `Distance from center` of the worst artifact (`X1`).
*   **Model**: Non-linear regression (includes quadratic terms).
*   **Purpose**: Shows how each global image quality factor, including its squared term, non-linearly influences *where* the worst artifact appears. This can reveal more complex spatial patterns.

## Running on Windows (PowerShell)

If you are using PowerShell on Windows, the virtual environment activation command is slightly different, and you might need to adjust the execution policy.

1.  **Open PowerShell and navigate to the project directory:**
    ```powershell
    cd C:\Projects\LFV-CPS
    # (Adjust the path above if your project is located elsewhere)
    ```

2.  **Temporarily change the Execution Policy (if needed):**
    This allows PowerShell to run local scripts. This change is only for the current PowerShell session.
    ```powershell
    Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
    ```

3.  **Activate the virtual environment:**
    ```powershell
    .\venv\Scripts\Activate.ps1
    ```
    You should see `(venv)` appear at the beginning of your PowerShell prompt, indicating the virtual environment is active.

4.  **Run the GUI application:**
    ```powershell
    python main.py
    ```

This will launch the LFV-CPS GUI application.

## Setup on a New PC

To run this application on a new PC, follow these steps for initial setup:

1.  **Install Python 3:**
    Ensure Python 3 is installed on the new PC. You can download it from [python.org](https://www.python.org/).

2.  **Copy the Project:**
    Copy the entire `LFV-CPS` project folder to your desired location on the new PC.

3.  **Recreate Virtual Environment and Install Dependencies (One-time setup):**
    Open a Command Prompt or PowerShell, navigate to the `LFV-CPS` project folder, and run the following commands:
    ```cmd
    REM 1. Create a new virtual environment
    python -m venv venv

    REM 2. Activate the virtual environment
    call venv\Scripts\activate.bat

    REM 3. Install required libraries
    pip install -r requirements.txt
    ```

After this one-time setup, you can simply double-click `run_app.bat` to launch the application.