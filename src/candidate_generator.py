"""Generate deduplicated, prefix-pruned ESR compound index candidates."""
from pymongo import MongoClient
from src.profiler_reader import read_profiled_queries
from src.query_analyser import analyse_queries

IndexKey = tuple[tuple[str, int], ...]


def build_esr_keys(pattern: dict) -> IndexKey | None:
    """Order index keys as Equality -> Sort (keep direction) -> Range."""
    keys: list[tuple[str, int]] = []
    seen: set[str] = set()

    for field in pattern["eq_fields"]:
        if field not in seen:
            keys.append((field, 1))
            seen.add(field)
    for field, direction in pattern["sort_fields"]:
        if field not in seen:
            keys.append((field, direction))
            seen.add(field)
    for field in pattern["range_fields"]:
        if field not in seen:
            keys.append((field, 1))
            seen.add(field)

    if not keys or keys in ([("_id", 1)], [("_id", -1)]):
        return None
    return tuple(keys)


def generate_candidates(
    patterns: list[dict],
) -> tuple[list[IndexKey], list[IndexKey], list[IndexKey]]:
    """Return (raw_candidates, deduplicated_candidates, prefix_pruned_candidates)."""
    raw: list[IndexKey] = []
    for p in patterns:
        cand = build_esr_keys(p)
        if cand is not None:
            raw.append(cand)

    dedup: list[IndexKey] = list(dict.fromkeys(raw))

    pruned: list[IndexKey] = []
    for cand in sorted(dedup, key=len, reverse=True):
        is_prefix = any(
            len(kept) > len(cand) and kept[: len(cand)] == cand for kept in pruned
        )
        if not is_prefix:
            pruned.append(cand)
    pruned.sort()
    return raw, dedup, pruned


if __name__ == "__main__":
    from config import COLLECTION_NAME, DATABASE_NAME, MONGODB_URI

    client = MongoClient(MONGODB_URI)
    db = client[DATABASE_NAME]
    patterns = analyse_queries(read_profiled_queries(db, COLLECTION_NAME))
    raw, dedup, pruned = generate_candidates(patterns)
    print(f"Raw ESR candidates: {len(raw)}")
    for c in raw:
        print("  ", list(c))
    print(f"\nAfter deduplication: {len(dedup)}")
    print(f"After prefix pruning: {len(pruned)}")
    for c in pruned:
        print("  ", list(c))
