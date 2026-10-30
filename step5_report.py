
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ------------------------------------------------
# 1. FILE LOCATIONS
# ------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

INPUT_FILE = BASE_DIR / "runs.csv"

OUTPUT_DIR = BASE_DIR / "results_uniform_5pct"

OUTPUT_DIR.mkdir(exist_ok=True)


# ------------------------------------------------
# 2. LOAD AND VALIDATE DATA
# ------------------------------------------------

print("Loading simulation results...")

if not INPUT_FILE.exists():
    raise FileNotFoundError(INPUT_FILE)

df = pd.read_csv(INPUT_FILE)

if len(df) != 1000:
    raise ValueError(
        f"Expected 1000 rows, found {len(df)}"
    )

required_columns = [
    "R1", "R2", "R3", "C1", "C2",
    "f0_Hz",
    "bandwidth_Hz",
    "peak_gain_dB",
    "Status"
]

missing = set(required_columns) - set(df.columns)

if missing:
    raise ValueError(f"Missing columns: {missing}")

if not df["Status"].eq("SUCCESS").all():
    raise ValueError(
        "Some measurements failed. Check runs.csv."
    )

# Convert relevant columns to numeric
numeric_columns = [
    "R1", "R2", "R3", "C1", "C2",
    "f0_Hz",
    "bandwidth_Hz",
    "peak_gain_dB"
]

for column in numeric_columns:
    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )

if df[numeric_columns].isna().any().any():
    raise ValueError("Missing or invalid numerical values.")

if not np.isfinite(df[numeric_columns].to_numpy()).all():
    raise ValueError("Non-finite numerical values detected.")


# ------------------------------------------------
# 3. SAVE FINAL CSV
# ------------------------------------------------

df.to_csv(
    OUTPUT_DIR / "runs.csv",
    index=False
)

print("Final runs.csv saved.")


# ------------------------------------------------
# 4. STATISTICAL SUMMARY
# ------------------------------------------------

metrics = {
    "Centre Frequency (Hz)": "f0_Hz",
    "Bandwidth (Hz)": "bandwidth_Hz",
    "Peak Gain (dB)": "peak_gain_dB"
}

nominal_values = {
    "f0_Hz": 1000,
    "bandwidth_Hz": 200,
    "peak_gain_dB": 20 * np.log10(2)
}

summary_lines = []

summary_lines.append(
    "MONTE CARLO TOLERANCE ANALYSIS REPORT"
)

summary_lines.append("=" * 55)
summary_lines.append("Total simulations: 1000")
summary_lines.append("Distribution: Uniform")
summary_lines.append("Component tolerance: +/- 5%")
summary_lines.append("Random seed: 42")
summary_lines.append("Successful measurements: 1000")

summary_lines.append("\nSTATISTICAL RESULTS")
summary_lines.append("=" * 55)


for label, column in metrics.items():

    data = df[column]

    mean = data.mean()
    std = data.std()
    minimum = data.min()
    maximum = data.max()
    median = data.median()

    summary_lines.append(f"\n{label}")
    summary_lines.append(
        f"Nominal value       : {nominal_values[column]:.6f}"
    )
    summary_lines.append(f"Mean                : {mean:.6f}")
    summary_lines.append(f"Standard deviation  : {std:.6f}")
    summary_lines.append(f"Minimum             : {minimum:.6f}")
    summary_lines.append(f"Maximum             : {maximum:.6f}")
    summary_lines.append(f"Median              : {median:.6f}")

    if column == "peak_gain_dB":

        # Convert individual gain measurements from dB to V/V
        linear_gain = 10 ** (data / 20)

        linear_mean = linear_gain.mean()
        linear_std = linear_gain.std()

        relative_std = (linear_std / linear_mean) * 100

        summary_lines.append(
            f"Mean gain (V/V)     : {linear_mean:.6f}"
        )

        summary_lines.append(
            f"Std dev gain (V/V) : {linear_std:.6f}"
        )

        summary_lines.append(
            f"Relative std dev   : {relative_std:.3f}%"
        )

    else:

        relative_std = (std / abs(mean)) * 100

        summary_lines.append(
            f"Relative std dev   : {relative_std:.3f}%"
        )

    summary_lines.append(
        f"5th percentile     : {data.quantile(0.05):.6f}"
    )

    summary_lines.append(
        f"95th percentile    : {data.quantile(0.95):.6f}"
    )



# ------------------------------------------------
# 5. COMPONENT-RESULT CORRELATIONS
# ------------------------------------------------

