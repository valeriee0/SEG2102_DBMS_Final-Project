
"""Shared deterministic MongoDB query workload for S1-S4."""

import random
from datetime import datetime, timedelta, timezone

from pymongo import DESCENDING

STATUSES = ["paid", "pending", "cancelled", "shipped"]
CATEGORIES = ["electronics", "clothing", "home", "beauty", "sports", "books"]
COUNTRIES = ["Malaysia", "Indonesia", "Singapore", "Thailand", "Vietnam"]

START_DT = datetime(2024, 1, 1, tzinfo=timezone.utc)
MAX_D0_DAYS = 1053


def get_query_workload(seed: int = 42, repetitions: int = 10) -> list[dict]:
    """
    Return deterministic query parameters for eight query patterns.

    Each repetition contains one instance of every query pattern.
    The same returned workload must be reused across S1-S4.
    """
    rng = random.Random(seed)
    workload = []

    for rep in range(repetitions):
        cust = f"CUST{rng.randint(1, 20_000):06d}"
        st = rng.choice(STATUSES)
        cat = rng.choice(CATEGORIES)
        ctry = rng.choice(COUNTRIES)

        lo = round(rng.uniform(5.0, 4000.0), 2)
        hi = round(min(5000.0, lo + rng.uniform(250.0, 1000.0)), 2)

        d0 = START_DT + timedelta(days=rng.randint(0, MAX_D0_DAYS))
        d1 = d0 + timedelta(days=30)

        queries = [
            {
                "query_id": 1,
                "filter": {"customer_id": cust},
                "sort": {},
                "limit": 0,
            },
            {
                "query_id": 2,
                "filter": {"status": st},
                "sort": {"created_at": DESCENDING},
                "limit": 20,
            },
            {
                "query_id": 3,
                "filter": {
                    "status": st,
                    "price": {"$gte": lo, "$lte": hi},
                },
                "sort": {},
                "limit": 0,
            },
            {
                "query_id": 4,
                "filter": {"status": st, "category": cat},
                "sort": {"created_at": DESCENDING},
                "limit": 0,
            },
            {
                "query_id": 5,
                "filter": {"customer_id": cust},
                "sort": {"created_at": DESCENDING},
                "limit": 0,
            },
            {
                "query_id": 6,
                "filter": {
                    "created_at": {"$gte": d0, "$lte": d1},
                },
                "sort": {},
                "limit": 0,
            },
            {
                "query_id": 7,
                "filter": {"country": ctry, "status": st},
                "sort": {},
                "limit": 0,
            },
            {
                "query_id": 8,
                "filter": {
                    "category": cat,
                    "price": {"$gte": lo, "$lte": hi},
                },
                "sort": {},
                "limit": 0,
            },
        ]

        for query in queries:
            query["repetition"] = rep + 1
            workload.append(query)

    return workload
