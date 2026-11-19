"""Execution feedback against its controls: the information ladder.

    uv run python scripts/report_controls.py

For each model and set, per-example correctness of five levels:

    L0  zero-shot                         (separate zero_shot run)
    L1  self-review on every query        (exec_feedback-always-review-r2: no execution used)
    L2  self-review on failing queries    (derived from the L1 run: execution picks which
                                           queries are reviewed, the model is told nothing)
    L3  "something is wrong" signal       (exec_feedback-empty-signal-r2)
    L4  full execution feedback, v2       (exec_feedback-empty-hints-schema-rows0-r2; on tune
                                           the same-session rerun, tagged -rerun)

All levels allow 2 repair rounds. Writes outputs/controls/report.json and prints
EX, calls per example and exact McNemar tests (each level vs L0, and L1-L3 vs L4).
No model is called and no SQL is run: everything comes from saved results and
attempts, so it works without the BIRD train databases.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from vitext2sql.analyze import derive, mcnemar, wilson
from vitext2sql.data import ROOT, select_examples
from vitext2sql.evaluate import read_jsonl

MODELS = ("qwen2.5-coder-7b", "gemma-4-e4b")
SETS = (  # (dataset, split, subset)
    ("vispider", "train", "tune"),
    ("vibird", "train", "tune"),
    ("vispider", "dev", None),
    ("vispider", "test", None),
    ("vibird", "dev", None),
)
LEVELS = ("L0", "L1", "L2", "L3", "L4")
OUT = ROOT / "outputs" / "controls" / "report.json"


def run_dir(dataset, split, subset, model, method):
    name = f"{dataset}-{split}{'.' + subset if subset else ''}-vi"
    return ROOT / "outputs" / name / model / method


def final_correct(d: Path) -> dict[str, bool]:
    return {r["id"]: r["correct"] for r in read_jsonl(d / "results.jsonl")}


def calls(d: Path, ids: set[str]) -> float:
    preds = [p for p in read_jsonl(d / "predictions.jsonl") if p["id"] in ids]
    return sum(p.get("llm_calls", 1) for p in preds) / len(ids)


def derived_review_on_failures(d: Path, ids: set[str]) -> tuple[dict[str, bool], float]:
    """L2: the self-review run, cut where an `empty` trigger would have stopped."""
    attempts = defaultdict(dict)
    for a in read_jsonl(d / "attempts.jsonl"):
        attempts[a["id"]][a["attempt"]] = a["correct"]
    correct, n_calls = {}, 0
    for p in read_jsonl(d / "predictions.jsonl"):
        if p["id"] in ids:
            v = derive(p, "empty", 2, "none")
            correct[p["id"]] = attempts[p["id"]][v["chosen"]]
            n_calls += v["n_calls"]
    return correct, n_calls / len(ids)


def compare(a: dict, b: dict, ids: set[str]) -> dict:
    """b vs a on the same examples: how many only b gets right, only a, and the p-value."""
    only_b = sum(b.get(i, False) and not a.get(i, False) for i in ids)
    only_a = sum(a.get(i, False) and not b.get(i, False) for i in ids)
    return {"only_b": only_b, "only_a": only_a, "p": round(mcnemar(only_b, only_a), 4)}


def label(r: dict) -> str:
    subset = f".{r['subset']}" if r["subset"] else ""
    return f"{r['model'][:6]} {r['dataset']} {r['split']}{subset}"


def main() -> None:
    rows = []
    for model in MODELS:
        for dataset, split, subset in SETS:
            ids = {
                e.id
                for e in select_examples(
                    {"dataset": dataset, "split": split, "subset": subset, "lang": "vi"}
                )
            }
            full = "exec_feedback-empty-hints-schema-rows0-r2" + ("-rerun" if subset else "")
            dirs = {
                "L0": run_dir(dataset, split, subset, model, "zero_shot"),
                "L1": run_dir(dataset, split, subset, model, "exec_feedback-always-review-r2"),
                "L3": run_dir(dataset, split, subset, model, "exec_feedback-empty-signal-r2"),
                "L4": run_dir(dataset, split, subset, model, full),
            }
            correct = {lv: final_correct(d) for lv, d in dirs.items()}
            cost = {lv: calls(d, ids) for lv, d in dirs.items()}
            correct["L2"], cost["L2"] = derived_review_on_failures(dirs["L1"], ids)
            n = len(ids)
            row = {"model": model, "dataset": dataset, "split": split, "subset": subset, "n": n}
            for lv in LEVELS:
                k = sum(correct[lv].get(i, False) for i in ids)  # missing = wrong
                row[lv] = {
                    "ex": round(100 * k / n, 2),
                    "ci95": wilson(k, n),
                    "calls_per_example": round(cost[lv], 3),
                }
            row["vs_L0"] = {lv: compare(correct["L0"], correct[lv], ids) for lv in LEVELS[1:]}
            row["vs_L4"] = {lv: compare(correct[lv], correct["L4"], ids) for lv in LEVELS[1:4]}
            rows.append(row)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")

    print("EX (%) and calls/example; p: McNemar vs zero-shot (L0)")
    for r in rows:
        where = label(r)
        cells = [f"L0 {r['L0']['ex']:.2f}"]
        for lv in LEVELS[1:]:
            c = r["vs_L0"][lv]
            cells.append(
                f"{lv} {r[lv]['ex']:.2f} ({r[lv]['calls_per_example']:.2f}c, "
                f"+{c['only_b']}/-{c['only_a']} p={c['p']:.3f})"
            )
        print(f"{where:<32}" + "  ".join(cells))
    print("\nL4 vs each control (only L4 right / only control right, p)")
    for r in rows:
        where = label(r)
        cells = [
            f"vs {lv}: {c['only_b']}/{c['only_a']} p={c['p']:.3f}" for lv, c in r["vs_L4"].items()
        ]
        print(f"{where:<32}" + "  ".join(cells))
    print(f"\nwrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
