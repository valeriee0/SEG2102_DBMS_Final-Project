"""Run the 200k explain() practice test and build a 100k profiled practice orders workload."""
import argparse
import random
from datetime import datetime, timedelta, timezone
from pymongo import ASCENDING, DESCENDING, MongoClient
from src.profiler_reader import read_profiled_queries, setup_profiler

STATUSES = ["paid", "pending", "cancelled", "shipped"]
CATEGORIES = ["electronics", "clothing", "home", "beauty", "sports", "books"]
COUNTRIES = ["Malaysia", "Indonesia", "Singapore", "Thailand", "Vietnam"]
PAYMENTS = ["card", "bank_transfer", "e_wallet", "cash"]

PRACTICE_START_DT = datetime(2024, 1, 1, tzinfo=timezone.utc)
MAX_OFFSET_SECONDS = 93_657_599  # 2024-01-01 00:00:00 to 2026-12-19 23:59:59 UTC
MAX_D0_DAYS = 1053  # Keeps d0 + 30 days <= 2026-12-19 UTC


def _assert_safe_practice_target(
    db_name: str,
    coll_name: str,
    protected_db: str,
    protected_coll: str,
) -> None:
    """Block any operation targeting the protected experiment database/collection."""
    if db_name == protected_db:
        raise ValueError(
            f"Safety guard triggered: refusing to touch protected database "
            f"'{protected_db}' (experiment collection: {protected_db}.{protected_coll}). "
            f"Target a separate practice database such as 'indexlab_practice'."
        )
    if not db_name or not coll_name:
        raise ValueError("Practice database and collection names must be non-empty.")


def extract_stages(plan: dict) -> list[str]:
    stages = []
    if not isinstance(plan, dict):
        return stages
    if "stage" in plan:
        stages.append(plan["stage"])
    if "queryPlan" in plan:
        stages.extend(extract_stages(plan["queryPlan"]))
    if "inputStage" in plan:
        stages.extend(extract_stages(plan["inputStage"]))
    for sub in plan.get("inputStages", []):
        stages.extend(extract_stages(sub))
    return stages


def run_200k_practice(
    client: MongoClient,
    practice_db: str,
    test_coll: str,
    protected_db: str,
    protected_coll: str,
    reset: bool = False,
) -> None:
    _assert_safe_practice_target(practice_db, test_coll, protected_db, protected_coll)
    print(f"=== [1/2] 200k Practice Test ({practice_db}.{test_coll}) ===")
    db = client[practice_db]
    coll = db[test_coll]

    if reset:
        print(f"[RESET] Dropping practice collection: {practice_db}.{test_coll}")
        coll.drop()

    existing = coll.estimated_document_count()
    query_cmd = {"find": test_coll, "filter": {"customer_id": "CUST000042"}}

    if existing > 0:
        print(
            f"Skipping insert/drop (non-destructive mode): {practice_db}.{test_coll} "
            f"already has {existing:,} docs. Pass --reset to rebuild."
        )
        cur = db.command("explain", query_cmd, verbosity="executionStats")
        c_stats = cur["executionStats"]
        c_stages = extract_stages(cur["queryPlanner"]["winningPlan"])
        print(
            f"CURRENT plan -> stages={c_stages} | docsExamined={c_stats['totalDocsExamined']} "
            f"| nReturned={c_stats['nReturned']} | timeMs={c_stats['executionTimeMillis']}\n"
        )
        return

    coll.insert_one(
        {"order_id": "ORD00000000", "customer_id": "CUST000010", "status": "paid", "price": 99.5}
    )
    print("Smoke test read-back:", coll.find_one({"order_id": "ORD00000000"}))

    batch = []
    for i in range(1, 200_000):
        batch.append(
            {
                "order_id": f"ORD{i:08d}",
                "customer_id": f"CUST{i % 10_000:06d}",
                "status": STATUSES[i % 4],
                "price": round(5.0 + ((i * 7) % 4996), 2),
            }
        )
        if len(batch) == 20_000:
            coll.insert_many(batch)
            batch.clear()
    if batch:
        coll.insert_many(batch)

    print(f"Inserted total docs: {coll.estimated_document_count():,}")

    before = db.command("explain", query_cmd, verbosity="executionStats")
    b_stats = before["executionStats"]
    b_stages = extract_stages(before["queryPlanner"]["winningPlan"])
    print(
        f"BEFORE index -> stages={b_stages} | docsExamined={b_stats['totalDocsExamined']} "
        f"| nReturned={b_stats['nReturned']} | timeMs={b_stats['executionTimeMillis']}"
    )

    coll.create_index([("customer_id", ASCENDING)])
    after = db.command("explain", query_cmd, verbosity="executionStats")
    a_stats = after["executionStats"]
    a_stages = extract_stages(after["queryPlanner"]["winningPlan"])
    print(
        f"AFTER  index -> stages={a_stages} | docsExamined={a_stats['totalDocsExamined']} "
        f"| nReturned={a_stats['nReturned']} | timeMs={a_stats['executionTimeMillis']}\n"
    )


