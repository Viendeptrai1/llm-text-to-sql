"""Draw the sample for the manual error analysis.

    uv run python scripts/error_sample.py

The group studied is the one execution feedback never reaches: the submitted query
(feedback v2) runs and returns data, yet the answer is wrong. For each model, 25
such examples from ViSpider test and 25 from ViBIRD dev (100 in all), drawn with
a fixed seed. ViSpider dev is left out because of its known gold problems
(section 4.6.1); ViSpider test is larger and cleaner.

Writes outputs/error_analysis/sample.jsonl with the Vietnamese and English
question, evidence, gold and predicted SQL, and the first rows of both results.
The labels go in outputs/error_analysis/labels.jsonl (same ids), filled by hand.
"""

from __future__ import annotations

import json
import random

from report_controls import run_dir

from vitext2sql.data import ROOT, select_examples
from vitext2sql.evaluate import read_jsonl
from vitext2sql.executor import execute

MODELS = ("qwen2.5-coder-7b", "gemma-4-e4b")
SETS = (("vispider", "test"), ("vibird", "dev"))
V2 = "exec_feedback-empty-hints-schema-rows0-r2"
PER_CELL = 25
SEED = 20261120
OUT = ROOT / "outputs" / "error_analysis" / "sample.jsonl"


def preview(db, sql, n=5):
    r = execute(db, sql, max_rows=n)
    if not r.ok:
        return {"error": r.error}
    return {"columns": r.columns, "rows": [list(map(str, row)) for row in r.rows],
            "truncated": r.truncated}  # fmt: skip


def main() -> None:
    out = []
    for dataset, split in SETS:
        cfg = {"dataset": dataset, "split": split, "subset": None}
        vi = {e.id: e for e in select_examples(cfg | {"lang": "vi"})}
        en = {e.id: e for e in select_examples(cfg | {"lang": "en"})}
        for model in MODELS:
            d = run_dir(dataset, split, None, model, V2)
            preds = {p["id"]: p for p in read_jsonl(d / "predictions.jsonl")}
            pool = []
            for r in read_jsonl(d / "results.jsonl"):
                p = preds[r["id"]]
                last = p["trace"][p["chosen_attempt"]]
                if not r["correct"] and r["pred_executable"] and last["status"] == "ok":
                    pool.append(r["id"])
            rng = random.Random(f"{SEED}:{dataset}:{model}")
            for i in sorted(rng.sample(sorted(pool), PER_CELL)):
                e = vi[i]
                out.append(
                    {
                        "id": i,
                        "model": model,
                        "dataset": dataset,
                        "db_id": e.db_id,
                        "pool_size": len(pool),
                        "question_vi": e.question,
                        "question_en": en[i].question,
                        "evidence_vi": e.evidence,
                        "gold_sql": e.gold_sql,
                        "pred_sql": preds[i]["sql"],
                        "llm_calls": preds[i]["llm_calls"],
                        "gold_result": preview(e.db_path, e.gold_sql),
                        "pred_result": preview(e.db_path, preds[i]["sql"]),
                    }
                )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        for row in out:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"wrote {len(out)} examples to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
