"""End-to-end CLI runner for the MongoDB workload-aware index recommender."""
import argparse
import json
import platform
import time
from pathlib import Path
import pandas as pd
import pymongo
from pymongo import MongoClient

from src.candidate_generator import generate_candidates
from src.profiler_reader import disable_profiler, read_profiled_queries
from src.query_analyser import analyse_queries
from src.selector import select_indexes


def main() -> None:
    from config import COLLECTION_NAME, DATABASE_NAME, MONGODB_URI

    parser = argparse.ArgumentParser(description="MongoDB ESR Index Recommender")
    parser.add_argument("--uri", default=MONGODB_URI)
    parser.add_argument("--db", default=DATABASE_NAME)
    parser.add_argument("--coll", default=COLLECTION_NAME)
    parser.add_argument("--budget", type=int, default=5)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--beta", type=float, default=0.5)
    parser.add_argument("--write-sample", type=int, default=500)
    parser.add_argument("--keep-indexes", action="store_true")
    parser.add_argument("--out-dir", default="results")
    args = parser.parse_args()

    client = MongoClient(args.uri)
    db = client[args.db]
    coll = db[args.coll]

    if coll.estimated_document_count() == 0:
        raise ValueError(f"Collection {args.db}.{args.coll} is empty. Load data first.")

    mongo_ver = db.command("buildInfo").get("version", "unknown")
    print("=== Environment ===")
    print(f"OS: {platform.platform()} | Python: {platform.python_version()}")
    print(f"MongoDB: {mongo_ver} | pymongo: {pymongo.__version__} | pandas: {pd.__version__}")
    print(f"Target: {args.db}.{args.coll} (~{coll.estimated_document_count():,} docs)")
    print(f"Settings: K={args.budget}, alpha={args.alpha}, beta={args.beta}, write_sample={args.write_sample}\n")

    t_total_start = time.perf_counter()
    profile_docs = read_profiled_queries(db, args.coll)
    disable_profiler(db)

    if not profile_docs:
        raise ValueError(
            "No profiled find queries found in system.profile. "
            "Enable profiler level 2 and run the workload first."
        )

    patterns = analyse_queries(profile_docs)
    raw, dedup, pruned = generate_candidates(patterns)
    print(f"Profiled queries: {len(profile_docs)} | Unique patterns: {len(patterns)}")
    print(f"Candidates: raw={len(raw)} -> dedup={len(dedup)} -> prefix-pruned={len(pruned)}\n")

    selected, history_rows, _ = select_indexes(
        db=db,
        coll_name=args.coll,
        patterns=patterns,
        candidates=pruned,
        budget=args.budget,
        alpha=args.alpha,
        beta=args.beta,
        write_sample=args.write_sample,
        keep_indexes=args.keep_indexes,
    )
    total_runtime_s = time.perf_counter() - t_total_start

    df = pd.DataFrame(history_rows)
    if not df.empty:
        pd.set_option("display.max_colwidth", None)
        pd.set_option("display.width", 160)
        r1 = df[df["round"] == 1][
            ["keys", "benefit_docs", "benefit_pct", "size_mb", "write_overhead_pct", "score"]
        ].sort_values("score", ascending=False)
        print("=== Round 1 Candidate Scores ===")
        print(r1.to_string(index=False))
        print()

    print(f"=== Selected Index Set (K={args.budget}) ===")
    for i, item in enumerate(selected, start=1):
        print(
            f"{i}. {item['keys']} | saved={item['benefit_docs']:,} docs "
            f"({item['benefit_pct']}%) | size={item['size_mb']} MB | "
            f"write_ovh={item['write_overhead_pct']}% | score={item['score']}"
        )
    print(f"\nTotal recommender runtime: {total_runtime_s:.3f} s")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"scoring_log_k{args.budget}.csv"
    json_path = out_dir / f"recommended_k{args.budget}.json"
    df.to_csv(csv_path, index=False)
    payload = {
        "mongodb_version": mongo_ver,
        "python_version": platform.python_version(),
        "database": args.db,
        "collection": args.coll,
        "doc_count": coll.estimated_document_count(),
        "budget_k": args.budget,
        "alpha": args.alpha,
        "beta": args.beta,
        "write_sample": args.write_sample,
        "runtime_seconds": round(total_runtime_s, 4),
        "selected_indexes": [
            {
                "round": s["round"],
                "keys": s["keys"],
                "index_name": s["index_name"],
                "benefit_docs": s["benefit_docs"],
                "benefit_pct": s["benefit_pct"],
                "size_mb": s["size_mb"],
                "write_overhead_pct": s["write_overhead_pct"],
                "score": s["score"],
            }
            for s in selected
        ],
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved: {csv_path} and {json_path}")


if __name__ == "__main__":
    main()
