
"""Generate report-ready visualizations from MongoDB benchmark results."""

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


# Project paths
ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUTPUT = RESULTS / "figures"
OUTPUT.mkdir(parents=True, exist_ok=True)

summary = pd.read_csv(RESULTS / "benchmark_summary.csv")
details = pd.read_csv(RESULTS / "benchmark_details.csv")

scenario_order = [
    "S1_no_index",
    "S2_single_field",
    "S3_manual_ESR",
    "S4_recommender",
]

scenario_labels = [
    "S1: No Index",
    "S2: Single-field",
    "S3: Manual ESR",
    "S4: Recommender",
]

summary["scenario"] = pd.Categorical(
    summary["scenario"],
    categories=scenario_order,
    ordered=True,
)
summary = summary.sort_values("scenario")

# 1. Mean query latency
plt.figure(figsize=(9, 5))
plt.bar(scenario_labels, summary["mean_latency_ms"])
plt.ylabel("Mean Latency (ms)")
plt.title("Mean Query Latency by Indexing Scenario")
plt.xticks(rotation=15)
plt.tight_layout()
plt.savefig(OUTPUT / "01_mean_query_latency.png", dpi=300)
plt.close()

# 2. Mean documents examined
plt.figure(figsize=(9, 5))
plt.bar(scenario_labels, summary["mean_docs_examined"])
plt.ylabel("Mean Documents Examined")
plt.title("Average Documents Examined by Indexing Scenario")
plt.xticks(rotation=15)
plt.tight_layout()
plt.savefig(OUTPUT / "02_documents_examined.png", dpi=300)
plt.close()

# 3. Index storage
plt.figure(figsize=(9, 5))
plt.bar(scenario_labels, summary["index_size_mb"])
plt.ylabel("Index Size (MB)")
plt.title("Index Storage by Indexing Scenario")
plt.xticks(rotation=15)
plt.tight_layout()
plt.savefig(OUTPUT / "03_index_storage.png", dpi=300)
plt.close()

# 4. Write throughput
plt.figure(figsize=(9, 5))
plt.bar(scenario_labels, summary["mean_write_docs_per_second"])
plt.ylabel("Write Throughput (documents/second)")
plt.title("Insert Throughput by Indexing Scenario")
plt.xticks(rotation=15)
plt.tight_layout()
plt.savefig(OUTPUT / "04_write_throughput.png", dpi=300)
plt.close()

# 5. Mean latency by query pattern
query_latency = (
    details.groupby(["query_id", "scenario"], observed=False)["latency_ms"]
    .mean()
    .unstack()
    .reindex(columns=scenario_order)
)

ax = query_latency.plot(
    kind="bar",
    figsize=(12, 6),
    width=0.8,
)

ax.set_xlabel("Query Pattern")
ax.set_ylabel("Mean Latency (ms)")
ax.set_title("Mean Query Latency by Query Pattern and Scenario")
ax.set_xticklabels([f"Q{i}" for i in query_latency.index], rotation=0)
ax.legend(scenario_labels, title="Scenario")
plt.tight_layout()
plt.savefig(OUTPUT / "05_query_pattern_comparison.png", dpi=300)
plt.close()

# 6. Latency distribution
plt.figure(figsize=(10, 6))

latency_data = [
    details.loc[
        details["scenario"] == scenario,
        "latency_ms",
    ].dropna()
    for scenario in scenario_order
]

plt.boxplot(latency_data, tick_labels=scenario_labels)
plt.ylabel("Query Latency (ms)")
plt.title("Query Latency Distribution by Indexing Scenario")
plt.xticks(rotation=15)
plt.tight_layout()
plt.savefig(OUTPUT / "06_latency_distribution.png", dpi=300)
plt.close()

print("All visualizations generated successfully.")
print(f"Output folder: {OUTPUT}")

for file in sorted(OUTPUT.glob("*.png")):
    print(f"- {file.name}")
