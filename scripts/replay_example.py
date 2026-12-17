"""Replay one ViBIRD dev question through exec_feedback with the model replies of a logged run.

Everything except the model runs for real: the input-D prompt, SQL extraction, read-only SQLite
execution, status, diagnosis, value and schema hints, feedback text, stop rule and submission rule.
The model's replies are taken, in order, from the run's predictions.jsonl. The script checks that
the replay reproduces the log (prompt hash, every attempt and feedback message, stop reason,
submitted SQL) and scores the first and the submitted query against the gold SQL.

Column descriptions are rebuilt from the BIRD CSVs (`column_description`, else the CSV value
note), which matches the run's metadata.jsonl for databases without curated rules; the prompt hash
check fails otherwise. Curated evidence rules only enter prompts of questions without evidence, so
such questions are refused.

    python3 scripts/replay_example.py bird-dev-01429 [--model qwen2.5-coder-7b] [--json out.json]
"""

import argparse
import csv
import json
import sys
from argparse import Namespace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from vitext2sql.column_descriptions import _SOURCE_NOTE_PREFIX, _ColumnDescription  # noqa: E402
from vitext2sql.data import DATA_DIR, load_examples  # noqa: E402
from vitext2sql.evaluation import results_match  # noqa: E402
from vitext2sql.executor import execute  # noqa: E402
from vitext2sql.llm import Reply  # noqa: E402
from vitext2sql.methods import exec_feedback  # noqa: E402

# The final PHTT run of each model on the base weights and on the SFT adapter chosen on tune.
FINAL = "exec_feedback-empty-hints-schema-diag-sus-zero+vi-rows0-r2-with-descriptions"
RUNS = {
    "qwen2.5-coder-7b": {"base": FINAL, "sft": "exec_feedback-sft-cp511-a32-with-descriptions"},
    "gemma-4-e4b": {"base": FINAL, "sft": "exec_feedback-sft-cp1022-a16-with-descriptions"},
}


def descriptions_from_csv(db_id: str) -> dict:
    entries = {}
    folder = DATA_DIR / "bird" / "dev_databases" / db_id / "database_description"
    for f in sorted(folder.glob("*.csv")):
        for row in csv.DictReader(f.open(encoding="utf-8-sig", errors="replace")):
            text = " ".join((row.get("column_description") or "").split())
            if not text and (row.get("value_description") or "").strip():
                text = _SOURCE_NOTE_PREFIX + " ".join(row["value_description"].split())
            if text:
                entries[(f.stem, row["original_column_name"].strip())] = text
    rows = tuple(_ColumnDescription(t, c, x, ()) for (t, c), x in sorted(entries.items()))
    return {("dev", db_id): rows}


class ReplayLLM:
    """Hands back the logged replies in order and records the messages the loop sends."""

    def __init__(self, calls: list[dict]):
        self.calls, self.seen = list(calls), []

    def complete(self, messages: list[dict]) -> Reply:
        self.seen.append([dict(m) for m in messages])
        c = self.calls.pop(0)
        return Reply(
            c["raw"], c["prompt_tokens"], c["completion_tokens"], c["finish_reason"], c["seconds"]
        )


def replay(ex, run: Path) -> dict:
    rc = json.loads((run / "run_config.json").read_text(encoding="utf-8"))
    with (run / "predictions.jsonl").open(encoding="utf-8") as f:
        logged = next(r for r in map(json.loads, f) if r["id"] == ex.id)
    cfg = Namespace(
        **{k: v for k, v in rc.items() if k.startswith("fb_")},
        sample_rows=rc["sample_rows"],
        timeout=rc["sql_timeout_s"],
        shots=0,
        descriptions=descriptions_from_csv(ex.db_id),
    )
    llm = ReplayLLM(logged["calls"])
    out = exec_feedback(ex, llm, cfg)

    def steps(trace):
        return [(t["sql"], t["status"], t.get("feedback")) for t in trace]

    checks = {
        "prompt": out["prompt_sha"] == logged["prompt_sha"],
        "attempts and feedback": steps(out["trace"]) == steps(logged["trace"]),
        "stop": out["stop"] == logged["stop"],
        "submitted": out["sql"] == logged["sql"]
        and out["chosen_attempt"] == logged["chosen_attempt"],
        "all replies used": not llm.calls,
    }
    attempts = []
    for t in out["trace"]:
        res = execute(ex.db_path, t["sql"], 30.0)
        attempts.append({**t, "rows": res.rows if res.ok else None})
    return {"run": run.name, "served_model": rc.get("served_model"), "checks": checks,
            "out": out, "attempts": attempts, "messages": llm.seen, "calls": logged["calls"]}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("id")
    ap.add_argument("--model", default="qwen2.5-coder-7b", choices=sorted(RUNS))
    ap.add_argument("--json", type=Path, help="write the full replay (messages, rows) here")
    args = ap.parse_args()

    ex = {e.id: e for e in load_examples("vibird", "dev", "vi")}[args.id]
    if not ex.evidence:
        raise SystemExit("no evidence: the prompt may hold curated rules not rebuilt here")
    gold = execute(ex.db_path, ex.gold_sql, None)
    report = {"id": ex.id, "db_id": ex.db_id, "question": ex.question, "evidence": ex.evidence,
              "gold_sql": ex.gold_sql, "gold_rows": gold.rows, "meta": ex.meta}
    ok = True
    for name, folder in RUNS[args.model].items():
        r = replay(ex, ROOT / "outputs" / "vibird-dev-vi" / args.model / folder)
        out = r.pop("out")
        r["first_correct"] = results_match(execute(ex.db_path, out["trace"][0]["sql"], 300.0), gold)
        r["final_correct"] = results_match(execute(ex.db_path, out["sql"], 300.0), gold)
        r["stop"], r["chosen_attempt"] = out["stop"], out["chosen_attempt"]
        ok &= all(r["checks"].values())
        marks = ", ".join(f"{k} {'yes' if v else 'NO'}" for k, v in r["checks"].items())
        print(f"{name}: {r['run']}\n  matches the log: {marks}")
        print(f"  first attempt EX {int(r['first_correct'])}, submitted EX "
              f"{int(r['final_correct'])}, stop {r['stop']}")
        report[name] = r
    if args.json:
        text = json.dumps(report, ensure_ascii=False, indent=1, default=str)
        args.json.write_text(text, encoding="utf-8")
    if not ok:
        raise SystemExit("replay differs from the log")


if __name__ == "__main__":
    main()
