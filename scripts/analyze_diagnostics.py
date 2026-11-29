"""Offline check of the version-3 diagnostics on first attempts that already exist.

For every first attempt of the given exec_feedback runs, re-execute the model's SQL
and record which diagnosis (failing outcomes) or suspect check (results that ran)
fires. With the first attempt's correctness from attempts.jsonl this measures, with
no model call, how often each suspect check flags a wrong answer and how often it
flags a correct one. Use the `tune` runs to choose checks; dev is for reporting.

    uv run python scripts/analyze_diagnostics.py \
        outputs/vibird-train.tune-vi/qwen2.5-coder-7b/exec_feedback-empty-hints-schema-rows0-r2 \
        --out outputs/diagnostics_offline/tune-qwen.json
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from vitext2sql.data import select_examples
from vitext2sql.diagnostics import SUSPECTS
from vitext2sql.executor import execute
from vitext2sql.feedback import diagnose, diagnosis, suspect_check


def first_attempts(run_dir: Path) -> dict[str, dict]:
    out = {}
    for line in (run_dir / "attempts.jsonl").read_text().splitlines():
        a = json.loads(line)
        if a["attempt"] == 0:
            out[a["id"]] = a
    return out


def analyze(run_dir: Path, timeout: float) -> dict:
    run = json.loads((run_dir / "run_config.json").read_text())
    examples = {e.id: e for e in select_examples(run)}
    first = first_attempts(run_dir)
    preds = {
        json.loads(line)["id"]: json.loads(line)
        for line in (run_dir / "predictions.jsonl").read_text().splitlines()
    }
    suspect = {c: Counter() for c in SUSPECTS}  # check -> {"wrong": n, "correct": n}
    diagnoses = Counter()  # (status, code)
    for qid, attempt in first.items():
        ex, sql = examples[qid], preds[qid]["trace"][0]["sql"]
        res = execute(ex.db_path, sql, timeout) if sql else None
        status = diagnose(res) if res else "error"
        if status == "ok":
            for check in SUSPECTS:
                if suspect_check(ex.db_path, sql, res, (check,)):
                    suspect[check]["correct" if attempt["correct"] else "wrong"] += 1
        elif res is not None:
            found = diagnosis(ex.db_path, sql, res, status)
            diagnoses[(status, found.code if found else "unparsed")] += 1
    wrong_ok = sum(1 for a in first.values() if a["status"] == "ok" and not a["correct"])
    return {
        "run": str(run_dir),
        "n": len(first),
        "ok_wrong": wrong_ok,
        "ok_correct": sum(1 for a in first.values() if a["status"] == "ok" and a["correct"]),
        "suspect": {c: dict(v) for c, v in suspect.items()},
        "diagnoses": {f"{s}/{c}": n for (s, c), n in sorted(diagnoses.items())},
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("runs", nargs="+", type=Path, help="exec_feedback output folders")
    ap.add_argument("--timeout", type=float, default=30.0)
    ap.add_argument("--out", type=Path, help="write the results as JSON")
    args = ap.parse_args()
    results = [analyze(run, args.timeout) for run in args.runs]
    for r in results:
        print(f"\n{r['run']}  ({r['n']} questions; ok: {r['ok_correct']} correct, "
              f"{r['ok_wrong']} wrong)")  # fmt: skip
        print("  suspect check      flags wrong / flags correct")
        for check, c in r["suspect"].items():
            print(f"  {check:18s} {c.get('wrong', 0):5d} / {c.get('correct', 0):5d}")
        print("  diagnoses of failing first attempts:")
        for code, n in r["diagnoses"].items():
            print(f"  {code:28s} {n:5d}")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(results, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
