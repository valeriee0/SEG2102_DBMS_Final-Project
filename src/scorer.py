"""Score candidate indexes using explain('executionStats'), size, and insert cost."""
import random
import time
from datetime import datetime, timedelta, timezone

STATUSES = ["paid", "pending", "cancelled", "shipped"]
CATEGORIES = ["electronics", "clothing", "home", "beauty", "sports", "books"]
COUNTRIES = ["Malaysia", "Indonesia", "Singapore", "Thailand", "Vietnam"]
PAYMENTS = ["card", "bank_transfer", "e_wallet", "cash"]


def run_explain_docs(db, coll_name: str, pattern: dict) -> tuple[int, int]:
    """Return (totalDocsExamined, nReturned) for a pattern's representative query."""
    cmd = {"find": coll_name, "filter": pattern["sample_filter"]}
    if pattern["sample_sort"]:
        cmd["sort"] = pattern["sample_sort"]
    if pattern["sample_limit"] > 0:
        cmd["limit"] = pattern["sample_limit"]
    exp = db.command("explain", cmd, verbosity="executionStats")
    stats = exp.get("executionStats", {})
    return stats.get("totalDocsExamined", 0), stats.get("nReturned", 0)


def sum_weighted_docs(db, coll_name: str, patterns: list[dict]) -> int:
    return sum(p["freq"] * run_explain_docs(db, coll_name, p)[0] for p in patterns)


def make_temp_docs(count: int, seed: int = 999) -> list[dict]:
    """Create deterministic synthetic docs matching the orders schema."""
    rng = random.Random(seed)
    base_dt = datetime(2024, 1, 1, tzinfo=timezone.utc)
    max_offset_seconds = 93_657_599  # 2024-01-01 00:00:00 to 2026-12-19 23:59:59 UTC
    docs = []
    for i in range(1, count + 1):
        docs.append(
            {
                "order_id": f"TMP{i:08d}",
                "customer_id": f"CUST{rng.randint(1, 20_000):06d}",
                "status": rng.choice(STATUSES),
                "category": rng.choice(CATEGORIES),
                "country": rng.choice(COUNTRIES),
                "payment_method": rng.choice(PAYMENTS),
                "price": round(rng.uniform(5.0, 5000.0), 2),
                "quantity": rng.randint(1, 10),
                "created_at": base_dt + timedelta(seconds=rng.randint(0, max_offset_seconds)),
            }
        )
    return docs


def measure_insert_ms(coll, template_docs: list[dict]) -> float:
    """Measure batch insert time (ms) and remove the temporary docs via _id."""
    if not template_docs:
        return 0.0
    batch = [dict(d) for d in template_docs]
    t0 = time.perf_counter()
    result = coll.insert_many(batch, ordered=False)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    coll.delete_many({"_id": {"$in": result.inserted_ids}})
    return elapsed_ms


def existing_index_keys(coll) -> set[tuple]:
    existing = set()
    for info in coll.index_information().values():
        existing.add(tuple((k, int(v)) for k, v in info["key"]))
    return existing


def score_candidate(
    db,
    coll,
    coll_name: str,
    keys: tuple,
    patterns: list[dict],
    base_docs: int,
    base_write_ms: float,
    temp_docs: list[dict],
    alpha: float = 0.05,
    beta: float = 0.5,
) -> dict | None:
    """Temporarily create one index, score its cost-benefit ratio, and drop it."""
    if keys in existing_index_keys(coll):
        return None

    idx_name = coll.create_index(list(keys))
    try:
        stats = db.command("collStats", coll_name)
        size_bytes = stats.get("indexSizes", {}).get(idx_name, 0)
        size_mb = size_bytes / (1024 * 1024)

        new_docs = sum_weighted_docs(db, coll_name, patterns)
        benefit = max(0, base_docs - new_docs)
        benefit_ratio = benefit / max(base_docs, 1)

        cand_write_ms = measure_insert_ms(coll, temp_docs)
        write_overhead_ratio = max(0.0, cand_write_ms - base_write_ms) / max(
            base_write_ms, 1.0
        )

        cost = 1.0 + alpha * size_mb + beta * write_overhead_ratio
        score = (benefit_ratio / cost) if benefit > 0 else 0.0

        return {
            "keys": list(keys),
            "index_name": idx_name,
            "base_docs": base_docs,
            "new_docs": new_docs,
            "benefit_docs": benefit,
            "benefit_pct": round(benefit_ratio * 100.0, 2),
            "size_bytes": int(size_bytes),
            "size_mb": round(size_mb, 3),
            "base_write_ms": round(base_write_ms, 2),
            "cand_write_ms": round(cand_write_ms, 2),
            "write_overhead_pct": round(write_overhead_ratio * 100.0, 2),
            "cost": round(cost, 4),
            "score": round(score, 6),
        }
    finally:
        coll.drop_index(idx_name)
