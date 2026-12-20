"""Parse system.profile find queries and group them into ESR patterns."""
from pymongo import MongoClient
from src.profiler_reader import read_profiled_queries

RANGE_OPS = {"$gt", "$gte", "$lt", "$lte", "$ne", "$nin", "$regex", "$exists"}
EQ_OPS = {"$eq", "$in"}  # $in is treated as equality per MongoDB ESR convention.


def _extract_filter_fields(flt: dict, eq_fields: set, range_fields: set) -> None:
    if not isinstance(flt, dict):
        return
    for key, val in flt.items():
        if key == "$and" and isinstance(val, list):
            for sub in val:
                _extract_filter_fields(sub, eq_fields, range_fields)
            continue
        if key.startswith("$"):
            continue  # Skip top-level $or/$nor/$expr for single-branch ESR.
        if isinstance(val, dict):
            op_keys = {k for k in val.keys() if k.startswith("$")}
            if op_keys & RANGE_OPS:
                range_fields.add(key)
            elif op_keys & EQ_OPS:
                eq_fields.add(key)
            else:
                range_fields.add(key)
        else:
            eq_fields.add(key)


def analyse_queries(profile_docs: list[dict]) -> list[dict]:
    """Group profiled queries into unique (E, S, R) signatures with frequencies."""
    grouped: dict[tuple, dict] = {}
    for doc in profile_docs:
        cmd = doc.get("command", {})
        flt = cmd.get("filter") or {}
        sort_doc = cmd.get("sort") or {}
        raw_limit = cmd.get("limit", 0)
        limit = raw_limit if isinstance(raw_limit, int) and raw_limit > 0 else 0

        eq_fields: set[str] = set()
        range_fields: set[str] = set()
        _extract_filter_fields(flt, eq_fields, range_fields)

        sort_pairs = [
            (field, 1 if direction >= 0 else -1)
            for field, direction in sort_doc.items()
            if isinstance(direction, (int, float))
        ]
        # Avoid duplicate fields inside one compound index: E > S > R.
        sort_pairs = [(f, d) for f, d in sort_pairs if f not in eq_fields]
        sort_field_names = {f for f, _ in sort_pairs}
        range_fields -= eq_fields
        range_fields -= sort_field_names

        sig = (
            tuple(sorted(eq_fields)),
            tuple(sort_pairs),
            tuple(sorted(range_fields)),
        )
        if sig == ((), (), ()):
            continue

        if sig not in grouped:
            grouped[sig] = {
                "eq_fields": sig[0],
                "sort_fields": sig[1],
                "range_fields": sig[2],
                "freq": 0,
                "sample_filter": flt,
                "sample_sort": sort_doc,
                "sample_limit": limit,
            }
        grouped[sig]["freq"] += 1

    patterns = sorted(grouped.values(), key=lambda p: (-p["freq"], p["eq_fields"]))
    for idx, p in enumerate(patterns, start=1):
        p["pattern_id"] = idx
    return patterns


if __name__ == "__main__":
    from config import COLLECTION_NAME, DATABASE_NAME, MONGODB_URI

    client = MongoClient(MONGODB_URI)
    db = client[DATABASE_NAME]
    docs = read_profiled_queries(db, COLLECTION_NAME)
    patterns = analyse_queries(docs)
    print(f"Total profiled queries: {len(docs)} -> Unique patterns: {len(patterns)}\n")
    for p in patterns:
        print(
            f"[P{p['pattern_id']}] freq={p['freq']:>3} | "
            f"E={list(p['eq_fields'])} | S={list(p['sort_fields'])} | "
            f"R={list(p['range_fields'])}"
        )
