"""Training subset boundaries, independent of model weights and GPU availability."""

from contextlib import nullcontext
from types import SimpleNamespace

import pytest

pytest.importorskip("numpy")
pytest.importorskip("torch")  # the training modules need the `train` dependency group

import vitext2sql.training.artifacts as training_artifacts
import vitext2sql.training.cli as sft_train
import vitext2sql.training.engine as sft_engine
import vitext2sql.training.evaluation as sft_evaluation
from vitext2sql.training.cli import select_smoke


def candidates(n=200):
    return [
        {
            "id": f"row-{i:03}",
            "db_id": f"db-{i % 11}",
            "meta": {"sql_class": f"class-{i % 5}"},
            "total_tokens": (400, 1800, 5000, 10000)[i % 4] + i,
        }
        for i in range(n)
    ]


def test_smoke_includes_longest_and_every_database_class_length_group():
    rows = candidates()
    chosen = select_smoke(rows)
    assert len(chosen) == 160
    assert len({row["id"] for row in chosen}) == 160
    assert max(rows, key=lambda row: (row["total_tokens"], row["id"])) in chosen
    assert {row["db_id"] for row in chosen} == {row["db_id"] for row in rows}
    assert {row["meta"]["sql_class"] for row in chosen} == {
        row["meta"]["sql_class"] for row in rows
    }
    assert {sum(row["total_tokens"] > edge for edge in (1024, 4096, 8192)) for row in chosen} == {
        0,
        1,
        2,
        3,
    }
    assert [row for row in rows if row in chosen] == chosen


def test_smoke_seed_reproduces_subset_but_does_not_always_pick_same_remaining_rows():
    rows = candidates()
    assert select_smoke(rows, seed=42) == select_smoke(rows, seed=42)
    assert select_smoke(rows, seed=42) != select_smoke(rows, seed=43)


@pytest.mark.parametrize("count", [0, -1, 201])
def test_smoke_rejects_impossible_counts(count):
    with pytest.raises(ValueError, match="count"):
        select_smoke(candidates(), count=count)


def test_smoke_refuses_to_silently_drop_required_database_coverage():
    rows = candidates(30)
    for i, row in enumerate(rows):
        row["db_id"] = str(i)
    with pytest.raises(ValueError, match="cover"):
        select_smoke(rows, count=16)


def test_smoke_rejects_duplicate_ids():
    rows = candidates()
    rows[-1]["id"] = rows[0]["id"]
    with pytest.raises(ValueError, match="Duplicate"):
        select_smoke(rows)


def test_bf16_training_leaves_sql_evaluation_to_vllm(monkeypatch, tmp_path):
    events = []

    class FakeArtifacts:
        def __init__(self, *args, **kwargs):
            pass

        def event(self, *args, **kwargs):
            pass

        def phase(self, *args, **kwargs):
            return nullcontext()

        def close(self):
            pass

    def fake_train_model(*args, **kwargs):
        events.append("training")
        return {"status": "completed"}

    def fake_evaluate_sql(*args, base=False, **kwargs):
        events.append("base_evaluation" if base else "adapter_evaluation")
        return {"status": "completed"}

    attempt = {
        "run_dir": str(tmp_path / "run"),
        "attempt_dir": str(tmp_path / "attempt"),
        "run_id": "run-id",
        "attempt_id": "attempt-id",
        "preflight_duration_s": 0.0,
    }
    monkeypatch.setattr(
        sft_train,
        "prepare_training",
        lambda args: (
            {
                "model_key": "qwen2.5-coder-7b",
                "quantization": None,
                "training": {"max_length": 16},
                "model": {"key": "qwen2.5-coder-7b"},
                "sources": {},
            },
            SimpleNamespace(eos_token_id=2),
            [{}],
            [{}],
            [],
            attempt,
        ),
    )
    monkeypatch.setattr(sft_train, "load_model", lambda *args: object())
    monkeypatch.setattr(sft_train, "record_model_metadata", lambda *args: None)
    monkeypatch.setattr(sft_train, "environment_snapshot", lambda *args: {})
    monkeypatch.setattr(training_artifacts, "TrainingArtifacts", FakeArtifacts)
    monkeypatch.setattr(sft_engine, "train_model", fake_train_model)
    monkeypatch.setattr(sft_evaluation, "evaluate_sql", fake_evaluate_sql)

    result = sft_train.execute(
        SimpleNamespace(
            command="train",
            smoke=False,
            resume_from=None,
            local_files_only=False,
            backup_dir=tmp_path / "backup",
        )
    )

    assert events == ["training"]
    assert result["status"] == "completed"
    assert "base_evaluation" not in result
