"""Execution Accuracy (EX).

A prediction is correct when it executes and returns the same *set* of rows as
the gold query. This is the official BIRD definition; we apply it to ViSpider
too so that one metric is used across both benchmarks. Consequences worth
knowing: row order and duplicate rows are ignored, column order matters.
"""

from __future__ import annotations

from collections import defaultdict
from functools import cache
from pathlib import Path

from .data import Example
from .executor import ExecResult, execute

TIMEOUT = 30.0  # seconds per query, as in the BIRD evaluator


@cache
def _gold(db_path: Path, sql: str, timeout: float) -> ExecResult:
    return execute(db_path, sql, timeout=timeout)


def results_match(pred: ExecResult, gold: ExecResult) -> bool:
    return pred.ok and gold.ok and set(pred.rows) == set(gold.rows)


def score(example: Example, pred_sql: str, timeout: float = TIMEOUT) -> dict:
    gold = _gold(example.db_path, example.gold_sql, timeout)
    if not pred_sql.strip():
        pred = ExecResult(ok=False, error="empty prediction")
    else:
        pred = execute(example.db_path, pred_sql, timeout=timeout)
    return {
        "id": example.id,
        "correct": results_match(pred, gold),
        "pred_executable": pred.ok,
        "pred_error": pred.error,
        "gold_error": gold.error,  # non-null means the item cannot be scored fairly
    }


def summarize(examples: list[Example], scores: list[dict]) -> dict:
    """Overall EX plus breakdowns by every metadata field the dataset provides."""
    by_id = {s["id"]: s for s in scores}
    n = len(scores)

    def pct(items: list[dict], key: str) -> float:
        return round(100 * sum(i[key] for i in items) / len(items), 2) if items else 0.0

    out = {
        "n": n,
        "ex": pct(scores, "correct"),
        "executable": pct(scores, "pred_executable"),
        "timeouts": sum(s["pred_error"] == "timeout" for s in scores),
        "gold_errors": sum(s["gold_error"] is not None for s in scores),
        "breakdown": {},
    }
    for meta_key in ("difficulty", "sql_class", "translation_method"):
        groups = defaultdict(list)
        for ex in examples:
            if ex.id in by_id and meta_key in ex.meta:
                groups[ex.meta[meta_key]].append(by_id[ex.id])
        if groups:
            out["breakdown"][meta_key] = {
                k: {"n": len(v), "ex": pct(v, "correct")} for k, v in sorted(groups.items())
            }
    return out
