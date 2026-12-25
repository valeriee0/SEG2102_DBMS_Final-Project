
"""Run the S1-S4 MongoDB indexing benchmark on a practice database."""

import argparse
import csv
import json
import statistics
import time
from pathlib import Path

from pymongo import MongoClient

from config import (
    MONGODB_URI,
    INDEX_BUDGET_K,
    RANDOM_SEED,
    REPETITIONS,
    WARMUP_READS,
    WRITE_PROBE_DOCUMENTS,
    WRITE_BATCH_SIZE,
)
from benchmarks.queries import get_query_workload
from src.scorer import make_temp_docs


# --------------------------------------------------
# INDEX CONFIGURATIONS
# --------------------------------------------------

SINGLE_FIELD_INDEXES = [
    [("customer_id", 1)],
    [("status", 1)],
    [("price", 1)],
    [("category", 1)],
    [("created_at", 1)],
    [("country", 1)],
]

MANUAL_ESR_INDEXES = [
    [("customer_id", 1)],
    [("status", 1), ("created_at", -1)],
    [("status", 1), ("price", 1)],
    [("category", 1), ("status", 1), ("created_at", -1)],
    [("customer_id", 1), ("created_at", -1)],
    [("created_at", 1)],
    [("country", 1), ("status", 1)],
    [("category", 1), ("price", 1)],
]


# --------------------------------------------------
# INDEX HELPERS
# --------------------------------------------------

def clear_extra_indexes(collection):
    """Remove all indexes except MongoDB's mandatory _id index."""
    for index in collection.list_indexes():
        if index["name"] != "_id_":
            collection.drop_index(index["name"])


def create_indexes(collection, index_specs):
    """Create the requested index definitions."""
    created = []

    for keys in index_specs:
        name = collection.create_index(keys)
        created.append({
            "name": name,
            "keys": [(field, direction) for field, direction in keys],
        })

    return created


def load_recommender_indexes(json_path, expected_db, expected_coll):
    """Read S4 index definitions and verify their database target."""
    path = Path(json_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Recommender output not found: {path}. "
            "Run src/run_recommender.py first."
        )

    payload = json.loads(path.read_text(encoding="utf-8"))

    if payload.get("database") != expected_db:
        raise ValueError("Recommender JSON database does not match benchmark database.")

    if payload.get("collection") != expected_coll:
        raise ValueError("Recommender JSON collection does not match benchmark collection.")

    selected = payload.get("selected_indexes", [])
    indexes = []

    for item in selected:
        keys = item.get("keys", [])
        if keys:
            indexes.append([(field, direction) for field, direction in keys])

    if not indexes:
        raise ValueError("No selected indexes found in recommender JSON.")

    return indexes


# --------------------------------------------------
# QUERY EXECUTION
# --------------------------------------------------

def execute_query(collection, query):
    """Execute one find query and return its elapsed time in milliseconds."""
    cursor = collection.find(query["filter"])

    if query.get("sort"):
        cursor = cursor.sort(list(query["sort"].items()))

    limit = query.get("limit", 0)
    if limit:
        cursor = cursor.limit(limit)

    start = time.perf_counter()
    list(cursor)
    elapsed_ms = (time.perf_counter() - start) * 1000

    return elapsed_ms


def explain_query(db, collection_name, query):
    """Collect execution statistics for one query."""
    find_command = {
        "find": collection_name,
        "filter": query["filter"],
    }

    if query.get("sort"):
        find_command["sort"] = query["sort"]

    if query.get("limit"):
        find_command["limit"] = query["limit"]

    result = db.command({
        "explain": find_command,
        "verbosity": "executionStats",
    })

    stats = result.get("executionStats", {})

    return {
        "docs_examined": stats.get("totalDocsExamined", 0),
        "n_returned": stats.get("nReturned", 0),
    }


# --------------------------------------------------
# WRITE BENCHMARK
# --------------------------------------------------

def measure_write_throughput(db, index_specs, repetition):
    """
    Measure insert throughput in a temporary collection.

    The benchmark collection is separate from the original orders collection.
    The same index definitions are recreated on it before inserting documents.
    """
    temp_name = f"_benchmark_write_probe_{repetition}"

    if temp_name in db.list_collection_names():
        db.drop_collection(temp_name)

    temp_collection = db[temp_name]

    try:
        for keys in index_specs:
            temp_collection.create_index(keys)

        documents = make_temp_docs(WRITE_PROBE_DOCUMENTS)

        start = time.perf_counter()

        for offset in range(0, len(documents), WRITE_BATCH_SIZE):
            batch = documents[offset:offset + WRITE_BATCH_SIZE]
            if batch:
                temp_collection.insert_many(batch, ordered=False)

        elapsed_s = time.perf_counter() - start

        throughput = (
            len(documents) / elapsed_s if elapsed_s > 0 else 0
        )

        return {
            "write_seconds": elapsed_s,
            "write_docs": len(documents),
            "write_docs_per_second": throughput,
        }

    finally:
        db.drop_collection(temp_name)


# --------------------------------------------------
# SCENARIO RUNNER
# --------------------------------------------------

