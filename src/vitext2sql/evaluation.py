"""Execution Accuracy (EX), plus Soft F1 as a secondary metric.

A prediction is correct when it executes and returns the same *set* of rows as
the gold query. This is the official BIRD definition: row order and duplicate
rows are ignored, while column order matters.

Soft F1 is the partial-credit metric of BIRD Mini-Dev (bird-bench/mini_dev,
evaluation/evaluation_f1.py), reimplemented exactly: duplicate rows dropped,
the i-th predicted row compared with the i-th gold row in the order SQLite
returns them, values matched within a row regardless of column order.
"""

from __future__ import annotations

import math
from collections import defaultdict
from functools import cache
from pathlib import Path
from typing import Literal

from .data import Example
from .executor import ExecResult, execute

TIMEOUT = 30.0  # Historical default; SFT evaluation explicitly passes None.


def parse_timeout(value: str | float | None) -> float | None:
    """Parse an explicit unlimited SQL policy or a positive finite budget."""
    if value is None or isinstance(value, str) and value.strip().lower() == "none":
        return None
    seconds = float(value)
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("SQL timeout must be positive finite seconds or 'none'")
    return seconds


@cache
def _gold(db_path: Path, sql: str, timeout: float | None) -> ExecResult:
    return execute(db_path, sql, timeout=timeout)


def results_match(pred: ExecResult, gold: ExecResult) -> bool:
    return pred.ok and gold.ok and set(pred.rows) == set(gold.rows)


def finished(row: dict) -> bool:
    """A stored score that no longer SQL limit can change: both queries ran to the end.

    A query that completes under a short limit returns the same rows under a longer
    one, so re-scoring a run with longer limits only has to redo the other rows.
    Old rows that kept only "correct" cannot show a timeout, so they are redone too.
    """
    if "pred_error" not in row or "gold_error" not in row:
        return False
    return row["pred_error"] != "timeout" and not row["gold_error"]


def rescore_origin(stored: dict, **counts: int) -> dict:
    """The policy (and EX) a re-scored file started from, kept through later re-scorings."""
    if "rescored" in stored:
        return stored["rescored"] | counts
    old = stored.get("sql_timeout_s", TIMEOUT)
    origin = {"from_sql_timeout_s": old, "from_gold_timeout_s": stored.get("gold_timeout_s", old)}
    return origin | ({"from_ex": stored["ex"]} if "ex" in stored else {}) | counts


def require_longer(stored: dict, timeout: float | None, gold_timeout: float | None) -> None:
    """Refuse to reuse stored scores unless both new limits are at least the stored ones.

    stored holds the old policy: sql_timeout_s, and gold_timeout_s when it differed.
    """
    old_pred = stored.get("sql_timeout_s", TIMEOUT)
    old_gold = stored.get("gold_timeout_s", old_pred)
    for what, old, new in (("prediction", old_pred, timeout), ("gold", old_gold, gold_timeout)):
        if new is not None and (old is None or new < old):
            raise ValueError(f"{what} SQL limit {new} is shorter than the stored {old}")


def _row_match(pred_row: tuple, gold_row: tuple) -> tuple[float, float, float]:
    """Mini-Dev calculate_row_match: (matched, pred-only, gold-only) / gold columns."""
    n = len(gold_row)
    matched = sum(v in gold_row for v in pred_row)
    return matched / n, (len(pred_row) - matched) / n, sum(v not in pred_row for v in gold_row) / n


def soft_f1(pred_rows: list[tuple] | None, gold_rows: list[tuple] | None) -> float:
    """Mini-Dev calculate_f1_score for one example (0 to 1)."""
    if not pred_rows and not gold_rows:
        return 1.0
    pred = list(dict.fromkeys(pred_rows or []))
    gold = list(dict.fromkeys(gold_rows or []))
    tp = fp = fn = 0.0
    for i, gold_row in enumerate(gold):
        if i >= len(pred):
            fn += 1
            continue
        m, p, g = _row_match(pred[i], gold_row)
        tp, fp, fn = tp + m, fp + p, fn + g
    fp += max(0, len(pred) - len(gold))
    precision = tp / (tp + fp) if tp + fp > 0 else 0
    recall = tp / (tp + fn) if tp + fn > 0 else 0
    return 2 * precision * recall / (precision + recall) if precision + recall > 0 else 0.0


def score(
    example: Example,
    pred_sql: str,
    timeout: float | None = TIMEOUT,
    *,
    gold_timeout: float | None | Literal["prediction"] = "prediction",
) -> dict:
    """Score a prediction; an explicit gold_timeout changes only reference execution.

    The default retains historical same-budget scoring. Offline oracle recovery
    can compute slow gold SQL without a deadline while keeping predictions bounded.
    """
    reference_timeout = timeout if gold_timeout == "prediction" else parse_timeout(gold_timeout)
    gold = _gold(example.db_path, example.gold_sql, reference_timeout)
    if not pred_sql.strip():
        pred = ExecResult(ok=False, error="empty prediction")
    else:
        pred = execute(example.db_path, pred_sql, timeout=timeout)
    return {
        "id": example.id,
        "correct": results_match(pred, gold),
        # A query that fails or times out scores 0, as in Mini-Dev.
        "soft_f1": round(soft_f1(pred.rows, gold.rows), 6) if pred.ok and gold.ok else 0.0,
        "pred_executable": pred.ok,
        "pred_error": pred.error,
        "gold_error": gold.error,  # non-null means the item cannot be scored fairly
        "pred_elapsed_s": pred.elapsed if pred_sql.strip() else None,
        "gold_elapsed_s": gold.elapsed,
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
        # Mean per-example Soft F1 x 100 (absent from results scored before it existed).
        **(
            {"soft_f1": round(100 * sum(s["soft_f1"] for s in scores) / n, 2)}
            if n and all("soft_f1" in s for s in scores)
            else {}
        ),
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
