
"""Analyse query-level performance and latency distribution for 100K/500K."""

from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
RESULTS = BASE_DIR / "results"
OUT = RESULTS / "analysis"
OUT.mkdir(parents=True, exist_ok=True)

FILES = {
    "100K": RESULTS / "benchmark_details_100k.csv",
    "500K": RESULTS / "500k" / "benchmark_details.csv",
}

SCENARIO_ORDER = [
    "S1_no_index",
    "S2_single_field",
    "S3_manual_ESR",
    "S4_recommender",
]

all_data = []

for dataset, filepath in FILES.items():
    df = pd.read_csv(filepath)
    df["dataset"] = dataset
    all_data.append(df)

data = pd.concat(all_data, ignore_index=True)

# 1. Query-level averages
query_summary = (
    data.groupby(["dataset", "scenario", "query_id"])
    .agg(
        mean_latency_ms=("latency_ms", "mean"),
        median_latency_ms=("latency_ms", "median"),
        mean_docs_examined=("docs_examined", "mean"),
        mean_n_returned=("n_returned", "mean"),
        measurements=("latency_ms", "count"),
    )
    .reset_index()
)

query_summary["scenario"] = pd.Categorical(
    query_summary["scenario"],
    categories=SCENARIO_ORDER,
    ordered=True,
)

query_summary = query_summary.sort_values(
    ["dataset", "query_id", "scenario"]
)

query_summary.to_csv(
    OUT / "query_level_comparison.csv", index=False
)

# 2. Latency distribution
distribution = (
    data.groupby(["dataset", "scenario"])["latency_ms"]
    .agg(
        count="count",
        mean="mean",
        median="median",
        std="std",
        min="min",
        max="max",
    )
    .reset_index()
)

p95 = (
    data.groupby(["dataset", "scenario"])["latency_ms"]
    .quantile(0.95)
    .rename("p95")
    .reset_index()
)

distribution = distribution.merge(
    p95, on=["dataset", "scenario"]
)

distribution["scenario"] = pd.Categorical(
    distribution["scenario"],
    categories=SCENARIO_ORDER,
    ordered=True,
)

distribution = distribution.sort_values(
    ["dataset", "scenario"]
)

distribution.to_csv(
    OUT / "latency_distribution_comparison.csv", index=False
)

# 3. S4 compared with S3 for each query
comparison = query_summary.pivot(
    index=["dataset", "query_id"],
    columns="scenario",
    values=["mean_latency_ms", "mean_docs_examined"],
)

s4_s3 = pd.DataFrame(index=comparison.index)

s4_s3["S3_mean_latency_ms"] = comparison[
    ("mean_latency_ms", "S3_manual_ESR")
]
s4_s3["S4_mean_latency_ms"] = comparison[
    ("mean_latency_ms", "S4_recommender")
]
s4_s3["S3_mean_docs_examined"] = comparison[
    ("mean_docs_examined", "S3_manual_ESR")
]
s4_s3["S4_mean_docs_examined"] = comparison[
    ("mean_docs_examined", "S4_recommender")
]

s4_s3["S4_latency_vs_S3_pct"] = (
    (s4_s3["S4_mean_latency_ms"] /
     s4_s3["S3_mean_latency_ms"] - 1) * 100
)

s4_s3["S4_docs_vs_S3_pct"] = (
    (s4_s3["S4_mean_docs_examined"] /
     s4_s3["S3_mean_docs_examined"] - 1) * 100
)

s4_s3 = s4_s3.reset_index()

s4_s3.to_csv(
    OUT / "S4_vs_S3_query_comparison.csv", index=False
)

# 4. Print concise results
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 180)

print("\n=== LATENCY DISTRIBUTION ===")
print(distribution.round(2).to_string(index=False))

print("\n=== QUERY-LEVEL MEAN LATENCY (ms) ===")
latency_table = query_summary.pivot(
    index=["dataset", "query_id"],
    columns="scenario",
    values="mean_latency_ms",
)
print(latency_table.round(2).to_string())

print("\n=== S4 vs S3 BY QUERY ===")
print(s4_s3.round(2).to_string(index=False))

print(f"\nAnalysis files saved in: {OUT}")
print("- query_level_comparison.csv")
print("- latency_distribution_comparison.csv")
print("- S4_vs_S3_query_comparison.csv")
