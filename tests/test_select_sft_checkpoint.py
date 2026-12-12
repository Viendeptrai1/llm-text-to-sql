"""Checkpoint selection must bind complete tune results to one model and run."""

import json
from types import SimpleNamespace

import pytest

from scripts import select_sft_checkpoint as selector


@pytest.fixture
def tune_runs(tmp_path, monkeypatch):
    model, run_id = "gemma-4-e4b", "example-run"
    monkeypatch.setattr(selector, "ROOT", tmp_path)
    monkeypatch.setattr(
        "vitext2sql.data.select_examples",
        lambda run: [SimpleNamespace(id=str(i)) for i in range(551)],
    )
    for step, correct in ((0, 250), (511, 300), (1022, 300)):
        directory = selector.run_dir(model, run_id, step)
        directory.mkdir(parents=True)
        config = {
            "dataset": "vibird",
            "split": "train",
            "subset": "tune",
            "lang": "vi",
            "model": model,
            "method": "zero_shot",
            "sample_rows": 0,
            "sql_timeout_s": 30,
            "served_model": selector.served_name(model, step),
            "tag": selector.tag(run_id, step),
            "column_descriptions_prompt_sha256": "a" * 64,
            "prompt_contract_sha256": "b" * 64,
        }
        metrics = {
            "n": 551,
            "ex": round(100 * correct / 551, 2),
            "missing_predictions": 0,
            "sql_timeout_s": None,
        }
        (directory / "run_config.json").write_text(json.dumps(config))
        (directory / "metrics.json").write_text(json.dumps(metrics))
        (directory / "results.jsonl").write_text(
            "\n".join(json.dumps({"id": str(i), "correct": i < correct}) for i in range(551))
        )
    return model, run_id


def test_tie_selects_earlier_sft_checkpoint(tune_runs):
    result = selector.summarize(*tune_runs)
    assert result["selected_step"] == 511
    assert result["model"] == "gemma-4-e4b"


def test_selection_waits_for_both_checkpoints(tune_runs):
    (selector.run_dir(*tune_runs, 1022) / "metrics.json").unlink()
    with pytest.raises(ValueError, match="Missing"):
        selector.summarize(*tune_runs)


def test_baseline_evaluation_is_optional_for_checkpoint_selection(tune_runs):
    (selector.run_dir(*tune_runs, 0) / "metrics.json").unlink()
    result = selector.summarize(*tune_runs)
    assert result["selected_step"] == 511
    assert [row["step"] for row in result["rows"]] == [511, 1022]


@pytest.mark.parametrize("change", [{"model": "qwen2.5-coder-7b"}, {"shard": [0, 2]}])
def test_selection_refuses_mixed_runs(tune_runs, change):
    path = selector.run_dir(*tune_runs, 511) / "run_config.json"
    config = json.loads(path.read_text())
    path.write_text(json.dumps({**config, **change}))
    with pytest.raises(ValueError, match="Mismatched"):
        selector.summarize(*tune_runs)


def test_selection_refuses_duplicate_ids(tune_runs):
    path = selector.run_dir(*tune_runs, 511) / "results.jsonl"
    records = path.read_text().splitlines()
    records[-1] = records[0]
    path.write_text("\n".join(records))
    with pytest.raises(ValueError, match="Incomplete"):
        selector.summarize(*tune_runs)


def test_native_rounded_metric_is_selected_using_integer_correct_counts(tune_runs):
    result = selector.summarize(*tune_runs)
    assert result["rows"][1] == {"step": 511, "correct": 300, "n": 551, "ex": 54.45}


def test_selection_rejects_deadline_limited_or_unrecorded_metrics(tune_runs):
    path = selector.run_dir(*tune_runs, 511) / "metrics.json"
    metrics = json.loads(path.read_text())
    for policy in (30, "missing"):
        changed = {**metrics, "sql_timeout_s": policy}
        if policy == "missing":
            changed.pop("sql_timeout_s")
        path.write_text(json.dumps(changed))
        with pytest.raises(ValueError):
            selector.summarize(*tune_runs)


def test_legacy_ex_boolean_results_are_supported(tune_runs):
    for step in (0, 511, 1022):
        path = selector.run_dir(*tune_runs, step) / "results.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        for row in rows:
            row["ex"] = row.pop("correct")
        path.write_text("\n".join(json.dumps(row) for row in rows))
    assert selector.summarize(*tune_runs)["selected_step"] == 511


@pytest.mark.parametrize("damage", ["metric", "gold", "conflicting_flags"])
def test_selector_rejects_invalid_scoring_evidence(tune_runs, damage):
    directory = selector.run_dir(*tune_runs, 511)
    if damage == "conflicting_flags":
        path = directory / "results.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        rows[0]["ex"] = not rows[0]["correct"]
        path.write_text("\n".join(json.dumps(row) for row in rows))
    else:
        path = directory / "metrics.json"
        metrics = json.loads(path.read_text())
        metrics["ex" if damage == "metric" else "gold_errors"] = 99.99 if damage == "metric" else 1
        path.write_text(json.dumps(metrics))
    with pytest.raises(ValueError):
        selector.summarize(*tune_runs)


def test_qwen_generated_commands_use_the_qwen_workspace():
    commands = selector.plan("qwen2.5-coder-7b", "run-123", "backups", "adapters")
    assert "--profile huynghiem" in commands
    assert "ayaka-cursor4" not in commands


def test_commands_use_model_run_context_and_selected_dev_checkpoint():
    commands = selector.plan("gemma-4-e4b", "run-123", "backups", "adapters", 1022)
    assert "GPU=L40S SFT_COMPARISON=1" in commands
    assert "--workers 16 --eval-workers 1" in commands
    assert "/adapters/gemma-4-e4b/run-123/checkpoint-1022" in commands
    assert "--split dev" in commands
    assert "--served-model gemma-4-e4b-sft-1022" in commands
    assert "--tag sft-bf16-run-123-0" in commands
    assert "qwen" not in commands
