"""Score a predictions.jsonl file and write results.jsonl + metrics.json next to it.

uv run vits-eval outputs/vibird-dev-vi/qwen2.5-coder-7b/zero_shot/predictions.jsonl
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tqdm import tqdm

from .data import load_examples
from .evaluation import TIMEOUT, score, summarize


def read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def evaluate_file(pred_path: Path, timeout: float = TIMEOUT, workers: int = 8) -> dict:
    """Gold SQL and database paths come from the dataset, not from the predictions file.

    The denominator is every example the run was asked to cover (the split,
    cut by --limit). An example without a prediction counts as wrong, so a
    half-finished or partly failed run can never look better than it is.
    """
    run = json.loads((pred_path.parent / "run_config.json").read_text(encoding="utf-8"))
    examples = load_examples(run["dataset"], run["split"], run["lang"])
    if run.get("limit"):
        examples = examples[: run["limit"]]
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
    with open(pred_path.parent / "results.jsonl", "w", encoding="utf-8") as f:
        for s in scores:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    (pred_path.parent / "metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return metrics


def print_metrics(m: dict) -> None:
    print(f"\nEX = {m['ex']:.2f}%  (n={m['n']}, executable={m['executable']:.2f}%)")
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
    ap.add_argument("--timeout", type=float, default=TIMEOUT)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    print_metrics(evaluate_file(args.predictions, args.timeout, args.workers))


if __name__ == "__main__":
    main()
