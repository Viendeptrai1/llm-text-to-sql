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
from .evaluation import TIMEOUT, parse_timeout, score, summarize


def read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def evaluate_file(
    pred_path: Path, timeout: float | None | Literal["run"] = "run", workers: int = 8
) -> dict:
    """Gold SQL and database paths come from the dataset, not from the predictions file.

    The denominator is every example the run was asked to cover (the split,
    cut by --limit). An example without a prediction counts as wrong, so a
    half-finished or partly failed run can never look better than it is.

    Omitted timeout inherits run metadata (legacy runs default to 30 seconds);
    explicit None disables the SQL time limit without changing run_config.json.
    timeout_rate is the fraction of covered examples whose prediction timed out,
    or None (not applicable) when SQL deadlines are disabled.
    """
    run = json.loads((pred_path.parent / "run_config.json").read_text(encoding="utf-8"))
    timeout = parse_timeout(
        run.get("sql_timeout_s", run.get("timeout", TIMEOUT)) if timeout == "run" else timeout
    )
    examples = select_examples(run)
    preds = {p["id"]: p["sql"] for p in read_jsonl(pred_path)}

    with ThreadPoolExecutor(workers) as pool:
        scores = list(
            tqdm(
                pool.map(lambda ex: score(ex, preds.get(ex.id, ""), timeout), examples),
                total=len(examples),
                desc="evaluate",
            )
        )

    metrics = summarize(examples, scores)
    metrics["missing_predictions"] = sum(ex.id not in preds for ex in examples)
    metrics["sql_timeout_s"] = timeout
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


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("predictions", type=Path)
    ap.add_argument(
        "--timeout", type=parse_timeout, default=argparse.SUPPRESS, metavar="SECONDS|none",
        help="positive seconds per SQL execution, or none; omitted: inherit run policy "
        "(30 seconds for historical runs without metadata)",
    )
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    print_metrics(evaluate_file(args.predictions, getattr(args, "timeout", "run"), args.workers))


if __name__ == "__main__":
    main()