def run_scenario(db, collection_name, scenario_name, index_specs, workload):
    collection = db[collection_name]

    print(f"\nRunning {scenario_name}...")

    # Start each scenario from a clean index state.
    clear_extra_indexes(collection)
    create_indexes(collection, index_specs)

    # Warm-up queries.
    for i in range(WARMUP_READS):
        query = workload[i % len(workload)]
        execute_query(collection, query)

    rows = []
    explain_cache = {}

    # Repeated read benchmark.
    for repetition in range(1, REPETITIONS + 1):
        for query in workload:
            query_id = query["query_id"]

            latency_ms = execute_query(collection, query)

            # Explain each query pattern once per scenario.
            cache_key = (query_id, query.get("repetition", 0))

            if cache_key not in explain_cache:
                explain_cache[cache_key] = explain_query(
                    db, collection_name, query
                )

            stats = explain_cache[cache_key]

            rows.append({
                "scenario": scenario_name,
                "repetition": repetition,
                "query_id": query_id,
                "latency_ms": round(latency_ms, 4),
                "docs_examined": stats["docs_examined"],
                "n_returned": stats["n_returned"],
            })

    # Index storage size.
    index_stats = db.command("collStats", collection_name)
    index_size_mb = index_stats.get("totalIndexSize", 0) / (1024 * 1024)

    # Write benchmark on a separate temporary collection.
    write_results = []
    for repetition in range(1, REPETITIONS + 1):
        write_results.append(
            measure_write_throughput(db, index_specs, repetition)
        )

    write_rates = [
        item["write_docs_per_second"] for item in write_results
    ]

    summary = {
        "scenario": scenario_name,
        "index_count": sum(
            1 for idx in collection.list_indexes()
            if idx["name"] != "_id_"
        ),
        "index_size_mb": round(index_size_mb, 4),
        "mean_latency_ms": round(
            statistics.mean(row["latency_ms"] for row in rows), 4
        ),
        "median_latency_ms": round(
            statistics.median(row["latency_ms"] for row in rows), 4
        ),
        "mean_docs_examined": round(
            statistics.mean(row["docs_examined"] for row in rows), 2
        ),
        "mean_write_docs_per_second": round(
            statistics.mean(write_rates), 2
        ),
    }

    print(f"Completed {scenario_name}")
    print(f"Mean latency: {summary['mean_latency_ms']} ms")
    print(f"Index size: {summary['index_size_mb']} MB")
    print(
        "Mean write throughput: "
        f"{summary['mean_write_docs_per_second']} docs/s"
    )

    return rows, summary


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Benchmark MongoDB indexing scenarios S1-S4."
    )

    parser.add_argument("--uri", default=MONGODB_URI)
    parser.add_argument("--db", default="indexlab_practice")
    parser.add_argument("--coll", default="practice_orders")
    parser.add_argument(
        "--recommender-json",
        default=f"results/recommended_k{INDEX_BUDGET_K}.json",
    )
    parser.add_argument(
        "--allow-non-practice",
        action="store_true",
        help="Explicitly allow benchmarking a database other than indexlab_practice.",
    )

    args = parser.parse_args()

    # Safety guard: never target the main project database by accident.
    if args.db != "indexlab_practice" and not args.allow_non_practice:
        raise ValueError(
            "Safety stop: benchmark defaults to indexlab_practice. "
            "Use --allow-non-practice only when you intentionally want "
            "to benchmark another database."
        )

    client = MongoClient(args.uri)
    db = client[args.db]
    collection = db[args.coll]

    try:
        if collection.estimated_document_count() == 0:
            raise ValueError(
                f"{args.db}.{args.coll} is empty. "
                "Prepare the practice dataset first."
            )

        print("=== Benchmark Environment ===")
        print(f"Database: {args.db}")
        print(f"Collection: {args.coll}")
        print(f"Documents: {collection.estimated_document_count():,}")
        print(f"Repetitions: {REPETITIONS}")
        print(f"Warm-up reads: {WARMUP_READS}")

        # The same deterministic workload is used for every scenario.
        workload = get_query_workload(
            seed=RANDOM_SEED,
            repetitions=10,
        )

        recommender_indexes = load_recommender_indexes(
            args.recommender_json,
            args.db,
            args.coll,
        )

        scenarios = [
            ("S1_no_index", []),
            ("S2_single_field", SINGLE_FIELD_INDEXES),
            ("S3_manual_ESR", MANUAL_ESR_INDEXES),
            ("S4_recommender", recommender_indexes),
        ]

        all_rows = []
        all_summaries = []

        for scenario_name, index_specs in scenarios:
            rows, summary = run_scenario(
                db,
                args.coll,
                scenario_name,
                index_specs,
                workload,
            )

            all_rows.extend(rows)
            all_summaries.append(summary)

        # Save benchmark outputs.
        results_dir = Path("results")
        results_dir.mkdir(parents=True, exist_ok=True)

        detail_path = results_dir / "benchmark_details.csv"
        summary_path = results_dir / "benchmark_summary.csv"

        with detail_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=all_rows[0].keys())
            writer.writeheader()
            writer.writerows(all_rows)

        with summary_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file, fieldnames=all_summaries[0].keys()
            )
            writer.writeheader()
            writer.writerows(all_summaries)

        print("\n=== Benchmark Summary ===")
        for item in all_summaries:
            print(item)

        print(f"\nSaved detailed results: {detail_path}")
        print(f"Saved summary results: {summary_path}")

    finally:
        # Leave the target collection without additional indexes.
        if args.db == "indexlab_practice" and args.coll == "practice_orders":
            clear_extra_indexes(collection)

        client.close()


if __name__ == "__main__":
    main()
