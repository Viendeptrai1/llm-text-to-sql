"""Portable, attempt-scoped reports derived from the durable raw training logs."""

from __future__ import annotations

import csv
import json
import os
import tempfile
from pathlib import Path


def _rows(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def _atomic_write(path, write):
    descriptor, name = tempfile.mkstemp(prefix=".report-", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as stream:
            write(stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _csv(path, rows):
    # Keep every field, including nested resource snapshots and batch record IDs.
    columns = sorted({key for row in rows for key in row})

    def write(stream):
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    key: json.dumps(value, ensure_ascii=False, allow_nan=False)
                    if isinstance(value, (dict, list))
                    else value
                    for key, value in row.items()
                }
            )

    _atomic_write(path, write)


def _loss_totals(rows):
    measured = [
        row
        for row in rows
        if row.get("loss_sum") is not None and row.get("supervised_tokens", 0) > 0
    ]
    tokens = sum(row["supervised_tokens"] for row in measured)
    loss_sum = sum(row["loss_sum"] for row in measured)
    return {
        "updates": len(rows),
        "samples": sum(row.get("samples", 0) for row in rows),
        "input_tokens": sum(row.get("input_tokens", 0) for row in rows),
        "supervised_tokens": tokens,
        "loss_sum": loss_sum,
        "token_weighted_train_loss": loss_sum / tokens if tokens else None,
        "training_compute_duration_s": sum(row.get("step_time_s", 0) for row in rows),
    }


def export_attempt_metrics(attempt_dir: Path):
    """Export existing logs without running a model or changing run/checkpoint identity.

    A resumed attempt covers only its own updates. Raw JSONL remains authoritative;
    these reports never combine reprocessed updates across separate attempts.
    """
    attempt_dir = Path(attempt_dir)
    steps = _rows(attempt_dir / "steps.jsonl")
    evaluations = _rows(attempt_dir / "eval_loss.jsonl")
    events = _rows(attempt_dir / "events.jsonl")
    attempt = json.loads((attempt_dir / "attempt.json").read_text(encoding="utf-8"))
    _csv(attempt_dir / "train_metrics.csv", steps)
    _csv(attempt_dir / "tune_loss.csv", evaluations)
    tune = [row for row in evaluations if row.get("eval_loss") is not None]
    terminal = next(
        (
            row
            for row in reversed(events)
            if row.get("event")
            in {
                "training_finished",
                "training_completed",
                "training_failed",
                "training_interrupted",
                "attempt_failed",
                "evaluation_completed",
            }
        ),
        {},
    )
    status = terminal.get("status") or {
        "training_completed": "completed",
        "training_failed": "failed",
        "attempt_failed": "failed",
        "training_interrupted": "interrupted",
        "evaluation_completed": "evaluation_completed",
    }.get(terminal.get("event"), "not_observed")
    peaks = [
        row["gpu_peak_allocated_bytes"]
        for row in steps
        if row.get("gpu_peak_allocated_bytes") is not None
    ]
    summary = {
        "schema_version": 1,
        "run_id": attempt["run_id"],
        "attempt_id": attempt["attempt_id"],
        "scope": "this_attempt_only",
        "resume_from": attempt.get("resume_from"),
        "status": status,
        "last_observed_global_step": steps[-1].get("global_step") if steps else None,
        "train": _loss_totals(steps),
        "epochs": {
            str(epoch): _loss_totals([row for row in steps if row.get("epoch_index") == epoch])
            for epoch in sorted({row["epoch_index"] for row in steps if "epoch_index" in row})
        },
        "tune_loss_evaluations": len(evaluations),
        "best_tune_loss": min(tune, key=lambda row: (row["eval_loss"], row["global_step"]))
        if tune
        else None,
        "last_tune_loss": tune[-1] if tune else None,
        "train_peak_allocated_bytes": max(peaks) if peaks else None,
        "failure_events": [
            row
            for row in events
            if row.get("event") in {"training_failed", "training_interrupted", "attempt_failed"}
        ],
        "checkpoint_selection": "EX on tune is recorded separately in selection.json",
    }
    _atomic_write(
        attempt_dir / "summary.json",
        lambda stream: json.dump(summary, stream, ensure_ascii=False, allow_nan=False, indent=2),
    )
    return summary
