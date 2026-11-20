"""Hint ablation on the reporting sets: what each part of the feedback message adds.

    uv run python scripts/report_hint_ablation.py

Four variants of feedback v2 (trigger empty, 2 rounds, no rows), run in one
session per model so that they differ only in the feedback message:

    none     error message / "returned 0 rows" only (exec_feedback-empty-nohints-rows0-r2)
    value    + value hints                         (exec_feedback-empty-hints-rows0-r2)
    schema   + schema hints                        (exec_feedback-empty-nohints-schema-rows0-r2)
    both     + both = feedback v2, rerun in the same session
             (exec_feedback-empty-hints-schema-rows0-r2-rerun)

Zero-shot (ZS) is the separate zero_shot run. Exact McNemar tests on the same
examples: none vs ZS, and each hint against the variant without it (value vs
none, both vs schema: the value hints; schema vs none, both vs value: the schema
hints). Writes outputs/hint_ablation/report.json. Reads saved results only.
"""

from __future__ import annotations

import json

from report_controls import MODELS, calls, compare, final_correct, label, run_dir

from vitext2sql.analyze import wilson
from vitext2sql.data import ROOT, select_examples

SETS = (("vispider", "dev", None), ("vispider", "test", None), ("vibird", "dev", None))
VARIANTS = {
    "ZS": "zero_shot",
    "none": "exec_feedback-empty-nohints-rows0-r2",
    "value": "exec_feedback-empty-hints-rows0-r2",
    "schema": "exec_feedback-empty-nohints-schema-rows0-r2",
    "both": "exec_feedback-empty-hints-schema-rows0-r2-rerun",
}
TESTS = {  # name: (without, with)
    "none vs ZS": ("ZS", "none"),
    "value vs none": ("none", "value"),
    "both vs schema": ("schema", "both"),
    "schema vs none": ("none", "schema"),
    "both vs value": ("value", "both"),
    "both vs ZS": ("ZS", "both"),
}
OUT = ROOT / "outputs" / "hint_ablation" / "report.json"


def main() -> None:
    rows = []
    for model in MODELS:
        for dataset, split, subset in SETS:
            cfg = {"dataset": dataset, "split": split, "subset": subset, "lang": "vi"}
            ids = {e.id for e in select_examples(cfg)}
            dirs = {k: run_dir(dataset, split, subset, model, m) for k, m in VARIANTS.items()}
            correct = {k: final_correct(d) for k, d in dirs.items()}
            row = {"model": model, "dataset": dataset, "split": split, "subset": subset}
            row["n"] = len(ids)
            for k, d in dirs.items():
                hits = sum(correct[k].get(i, False) for i in ids)  # missing = wrong
                row[k] = {
                    "ex": round(100 * hits / len(ids), 2),
                    "ci95": wilson(hits, len(ids)),
                    "calls_per_example": round(calls(d, ids), 3),
                }
            row["tests"] = {t: compare(correct[a], correct[b], ids) for t, (a, b) in TESTS.items()}
            rows.append(row)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    print("EX (%) and calls/example")
    for r in rows:
        cells = "  ".join(
            f"{k} {r[k]['ex']:.2f} ({r[k]['calls_per_example']:.2f}c)" for k in VARIANTS
        )
        print(f"  {label(r):<28}{cells}")
    print("\ntests: +only the second right / -only the first right, exact McNemar p")
    for r in rows:
        tests = "  ".join(
            f"{t}: +{c['only_b']}/-{c['only_a']} p={c['p']:.3f}" for t, c in r["tests"].items()
        )
        print(f"  {label(r):<28}{tests}")
    print(f"\nwrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
