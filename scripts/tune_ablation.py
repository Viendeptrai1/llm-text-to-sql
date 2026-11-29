"""Round-1 feedback ablation on the current tune subsets, from the saved attempts.

    uv run python scripts/tune_ablation.py

Round 1 ran on the ViBIRD tune subset before the noisy-gold exclusion (560
examples; now 551). This re-derives its grid (report tables 4.13 and 4.14) on
the current subsets from predictions.jsonl + attempts.jsonl of the two
`always-*-rows5-r4` runs per model and dataset. No model is called and no SQL
is run, so it works without the BIRD train databases.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from vitext2sql.analyze import variant_row
from vitext2sql.data import ROOT, select_examples
from vitext2sql.evaluate import read_jsonl

MODELS = ("qwen2.5-coder-7b", "gemma-4-e4b")
DATASETS = ("vispider", "vibird")


def load(run_dir: Path):
    run = json.loads((run_dir / "run_config.json").read_text(encoding="utf-8"))
    examples = select_examples(run)
    ids = {ex.id for ex in examples}
    preds = {p["id"]: p for p in read_jsonl(run_dir / "predictions.jsonl") if p["id"] in ids}
    correct = defaultdict(dict)
    for a in read_jsonl(run_dir / "attempts.jsonl"):
        correct[a["id"]][a["attempt"]] = a["correct"]
    return examples, preds, correct


def main() -> None:
    for model in MODELS:
        for ds in DATASETS:
            for hints in ("hints", "nohints"):
                run_dir = ROOT / "outputs" / f"{ds}-train.tune-vi" / model
                run_dir = run_dir / f"exec_feedback-always-{hints}-rows5-r4"
                examples, preds, correct = load(run_dir)
                print(f"\n{model} {ds} {hints} (n={len(examples)})")
                for trigger in ("error", "empty", "always"):
                    rows = [variant_row(examples, preds, correct, trigger, r) for r in range(5)]
                    r2 = rows[2]
                    print(
                        f"  {trigger:6} 2 rounds: EX {r2['ex_initial']} -> {r2['ex']} "
                        f"({r2['fixed']}/{r2['broken']}, p={r2['p_value']:.4f}, "
                        f"calls/ex {r2['calls_per_example']}); by rounds 0-4: "
                        + ", ".join(str(r["ex"]) for r in rows)
                    )


if __name__ == "__main__":
    main()
