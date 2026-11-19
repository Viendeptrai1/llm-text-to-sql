"""Few-shot prompting against zero-shot and against execution feedback.

    uv run python scripts/report_fewshot.py

Phase A (tune only): the few-shot grid, and the setting the pre-registered rule
picks: highest mean EX over the four tune cells (2 models x 2 tune sets), ties to
fewer shots, then `similar`. Phase B: that setting alone (FS) and as the first
attempt of feedback v2 (FS+FB), on tune and on the reporting sets.

Per model and set, exact McNemar tests on the same examples:

    FS    vs ZS     do the examples help on their own?
    FS+FB vs FS     does feedback still help after few-shot?
    FB    vs FS     feedback alone against few-shot alone
    FS+FB vs FB     do the examples add anything on top of feedback?

ZS is the zero_shot run and FB is exec_feedback-empty-hints-schema-rows0-r2 (on tune
the same-session rerun, tagged -rerun, as in report_controls.py). Writes
outputs/fewshot/report.json. Reads saved results only; no model, no SQL.
"""

from __future__ import annotations

import json

from report_controls import MODELS, SETS, calls, compare, final_correct, label, run_dir

from vitext2sql.analyze import wilson
from vitext2sql.data import ROOT, select_examples

GRID = ("random-k3", "similar-k3", "similar-k5")
FB = "exec_feedback-empty-hints-schema-rows0-r2"
OUT = ROOT / "outputs" / "fewshot" / "report.json"
TUNE = [s for s in SETS if s[2] == "tune"]


def ids_of(dataset, split, subset) -> set[str]:
    cfg = {"dataset": dataset, "split": split, "subset": subset, "lang": "vi"}
    return {e.id for e in select_examples(cfg)}


def ex(correct: dict, ids: set[str]) -> float:
    return round(100 * sum(correct.get(i, False) for i in ids) / len(ids), 2)


def choose(grid: dict[str, list[float]]) -> str:
    def key(setting):
        how, k = setting.split("-k")
        mean = round(sum(grid[setting]) / len(grid[setting]), 4)
        return (-mean, int(k), how != "similar")

    return min(grid, key=key)


def main() -> None:
    grid = {s: [] for s in GRID}
    grid_rows = []
    for model in MODELS:
        for dataset, split, subset in TUNE:
            ids = ids_of(dataset, split, subset)
            row = {"model": model, "dataset": dataset, "split": split, "subset": subset}
            for s in GRID:
                v = ex(final_correct(run_dir(dataset, split, subset, model, f"few_shot-{s}")), ids)
                row[s] = v
                grid[s].append(v)
            zs = run_dir(dataset, split, subset, model, "zero_shot")
            row["zero_shot"] = ex(final_correct(zs), ids)
            grid_rows.append(row)
    means = {s: round(sum(v) / len(v), 2) for s, v in grid.items()}
    chosen = choose(grid)

    rows = []
    for model in MODELS:
        for dataset, split, subset in SETS:
            ids = ids_of(dataset, split, subset)
            fb = FB + ("-rerun" if subset else "")
            dirs = {
                "ZS": run_dir(dataset, split, subset, model, "zero_shot"),
                "FS": run_dir(dataset, split, subset, model, f"few_shot-{chosen}"),
                "FB": run_dir(dataset, split, subset, model, fb),
                "FS+FB": run_dir(dataset, split, subset, model, f"{FB}-fs-{chosen}"),
            }
            correct = {k: final_correct(d) for k, d in dirs.items()}
            row = {"model": model, "dataset": dataset, "split": split, "subset": subset}
            row["n"] = len(ids)
            for k, d in dirs.items():
                hits = sum(correct[k].get(i, False) for i in ids)
                row[k] = {
                    "ex": ex(correct[k], ids),
                    "ci95": wilson(hits, len(ids)),
                    "calls_per_example": round(calls(d, ids), 3),
                }
            row["tests"] = {
                "FS vs ZS": compare(correct["ZS"], correct["FS"], ids),
                "FS+FB vs FS": compare(correct["FS"], correct["FS+FB"], ids),
                "FB vs FS": compare(correct["FS"], correct["FB"], ids),
                "FS+FB vs FB": compare(correct["FB"], correct["FS+FB"], ids),
            }
            rows.append(row)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    report = {"grid": grid_rows, "grid_mean": means, "chosen": chosen, "final": rows}
    OUT.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")

    print("Phase A, tune EX (%):")
    for r in grid_rows:
        cells = "  ".join(f"{s} {r[s]:.2f}" for s in GRID)
        print(f"  {label(r):<32}zero-shot {r['zero_shot']:.2f}  {cells}")
    print(f"  mean over 4 cells: {means}  -> chosen {chosen}\n")
    print("Phase B, EX (%) and calls/example; tests: +only b / -only a, exact McNemar p")
    for r in rows:
        cells = "  ".join(f"{k} {r[k]['ex']:.2f} ({r[k]['calls_per_example']:.2f}c)" for k in dirs)
        print(f"  {label(r):<32}{cells}")
        tests = "  ".join(
            f"{t}: +{c['only_b']}/-{c['only_a']} p={c['p']:.3f}" for t, c in r["tests"].items()
        )
        print(f"  {'':<32}{tests}")
    print(f"\nwrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
