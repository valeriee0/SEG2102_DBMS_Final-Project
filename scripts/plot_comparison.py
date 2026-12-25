
"""Generate comparative benchmark plots for 100K vs 500K datasets."""

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

BASE_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = BASE_DIR / "results"
OUTPUT_DIR = RESULTS_DIR / "figures_comparison"

FILE_100K = RESULTS_DIR / "benchmark_summary_100k.csv"
FILE_500K = RESULTS_DIR / "500k" / "benchmark_summary.csv"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

df_100k = pd.read_csv(FILE_100K)
df_500k = pd.read_csv(FILE_500K)

df_100k = df_100k.set_index("scenario")
df_500k = df_500k.set_index("scenario")

scenarios = df_100k.index.tolist()
x = np.arange(len(scenarios))
width = 0.35

metrics = [
    ("mean_latency_ms", "Mean Query Latency", "Latency (ms)",
     "01_comparison_latency.png"),
    ("mean_docs_examined", "Mean Documents Examined", "Documents",
     "02_comparison_docs_examined.png"),
    ("index_size_mb", "Index Storage", "Storage (MB)",
     "03_comparison_index_storage.png"),
    ("mean_write_docs_per_second", "Mean Write Throughput",
     "Documents per second", "04_comparison_write_throughput.png"),
]

for metric, title, ylabel, filename in metrics:
    fig, ax = plt.subplots(figsize=(10, 6))

    values_100k = df_100k.loc[scenarios, metric].values
    values_500k = df_500k.loc[scenarios, metric].values

    bars_100k = ax.bar(
        x - width / 2, values_100k, width, label="100K"
    )
    bars_500k = ax.bar(
        x + width / 2, values_500k, width, label="500K"
    )

    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.set_xticks(x)
    ax.set_xticklabels(scenarios, rotation=15, ha="right")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    ax.bar_label(bars_100k, fmt="%.1f", padding=3, fontsize=8)
    ax.bar_label(bars_500k, fmt="%.1f", padding=3, fontsize=8)

    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / filename, dpi=300)
    plt.close(fig)

print("Comparative visualizations generated successfully.")
print(f"Output folder: {OUTPUT_DIR}")
for _, _, _, filename in metrics:
    print(f"- {filename}")
