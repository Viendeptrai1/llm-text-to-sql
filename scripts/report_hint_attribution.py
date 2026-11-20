"""Which feedback content the repaired queries received (correlational, from logs).

    uv run python scripts/report_hint_attribution.py

For every example where feedback v2 was triggered on the reporting sets, groups it
by the state of the first attempt (error / empty) and by which hints the model was
sent in any feedback message (none, value hints, schema hints, both), and counts:

    n       examples in the group
    fixed   first attempt wrong, submitted query right
    broken  first attempt right, submitted query wrong

This says what the repaired queries were shown, not what caused the repair: the
hint ablation runs (exec_feedback-empty-{nohints,hints,nohints-schema}-rows0-r2)
answer that. Writes outputs/hint_attribution/report.json. Reads saved logs only.
"""

from __future__ import annotations

import json
from collections import defaultdict

from report_controls import MODELS, SETS, run_dir

from vitext2sql.data import ROOT
from vitext2sql.evaluate import read_jsonl

V2 = "exec_feedback-empty-hints-schema-rows0-r2"
OUT = ROOT / "outputs" / "hint_attribution" / "report.json"
STATE = {"error": "error", "timeout": "error", "empty": "empty", "null": "empty"}
HINTS = ("none", "value", "schema", "both")


def hint_kind(trace: list[dict]) -> str:
    sent = [t for t in trace if t.get("feedback")]
    value = any(t.get("hints") for t in sent)
    schema = any(t.get("schema_hints") for t in sent)
    return {(False, False): "none", (True, False): "value", (False, True): "schema"}.get(
        (value, schema), "both"
    )


def main() -> None:
    rows = []
    for model in MODELS:
        for dataset, split, subset in SETS:
            if subset:  # reporting sets only
                continue
            d = run_dir(dataset, split, subset, model, V2)
            first = {}
            for a in read_jsonl(d / "attempts.jsonl"):
                if a["attempt"] == 0:
                    first[a["id"]] = a["correct"]
            final = {r["id"]: r["correct"] for r in read_jsonl(d / "results.jsonl")}
            cells = defaultdict(lambda: {"n": 0, "fixed": 0, "broken": 0})
            for p in read_jsonl(d / "predictions.jsonl"):
                trace = p["trace"]
                if not any(t.get("feedback") for t in trace):
                    continue
                c = cells[(STATE[trace[0]["status"]], hint_kind(trace))]
                c["n"] += 1
                c["fixed"] += (not first[p["id"]]) and final[p["id"]]
                c["broken"] += first[p["id"]] and not final[p["id"]]
            rows.append(
                {
                    "model": model,
                    "dataset": dataset,
                    "split": split,
                    "cells": [
                        {"state": s, "hints": h} | cells[(s, h)]
                        for s in ("error", "empty")
                        for h in HINTS
                        if (s, h) in cells
                    ],
                }
            )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    print("first-attempt state / hints sent: n, fixed, broken")
    for r in rows:
        cells = "  ".join(
            f"{c['state']}/{c['hints']} {c['n']} +{c['fixed']} -{c['broken']}" for c in r["cells"]
        )
        print(f"{r['model'][:6]} {r['dataset']} {r['split']:<5} {cells}")
    total = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        for c in r["cells"]:
            t = total[(c["state"], c["hints"])]
            t[0] += c["n"]
            t[1] += c["fixed"]
            t[2] += c["broken"]
    print("\nall six model x set combinations:")
    for (s, h), (n, f, b) in sorted(total.items()):
        print(f"  {s}/{h}: n={n} fixed={f} ({100 * f / n:.0f}%) broken={b}")
    print(f"\nwrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
