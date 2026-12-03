"""Re-score the reported dev runs under the report's SQL limits: 300 s for model SQL, none for gold.

    uv run python scripts/rescore_timeouts.py              # every reported ViBIRD dev run
    uv run python scripts/rescore_timeouts.py <run dir> ...

No model is called and the feedback loop is not replayed (its 30 s limit stays part of
the trace). Only rows that hit the old 30 s limit (model SQL timed out, or the gold SQL
failed) are executed again; every other row finished and would score the same. Rewrites
results.jsonl and metrics.json, and for exec_feedback runs attempts.jsonl and
analysis.json; the old policy and EX are kept under "rescored". Runs one at a time with
a shared cache, so SQL repeated across runs executes once.
"""

from __future__ import annotations

import argparse
import sys
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vitext2sql import evaluation  # noqa: E402
from vitext2sql.analyze import analyze  # noqa: E402
from vitext2sql.evaluate import evaluate_file  # noqa: E402

PRED_TIMEOUT = 300.0
# Not reported, or kept under their own policy: the gold oracle check, Huy's SFT
# selection runs and the dropped QLoRA adapter.
SKIP = ("none/gold", "zero_shot-sft-bf16-", "sft1022")


def reported_runs() -> list[Path]:
    runs = sorted(ROOT.glob("outputs/vibird-dev-*/*/*/predictions.jsonl"))
    return [p.parent for p in runs if not any(s in str(p) for s in SKIP)]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("runs", nargs="*", type=Path)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    # Same database, SQL and limit give the same result: run repeated slow SQL once.
    evaluation.execute = cache(evaluation.execute)
    for run in [path.resolve() for path in args.runs] or reported_runs():
        pred = run / "predictions.jsonl"
        common = {"workers": args.workers, "gold_timeout": None, "reuse_finished": True}
        metrics = evaluate_file(pred, PRED_TIMEOUT, **common)
        before = metrics["rescored"]["from_ex"]
        line = f"{run.relative_to(ROOT)}: EX {before:.2f} -> {metrics['ex']:.2f}"
        if (run / "attempts.jsonl").is_file() and (run / "analysis.json").is_file():
            first = analyze(pred, PRED_TIMEOUT, **common)["grid"][0]["ex"]
            line += f"  (first attempt {first:.2f})"
        print(line, flush=True)


if __name__ == "__main__":
    main()