components = ["R1", "R2", "R3", "C1", "C2"]

results = [
    "f0_Hz",
    "bandwidth_Hz",
    "peak_gain_dB"
]

correlation_matrix = df[
    components + results
].corr().loc[components, results]

summary_lines.append(
    "\n\nCOMPONENT-RESULT CORRELATIONS"
)

summary_lines.append("=" * 55)

summary_lines.append(
    correlation_matrix.to_string(float_format=lambda x: f"{x:.4f}")
)

summary_lines.append(
    "\nNote: Correlations indicate linear association, "
    "not causation."
)

summary_lines.append(
    "\nAcceptance yield not calculated: "
    "project-specific acceptance limits have not been supplied."
)


# Save summary
summary_path = OUTPUT_DIR / "summary.txt"

with open(summary_path, "w", encoding="utf-8") as file:
    file.write("\n".join(summary_lines))

print("Statistical summary saved.")


# ------------------------------------------------
# 6. HISTOGRAM GENERATION
# ------------------------------------------------

histogram_settings = [
    ("f0_Hz", "Centre Frequency", "Frequency (Hz)", 1000,
     "hist_f0.png"),

    ("bandwidth_Hz", "Bandwidth", "Bandwidth (Hz)", 200,
     "hist_bandwidth.png"),

    ("peak_gain_dB", "Peak Gain", "Gain (dB)",
     20 * np.log10(2), "hist_gain.png")
]


def create_histogram(column, title, xlabel, nominal, filename):

    plt.figure(figsize=(8, 5))

    plt.hist(
        df[column],
        bins=30,
        edgecolor="black"
    )

    plt.axvline(
        nominal,
        linestyle="--",
        linewidth=2,
        label=f"Nominal = {nominal:.3f}"
    )

    plt.axvline(
        df[column].mean(),
        linestyle="-.",
        linewidth=2,
        label=f"Mean = {df[column].mean():.3f}"
    )

    plt.xlabel(xlabel)
    plt.ylabel("Number of simulations")
    plt.title(f"Distribution of {title}")

    plt.legend()
    plt.grid(alpha=0.25)

    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / filename,
        dpi=200
    )

    plt.close()


# Individual histograms
for settings in histogram_settings:

    create_histogram(*settings)

    print(f"Generated {settings[4]}")


# ------------------------------------------------
# 7. COMBINED HISTOGRAM
# ------------------------------------------------

fig, axes = plt.subplots(1, 3, figsize=(16, 5))

for ax, settings in zip(axes, histogram_settings):

    column, title, xlabel, nominal, filename = settings

    ax.hist(
        df[column],
        bins=30,
        edgecolor="black"
    )

    ax.axvline(
        nominal,
        linestyle="--",
        linewidth=2,
        label="Nominal"
    )

    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Count")
    ax.legend()
    ax.grid(alpha=0.25)

plt.suptitle("Monte Carlo Results: 1000 Simulations")

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "histograms.png",
    dpi=200
)

plt.close()

print("Combined histograms generated.")


# ------------------------------------------------
# 8. SENSITIVITY HEATMAP
# ------------------------------------------------

fig, ax = plt.subplots(figsize=(9, 6))

image = ax.imshow(
    correlation_matrix.to_numpy(),
    aspect="auto",
    vmin=-1,
    vmax=1
)

ax.set_xticks(range(len(results)))
ax.set_xticklabels(
    ["Centre Frequency", "Bandwidth", "Peak Gain"]
)

ax.set_yticks(range(len(components)))
ax.set_yticklabels(components)

ax.set_title(
    "Component vs Performance Correlation"
)

# Add correlation values inside cells
for i in range(len(components)):

    for j in range(len(results)):

        value = correlation_matrix.iloc[i, j]

        ax.text(
            j,
            i,
            f"{value:.3f}",
            ha="center",
            va="center"
        )

fig.colorbar(
    image,
    ax=ax,
    label="Pearson correlation"
)

plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "sensitivity.png",
    dpi=200
)

plt.close()

print("Sensitivity heatmap generated.")


# ------------------------------------------------
# 9. FINAL OUTPUT
# ------------------------------------------------

print("\n" + "=" * 50)

print("STEP 5 COMPLETED SUCCESSFULLY!")

print("\nAll files saved in:")

print(OUTPUT_DIR)

print("\nGenerated files:")

for file in OUTPUT_DIR.iterdir():
    print("-", file.name)