def build_sample_orders_and_profile(
    client: MongoClient,
    practice_db: str,
    practice_coll: str,
    protected_db: str,
    protected_coll: str,
    doc_count: int = 100_000,
    reset: bool = False,
) -> None:
    """Create an isolated practice orders collection and run 8 representative query templates."""
    _assert_safe_practice_target(practice_db, practice_coll, protected_db, protected_coll)
    print(
        f"=== [2/2] Practice orders ({practice_db}.{practice_coll}) & profiler logs ==="
    )
    rng = random.Random(42)
    db = client[practice_db]
    coll = db[practice_coll]

    if reset:
        db.command("profile", 0)
        print(f"[RESET] Dropping practice collection: {practice_db}.{practice_coll}")
        coll.drop()

    existing = coll.estimated_document_count()
    if existing > 0:
        captured = (
            read_profiled_queries(db, practice_coll)
            if "system.profile" in db.list_collection_names()
            else []
        )
        print(
            f"Skipping insert/drop and profiler reset (non-destructive mode): "
            f"{practice_db}.{practice_coll} already has {existing:,} docs "
            f"({len(captured)} profiled queries logged). Pass --reset to rebuild."
        )
        return

    batch = []
    for i in range(1, doc_count + 1):
        batch.append(
            {
                "order_id": f"ORD{i:08d}",
                "customer_id": f"CUST{rng.randint(1, 20_000):06d}",
                "status": rng.choice(STATUSES),
                "category": rng.choice(CATEGORIES),
                "country": rng.choice(COUNTRIES),
                "payment_method": rng.choice(PAYMENTS),
                "price": round(rng.uniform(5.0, 5000.0), 2),
                "quantity": rng.randint(1, 10),
                "created_at": PRACTICE_START_DT
                + timedelta(seconds=rng.randint(0, MAX_OFFSET_SECONDS)),
            }
        )
        if len(batch) == 20_000:
            coll.insert_many(batch)
            batch.clear()
    if batch:
        coll.insert_many(batch)

    if reset or "system.profile" not in db.list_collection_names():
        if reset and "system.profile" in db.list_collection_names():
            print(f"[RESET] Recreating profiler collection: {practice_db}.system.profile")
        status_info = setup_profiler(db, size_mb=100)
        print(f"Profiler enabled -> level={status_info.get('was')}, maxSize=100 MB")
    else:
        status_info = db.command("profile", 2)
        print(f"Profiler enabled (kept existing system.profile) -> previous level={status_info.get('was')}")

    # 8 representative templates x 10 runs = 80 logged find queries.
    for _ in range(10):
        cust = f"CUST{rng.randint(1, 20_000):06d}"
        st = rng.choice(STATUSES)
        cat = rng.choice(CATEGORIES)
        ctry = rng.choice(COUNTRIES)
        lo = round(rng.uniform(5.0, 4000.0), 2)
        hi = round(min(5000.0, lo + rng.uniform(250.0, 1000.0)), 2)
        d0 = PRACTICE_START_DT + timedelta(days=rng.randint(0, MAX_D0_DAYS))
        d1 = d0 + timedelta(days=30)

        list(coll.find({"customer_id": cust}))
        list(coll.find({"status": st}).sort("created_at", DESCENDING).limit(20))
        list(coll.find({"status": st, "price": {"$gte": lo, "$lte": hi}}))
        list(coll.find({"status": st, "category": cat}).sort("created_at", DESCENDING))
        list(coll.find({"customer_id": cust}).sort("created_at", DESCENDING))
        list(coll.find({"created_at": {"$gte": d0, "$lte": d1}}))
        list(coll.find({"country": ctry, "status": st}))
        list(coll.find({"category": cat, "price": {"$gte": lo, "$lte": hi}}))

    captured = read_profiled_queries(db, practice_coll)
    print(f"Captured {len(captured)} find queries in {practice_db}.system.profile.")


def main() -> None:
    from config import COLLECTION_NAME, DATABASE_NAME, MONGODB_URI

    parser = argparse.ArgumentParser(
        description="Safe, isolated practice setup (never touches the main experiment dataset)."
    )
    parser.add_argument("--uri", default=MONGODB_URI)
    parser.add_argument("--practice-db", default="indexlab_practice")
    parser.add_argument("--practice-coll", default="practice_orders")
    parser.add_argument("--orders-test-coll", default="orders_test")
    parser.add_argument("--doc-count", type=int, default=100_000)
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Explicit opt-in: drop and recreate the targeted practice collections and profiler log.",
    )
    args = parser.parse_args()

    if args.practice_coll == args.orders_test_coll:
        raise ValueError("--practice-coll and --orders-test-coll must be different names.")

    _assert_safe_practice_target(
        args.practice_db, args.practice_coll, DATABASE_NAME, COLLECTION_NAME
    )
    _assert_safe_practice_target(
        args.practice_db, args.orders_test_coll, DATABASE_NAME, COLLECTION_NAME
    )

    mode = "DESTRUCTIVE RESET (--reset)" if args.reset else "NON-DESTRUCTIVE (default)"
    print(f"Mode: {mode}")
    print(f"Protected experiment collection: {DATABASE_NAME}.{COLLECTION_NAME}")
    print(
        f"Practice targets: {args.practice_db}.{args.orders_test_coll}, "
        f"{args.practice_db}.{args.practice_coll}\n"
    )

    mongo_client = MongoClient(args.uri)
    run_200k_practice(
        mongo_client,
        practice_db=args.practice_db,
        test_coll=args.orders_test_coll,
        protected_db=DATABASE_NAME,
        protected_coll=COLLECTION_NAME,
        reset=args.reset,
    )
    build_sample_orders_and_profile(
        mongo_client,
        practice_db=args.practice_db,
        practice_coll=args.practice_coll,
        protected_db=DATABASE_NAME,
        protected_coll=COLLECTION_NAME,
        doc_count=args.doc_count,
        reset=args.reset,
    )


if __name__ == "__main__":
    main()
