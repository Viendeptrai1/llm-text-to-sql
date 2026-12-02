"""Apply correctness-only SQL scoring to frozen SFT tune/dev predictions on CPU.

Completed executions retain their scores. Re-run the union of timed-out IDs for
every configuration of that split with no deadline, then recompute all metrics.
Original generation metadata/predictions and prior scoring attempts are preserved.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from notebooks.sft.run_dev import Controller, scoring_lock, write_json  # noqa: E402
from scripts.select_sft_checkpoint import run_dir  # noqa: E402
from scripts.select_sft_checkpoint import summarize as select_checkpoint  # noqa: E402
from vitext2sql.data import select_examples  # noqa: E402
from vitext2sql.evaluation import score, summarize  # noqa: E402

MODELS = ("gemma-4-e4b", "qwen2.5-coder-7b")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def main():
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    sessions = {
        m: read(ROOT / "outputs/training/notebook_sessions" / m / "session.json") for m in MODELS
    }
    with scoring_lock():
        for split, n in (("dev", 1534), ("tune", 551)):
            examples = select_examples(
                {
                    "dataset": "vibird",
                    "split": "dev" if split == "dev" else "train",
                    "subset": None if split == "dev" else "tune",
                    "lang": "vi",
                }
            )
            by_id = {ex.id: ex for ex in examples}
            if len(examples) != len(by_id) or len(by_id) != n:
                raise ValueError("Dataset is incomplete")
            variants = [
                (model, step, run_dir(model, s["run_id"], step, split))
                for model, s in sessions.items()
                for step in ((0, s["selected_step"]) if split == "dev" else (511, 1022))
            ]
            retry_ids = {
                r["id"]
                for _, _, directory in variants
                for r in rows(directory / "results.jsonl")
                if r.get("pred_error") == "timeout" or r.get("gold_error") == "timeout"
            }
            print(
                split,
                "deadline failures to re-execute for every configuration:",
                sorted(retry_ids),
                flush=True,
            )
            for model, step, directory in variants:
                folder = ROOT / "outputs/training/notebook_sessions" / model
                if split == "dev":
                    write_json(
                        folder / "dev_status.json",
                        {
                            "stage": "rescore_unlimited_cpu",
                            "model": model,
                            "run_id": sessions[model]["run_id"],
                            "selected_step": sessions[model]["selected_step"],
                            "step": step,
                            "sql_timeout_s": None,
                        },
                    )
                pred_path = directory / "predictions.jsonl"
                prediction_sha = hashlib.sha256(pred_path.read_bytes()).hexdigest()
                predictions = rows(pred_path)
                previous = rows(directory / "results.jsonl")
                if (
                    len(predictions) != n
                    or len(previous) != n
                    or {r["id"] for r in predictions} != set(by_id)
                    or {r["id"] for r in previous} != set(by_id)
                ):
                    raise ValueError("Only complete predictions/results can be re-scored")
                pred_by_id = {r["id"]: r["sql"] for r in predictions}
                backup = directory / "scoring_policy_history" / stamp
                backup.mkdir(parents=True, exist_ok=False)
                for name in ("metrics.json", "results.jsonl", "run_config.json"):
                    shutil.copy2(directory / name, backup / name)
                changed = {}
                for identifier in sorted(retry_ids):
                    print(
                        model, split, step, identifier, "executing SQL without deadline", flush=True
                    )
                    result = score(by_id[identifier], pred_by_id[identifier], timeout=None)
                    changed[identifier] = result
                    write_json(backup / f"unlimited-{identifier}.json", result)
                    print(
                        identifier,
                        "correct=",
                        result["correct"],
                        "pred_seconds=",
                        result["pred_elapsed_s"],
                        flush=True,
                    )
                updated = [changed.get(row["id"], row) for row in previous]
                metrics = summarize(examples, updated)
                metrics.update(
                    missing_predictions=0,
                    sql_timeout_s=None,
                    gold_sql_timeout_s=None,
                    timeout_rate=None,
                )
                if metrics["gold_errors"] or metrics["timeouts"]:
                    raise ValueError("Unresolved SQL references or deadline failures")
                assert hashlib.sha256(pred_path.read_bytes()).hexdigest() == prediction_sha
                (directory / "results.jsonl").write_text(
                    "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in updated),
                    encoding="utf-8",
                )
                write_json(directory / "metrics.json", metrics)
                audit = {
                    "utc": datetime.now(UTC).isoformat(),
                    "policy": "correctness only; no execution deadline for predicted or gold SQL",
                    "sql_timeout_s": None,
                    "gold_sql_timeout_s": None,
                    "prediction_sha256": prediction_sha,
                    "previous_scoring": str(backup.relative_to(ROOT)),
                    "reexecuted_ids": sorted(retry_ids),
                    "carried_forward_successful_or_sql_error_rows": n - len(retry_ids),
                    "strategy": "Retain completed executions; re-execute the union of deadline "
                    "failures for every configuration. Never change SQL or omit a record.",
                }
                write_json(directory / "unlimited_scoring_audit.json", audit)
                print(model, split, step, metrics["ex"], flush=True)
        for model, s in sessions.items():
            folder = ROOT / "outputs/training/notebook_sessions" / model
            metrics = {
                str(step): read(run_dir(model, s["run_id"], step, "dev") / "metrics.json")
                for step in (0, s["selected_step"])
            }
            summary = {
                "model": model,
                "run_id": s["run_id"],
                "selected_step": s["selected_step"],
                "n": 1534,
                "metrics": metrics,
                "gold_valid": True,
                "sql_timeout_s": None,
                "gold_sql_timeout_s": None,
                "ex_gain_points": round(
                    metrics[str(s["selected_step"])]["ex"] - metrics["0"]["ex"], 2
                ),
            }
            write_json(folder / "dev_results.json", summary)
            write_json(
                folder / "dev_status.json",
                {
                    "stage": "completed",
                    "utc": datetime.now(UTC).isoformat(),
                    "model": model,
                    "run_id": s["run_id"],
                    "selected_step": s["selected_step"],
                    "sql_timeout_s": None,
                    "results": summary,
                },
            )
            selection = select_checkpoint(model, s["run_id"])
            if selection["selected_step"] != s["selected_step"]:
                raise ValueError("Tune choice changed; do not re-select checkpoints using dev")
            write_json(folder / "selection.json", selection)
    for model in MODELS:
        Controller(model, "huynghiem" if model == "gemma-4-e4b" else None).backup()


if __name__ == "__main__":
    main()
