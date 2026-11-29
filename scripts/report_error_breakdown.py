"""Where the final execution-feedback configuration still fails (report section 4.6).

For each model's final PHTT run on the test set, every wrong answer is placed on four
axes, with no model call:

    feedback   did execution feedback fire on the first attempt, and what happened
    shape      the submitted result against the gold result: not executable, empty,
               wrong number of columns, right columns but wrong number of rows,
               same size but different values
    difficulty BIRD difficulty
    sql class  structural class of the gold SQL

Soft F1 (BIRD Mini-Dev) is averaged per group to show how far off the answers are.

    uv run python scripts/report_error_breakdown.py --out outputs/error_breakdown/final.json
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from vitext2sql.data import ROOT, load_examples
from vitext2sql.executor import execute

MODELS = ("qwen2.5-coder-7b", "gemma-4-e4b")
FINAL = "exec_feedback-empty-hints-schema-diag-sus-zero+vi-rows0-r2-with-descriptions"
SHAPES = ("không chạy được", "rỗng", "sai số cột", "sai số dòng", "sai giá trị")


def shape(pred_sql: str, gold_rows: list, db_path: Path) -> str:
    pred = execute(db_path, pred_sql, timeout=30.0) if pred_sql.strip() else None
    if pred is None or not pred.ok:
        return "không chạy được"
    rows = set(pred.rows or [])
    if not rows:
        return "rỗng"
    gold = set(gold_rows)
    if gold and len(next(iter(rows))) != len(next(iter(gold))):
        return "sai số cột"
    if len(rows) != len(gold):
        return "sai số dòng"
    return "sai giá trị"


def feedback_outcome(pred: dict) -> str:
    first = pred["trace"][0]
    if not first.get("feedback"):
        return "không kích hoạt"
    code = first.get("suspect") or first.get("diagnosis") or first["status"]
    return f"kích hoạt, sửa trượt ({code})"


def analyze(model: str) -> dict:
    run = ROOT / "outputs" / "vibird-dev-vi" / model / FINAL
    examples = {e.id: e for e in load_examples("vibird", "dev", "vi")}
    results = {r["id"]: r for r in map(json.loads, (run / "results.jsonl").open())}
    preds = {p["id"]: p for p in map(json.loads, (run / "predictions.jsonl").open())}
    wrong = [i for i, r in results.items() if not r["correct"]]

    def one(qid: str) -> tuple[str, str]:
        ex = examples[qid]
        gold = execute(ex.db_path, ex.gold_sql, timeout=30.0)
        return qid, shape(preds[qid]["sql"], gold.rows or [], ex.db_path)

    with ThreadPoolExecutor(8) as pool:
        shapes = dict(pool.map(one, wrong))

    def table(key) -> dict:
        total, bad, f1 = Counter(), Counter(), defaultdict(float)
        for qid, r in results.items():
            k = key(qid)
            total[k] += 1
            bad[k] += not r["correct"]
            f1[k] += r["soft_f1"]
        return {
            k: {"n": total[k], "wrong": bad[k], "error_rate": round(100 * bad[k] / total[k], 1),
                "soft_f1": round(100 * f1[k] / total[k], 1)}
            for k in sorted(total, key=lambda k: -bad[k])
        }  # fmt: skip

    by_feedback = Counter(feedback_outcome(preds[i]) for i in wrong)
    by_shape = Counter(shapes[i] for i in wrong)
    cross = Counter((feedback_outcome(preds[i]).split(" (")[0], shapes[i]) for i in wrong)
    return {
        "model": model,
        "n": len(results),
        "wrong": len(wrong),
        "feedback": dict(by_feedback.most_common()),
        "shape": {s: by_shape[s] for s in SHAPES},
        "feedback_x_shape": {f"{a} | {b}": n for (a, b), n in sorted(cross.items())},
        "soft_f1_of_wrong": round(100 * sum(results[i]["soft_f1"] for i in wrong) / len(wrong), 1),
        "difficulty": table(lambda i: examples[i].meta.get("difficulty", "?")),
        "sql_class": table(lambda i: examples[i].meta.get("sql_class", "?")),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    out = [analyze(m) for m in MODELS]
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
