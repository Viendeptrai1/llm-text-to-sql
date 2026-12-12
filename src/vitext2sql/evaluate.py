"""Score a predictions.jsonl file and write results.jsonl + metrics.json next to it.

uv run vits-eval outputs/vibird-dev-vi/qwen2.5-coder-7b/zero_shot/predictions.jsonl
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal

from tqdm import tqdm

from .data import select_examples
from .evaluation import (
    TIMEOUT,
    finished,
    parse_timeout,
    require_longer,
    rescore_origin,
    score,
    summarize,
)


def read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def evaluate_file(
    pred_path: Path,
    timeout: float | None | Literal["run"] = "run",
    workers: int = 8,
    *,
    gold_timeout: float | None | Literal["prediction"] = "prediction",
    reuse_finished: bool = False,
) -> dict:
    """Gold SQL and database paths come from the dataset, not from the predictions file.

    The denominator is every example the run was asked to cover (the split,
    cut by --limit). An example without a prediction counts as wrong, so a
    half-finished or partly failed run can never look better than it is.

    Omitted timeout inherits run metadata (legacy runs default to 30 seconds);
    explicit None disables the SQL time limit without changing run_config.json.
    gold_timeout, when given, sets the limit for the gold SQL alone.
    timeout_rate is the fraction of covered examples whose prediction timed out,
    or None (not applicable) when SQL deadlines are disabled.

    reuse_finished re-scores only the rows of the existing results.jsonl that hit
    a limit (prediction timeout or gold error) and keeps the rest, which gives the
    same scores as a full pass when both limits are at least the stored ones (checked)
    and predictions.jsonl has not changed since that file was written.
    """
    run = json.loads((pred_path.parent / "run_config.json").read_text(encoding="utf-8"))
    timeout = parse_timeout(
        run.get("sql_timeout_s", run.get("timeout", TIMEOUT)) if timeout == "run" else timeout
    )
    reference = timeout if gold_timeout == "prediction" else parse_timeout(gold_timeout)
    examples = select_examples(run)
    preds = {p["id"]: p["sql"] for p in read_jsonl(pred_path)}

    stored, before = {}, None
    if reuse_finished:
        before = json.loads((pred_path.parent / "metrics.json").read_text(encoding="utf-8"))
        require_longer(before, timeout, reference)
        rows = read_jsonl(pred_path.parent / "results.jsonl")
        stored = {r["id"]: r for r in rows if finished(r)}
    todo = [ex for ex in examples if ex.id not in stored]
    with ThreadPoolExecutor(workers) as pool:
        fresh = dict(
            zip(
                [ex.id for ex in todo],
                tqdm(
                    pool.map(
                        lambda ex: score(ex, preds.get(ex.id, ""), timeout, gold_timeout=reference),
                        todo,
                    ),
                    total=len(todo),
                    desc="evaluate",
                ),
                strict=True,
            )
        )
    scores = [stored[ex.id] if ex.id in stored else fresh[ex.id] for ex in examples]

    metrics = summarize(examples, scores)
    metrics["missing_predictions"] = sum(ex.id not in preds for ex in examples)
    metrics["sql_timeout_s"] = timeout
    if reference != timeout:
        metrics["gold_timeout_s"] = reference
    if before is not None:
        metrics["rescored"] = rescore_origin(before, examples_rescored=len(todo))
    metrics["timeout_rate"] = (
        None if timeout is None else metrics["timeouts"] / metrics["n"] if metrics["n"] else 0.0
    )
    with open(pred_path.parent / "results.jsonl", "w", encoding="utf-8") as f:
        for s in scores:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    (pred_path.parent / "metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return metrics


def print_metrics(m: dict) -> None:
    print(f"\nEX = {m['ex']:.2f}%  (n={m['n']}, executable={m['executable']:.2f}%)")
    if "soft_f1" in m:
        print(f"Soft F1 = {m['soft_f1']:.2f}  (BIRD Mini-Dev, secondary metric)")
    if "sql_timeout_s" in m:
        policy = "none (unlimited)" if m["sql_timeout_s"] is None else f"{m['sql_timeout_s']:g}s"
        print(f"SQL timeout: {policy}")
    if "timeout_rate" in m:
        rate = "N/A (disabled)" if m["timeout_rate"] is None else f"{m['timeout_rate']:.2%}"
        print(f"SQL timeout rate: {rate}")
    if m["timeouts"] or m["gold_errors"] or m.get("missing_predictions"):
        print(
            f"timeouts={m['timeouts']}  gold_errors={m['gold_errors']}  "
            f"missing_predictions={m.get('missing_predictions', 0)}"
        )
    for key, groups in m["breakdown"].items():
        print(f"\nby {key}:")
        for name, g in groups.items():
            print(f"  {name:<14} {g['ex']:6.2f}%  (n={g['n']})")


def add_rescore_args(ap: argparse.ArgumentParser) -> None:
    """--gold-timeout and --reuse-finished, shared by vits-eval and vits-analyze."""
    ap.add_argument(
        "--gold-timeout",
        type=parse_timeout,
        default=argparse.SUPPRESS,  # a string default would go through parse_timeout
        metavar="SECONDS|none",
        help="limit for the gold SQL alone; omitted: same as --timeout",
    )
    ap.add_argument(
        "--reuse-finished",
        action="store_true",
        help="keep stored scores whose two queries finished and re-score only those that hit "
        "a limit; needs limits at least as long as the stored ones",
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("predictions", type=Path)
    ap.add_argument(
        "--timeout",
        type=parse_timeout,
        default=argparse.SUPPRESS,
        metavar="SECONDS|none",
        help="positive seconds per SQL execution, or none; omitted: inherit run policy "
        "(30 seconds for historical runs without metadata)",
    )
    ap.add_argument("--workers", type=int, default=8)
    add_rescore_args(ap)
    args = ap.parse_args()
    print_metrics(
        evaluate_file(
            args.predictions,
            getattr(args, "timeout", "run"),
            args.workers,
            gold_timeout=getattr(args, "gold_timeout", "prediction"),
            reuse_finished=args.reuse_finished,
        )
    )


if __name__ == "__main__":
    main()
