"""Report real logged values, including unequal target lengths and resumed attempts."""

import csv
import json

import pytest

from vitext2sql.training.reporting import export_attempt_metrics


def write_log(directory, name, rows):
    (directory / name).write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8"
    )


def attempt(directory, **fields):
    (directory / "attempt.json").write_text(
        json.dumps({"run_id": "run", "attempt_id": "attempt", **fields}), encoding="utf-8"
    )


def test_exports_every_update_and_uses_token_weighted_loss(tmp_path):
    attempt(tmp_path)
    write_log(
        tmp_path,
        "steps.jsonl",
        [
            {
                "global_step": 1,
                "epoch_index": 0,
                "loss_sum": 2.0,
                "supervised_tokens": 2,
                "train_loss": 1.0,
                "samples": 1,
                "batch_ids": ["Tiếng Việt"],
                "resources": {"cpu_rss_bytes": 123},
                "gpu_peak_allocated_bytes": 100,
            },
            {
                "global_step": 2,
                "epoch_index": 0,
                "loss_sum": 72.0,
                "supervised_tokens": 8,
                "train_loss": 9.0,
                "samples": 1,
                "learning_rate_used": 0.001,
                "gpu_peak_allocated_bytes": 200,
            },
        ],
    )
    write_log(
        tmp_path,
        "eval_loss.jsonl",
        [
            {"global_step": 0, "eval_loss": 0.9},
            {"global_step": 2, "eval_loss": 0.5},
        ],
    )
    write_log(tmp_path, "events.jsonl", [{"event": "training_completed"}])
    summary = export_attempt_metrics(tmp_path)
    assert summary["train"]["token_weighted_train_loss"] == pytest.approx(7.4)
    assert summary["epochs"]["0"]["supervised_tokens"] == 10
    assert summary["best_tune_loss"]["global_step"] == 2
    assert summary["status"] == "completed"
    assert summary["train_peak_allocated_bytes"] == 200
    with (tmp_path / "train_metrics.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 2
    assert json.loads(rows[0]["batch_ids"]) == ["Tiếng Việt"]
    assert json.loads(rows[0]["resources"]) == {"cpu_rss_bytes": 123}
    assert rows[1]["learning_rate_used"] == "0.001"
    assert json.loads((tmp_path / "summary.json").read_text(encoding="utf-8")) == summary
    assert not list(tmp_path.glob(".report-*"))


def test_resume_report_never_claims_previous_attempt_updates(tmp_path):
    attempt(tmp_path, resume_from="checkpoint-50")
    write_log(
        tmp_path,
        "steps.jsonl",
        [
            {
                "global_step": 51,
                "epoch_index": 0,
                "loss_sum": 4,
                "supervised_tokens": 8,
                "samples": 16,
                "samples_completed": 816,
            },
        ],
    )
    write_log(
        tmp_path,
        "events.jsonl",
        [
            {"event": "training_started"},
            {"event": "training_interrupted", "global_step": 51},
        ],
    )
    summary = export_attempt_metrics(tmp_path)
    assert summary["scope"] == "this_attempt_only"
    assert summary["train"]["updates"] == 1
    assert summary["train"]["samples"] == 16
    assert summary["last_observed_global_step"] == 51
    assert summary["status"] == "interrupted"
    assert len(summary["failure_events"]) == 1


def test_failure_before_first_update_exports_no_fabricated_metrics(tmp_path):
    attempt(tmp_path)
    write_log(tmp_path, "events.jsonl", [{"event": "attempt_failed", "error_type": "ValueError"}])
    summary = export_attempt_metrics(tmp_path)
    assert summary["status"] == "failed"
    assert summary["train"]["token_weighted_train_loss"] is None
    assert summary["best_tune_loss"] is None
    assert summary["last_observed_global_step"] is None


def test_export_can_be_rebuilt_from_raw_logs(tmp_path):
    attempt(tmp_path)
    export_attempt_metrics(tmp_path)
    write_log(
        tmp_path,
        "steps.jsonl",
        [
            {"global_step": 1, "loss_sum": 1, "supervised_tokens": 2},
        ],
    )
    export_attempt_metrics(tmp_path)
    assert json.loads((tmp_path / "summary.json").read_text())["train"]["updates"] == 1
