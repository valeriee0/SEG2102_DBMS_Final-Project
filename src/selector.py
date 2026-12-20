"""Greedy cost-benefit selector with budget K."""
import time
from src.profiler_reader import disable_profiler
from src.scorer import (
    make_temp_docs,
    measure_insert_ms,
    score_candidate,
    sum_weighted_docs,
)


def select_indexes(
    db,
    coll_name: str,
    patterns: list[dict],
    candidates: list[tuple],
    budget: int = 5,
    alpha: float = 0.05,
    beta: float = 0.5,
    write_sample: int = 500,
    keep_indexes: bool = False,
) -> tuple[list[dict], list[dict], float]:
    """Greedily pick up to `budget` indexes maximizing marginal cost-benefit score."""
    t_start = time.perf_counter()
    disable_profiler(db)

    coll = db[coll_name]
    remaining = list(candidates)
    temp_docs = make_temp_docs(write_sample)
    selected: list[dict] = []
    history_rows: list[dict] = []
    created_names: list[str] = []

    try:
        for rnd in range(1, budget + 1):
            if not remaining:
                break
            base_docs = sum_weighted_docs(db, coll_name, patterns)
            if base_docs <= 0:
                break
            base_write_ms = measure_insert_ms(coll, temp_docs)

            round_results = []
            for cand in remaining:
                res = score_candidate(
                    db=db,
                    coll=coll,
                    coll_name=coll_name,
                    keys=cand,
                    patterns=patterns,
                    base_docs=base_docs,
                    base_write_ms=base_write_ms,
                    temp_docs=temp_docs,
                    alpha=alpha,
                    beta=beta,
                )
                if res is not None:
                    res["round"] = rnd
                    res["chosen"] = False
                    round_results.append(res)

            if not round_results:
                break

            best = max(round_results, key=lambda r: r["score"])
            if best["score"] <= 0 or best["benefit_docs"] <= 0:
                history_rows.extend(round_results)
                break

            best["chosen"] = True
            history_rows.extend(round_results)

            winner_name = coll.create_index(best["keys"])
            created_names.append(winner_name)
            selected.append(best)
            remaining.remove(tuple(best["keys"]))
    finally:
        if not keep_indexes:
            for idx_name in created_names:
                try:
                    coll.drop_index(idx_name)
                except Exception:
                    pass

    elapsed_s = time.perf_counter() - t_start
    return selected, history_rows, elapsed_s
