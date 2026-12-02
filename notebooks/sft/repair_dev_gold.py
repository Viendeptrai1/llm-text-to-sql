"""Recover timed-out dev gold references on CPU without changing model predictions.

Wait for the original controllers, then re-score the affected ID union for every
base/SFT configuration. Keep prediction SQL deadlines and all original artifacts.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from notebooks.sft.run_dev import Controller, scoring_lock, write_json  # noqa: E402
from scripts.select_sft_checkpoint import run_dir  # noqa: E402
from vitext2sql.data import select_examples  # noqa: E402
from vitext2sql.evaluation import _gold, score, summarize  # noqa: E402

MODELS = ("qwen2.5-coder-7b", "gemma-4-e4b")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def main():
    # Original controllers finish uploads after writing dev_results. Wait for
    # their CPU lock, and avoid racing those small artifact uploads.
    while not all(
        (ROOT / "outputs/training/notebook_sessions" / m / "dev_results.json").exists()
        for m in MODELS
    ):
        time.sleep(2)
    examples = select_examples({"dataset": "vibird", "split": "dev", "lang": "vi"})
    by_id = {ex.id: ex for ex in examples}
    sessions = {
        m: read(ROOT / "outputs/training/notebook_sessions" / m / "session.json") for m in MODELS
    }
    directories = {
        m: {step: run_dir(m, s["run_id"], step, "dev") for step in (0, s["selected_step"])}
        for m, s in sessions.items()
    }
    affected = set()
    for variants in directories.values():
        for directory in variants.values():
            for row in rows(directory / "results.jsonl"):
                if row.get("gold_error"):
                    if row["gold_error"] != "timeout":
                        raise ValueError("Gold has a SQL/data error, not a recoverable deadline")
                    affected.add(row["id"])
    if not affected:
        print("No gold-reference recovery needed.")
        return
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    oracle = {}
    with scoring_lock():
        for model in MODELS:
            folder = ROOT / "outputs/training/notebook_sessions" / model
            write_json(
                folder / "dev_status.json",
                {
                    "stage": "recover_gold_reference_cpu",
                    "model": model,
                    "run_id": sessions[model]["run_id"],
                    "affected_ids": sorted(affected),
                },
            )
        for identifier in sorted(affected):
            ex = by_id[identifier]
            print("Computing gold reference without SQL deadline:", identifier, flush=True)
            result = _gold(ex.db_path, ex.gold_sql, None)
            if not result.ok:
                raise ValueError("Gold SQL still fails without deadline; cannot report valid EX")
            oracle[identifier] = {
                "elapsed_s": result.elapsed,
                "rows": len(result.rows),
                "sql_sha256": hashlib.sha256(ex.gold_sql.encode()).hexdigest(),
            }
            print(identifier, oracle[identifier], flush=True)
        for model, variants in directories.items():
            metrics = {}
            folder = ROOT / "outputs/training/notebook_sessions" / model
            for step, directory in variants.items():
                pred_path = directory / "predictions.jsonl"
                pred_sha = hashlib.sha256(pred_path.read_bytes()).hexdigest()
                predictions = {r["id"]: r["sql"] for r in rows(pred_path)}
                results = rows(directory / "results.jsonl")
                if (
                    len(results) != 1534
                    or set(predictions) != set(by_id)
                    or {r["id"] for r in results} != set(by_id)
                ):
                    raise ValueError("Only complete frozen dev runs can be recovered")
                backup = directory / "gold_reference_recovery" / stamp
                backup.mkdir(parents=True, exist_ok=False)
                for name in ("results.jsonl", "metrics.json"):
                    shutil.copy2(directory / name, backup / name)
                repaired = {
                    identifier: score(
                        by_id[identifier], predictions[identifier], timeout=30, gold_timeout=None
                    )
                    for identifier in sorted(affected)
                }
                results = [repaired.get(r["id"], r) for r in results]
                metric = summarize(examples, results)
                metric.update(
                    missing_predictions=0,
                    sql_timeout_s=30,
                    timeout_rate=metric["timeouts"] / 1534,
                    recovered_gold_ids=sorted(affected),
                    recovered_gold_sql_timeout_s=None,
                )
                if metric["gold_errors"]:
                    raise ValueError("Gold errors remain after oracle recovery")
                assert hashlib.sha256(pred_path.read_bytes()).hexdigest() == pred_sha
                (directory / "results.jsonl").write_text(
                    "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results),
                    encoding="utf-8",
                )
                write_json(directory / "metrics.json", metric)
                audit = {
                    "utc": datetime.now(UTC).isoformat(),
                    "reason": "Recover slow gold references consistently across all four "
                    "configurations; keep model SQL and its deadline unchanged",
                    "affected_ids": sorted(affected),
                    "oracle": oracle,
                    "prediction_sql_timeout_s": 30,
                    "gold_recovery_timeout_s": None,
                    "predictions_sha256": pred_sha,
                    "original_scores": str(backup.relative_to(ROOT)),
                }
                write_json(directory / "gold_reference_audit.json", audit)
                metrics[str(step)] = metric
            step = sessions[model]["selected_step"]
            summary = {
                "model": model,
                "run_id": sessions[model]["run_id"],
                "selected_step": step,
                "n": 1534,
                "metrics": metrics,
                "gold_valid": True,
                "ex_gain_points": round(metrics[str(step)]["ex"] - metrics["0"]["ex"], 2),
                "gold_reference_recovery": {"ids": sorted(affected), "timeout_s": None},
            }
            write_json(folder / "dev_results.json", summary)
            write_json(
                folder / "dev_status.json",
                {
                    "stage": "completed",
                    "utc": datetime.now(UTC).isoformat(),
                    "model": model,
                    "run_id": sessions[model]["run_id"],
                    "selected_step": step,
                    "results": summary,
                },
            )
            print(model, [(k, v["ex"], v["gold_errors"]) for k, v in metrics.items()], flush=True)
    # Rebuild/upload the artifact archives with corrected scores and audit.
    for model in MODELS:
        Controller(model, "huynghiem" if model == "gemma-4-e4b" else None).backup()


if __name__ == "__main__":
    main()
