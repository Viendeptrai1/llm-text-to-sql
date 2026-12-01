"""Real tiny-Qwen/PEFT artifact round trips; no model downloads or GPU required."""

import hashlib
import importlib
import json
import random
from pathlib import Path

import pytest

from vitext2sql.training import metadata as metadata

torch = pytest.importorskip("torch")
np = pytest.importorskip("numpy")
peft = pytest.importorskip("peft")
pytest.importorskip("tensorboard")
tokenizers = pytest.importorskip("tokenizers")
transformers = pytest.importorskip("transformers")
LoraConfig = peft.LoraConfig
get_peft_model = peft.get_peft_model
get_peft_model_state_dict = peft.get_peft_model_state_dict
Tokenizer = tokenizers.Tokenizer
WordLevel = tokenizers.models.WordLevel
PreTrainedTokenizerFast = transformers.PreTrainedTokenizerFast
Qwen2Config = transformers.Qwen2Config
Qwen2ForCausalLM = transformers.Qwen2ForCausalLM
TrainingArtifacts = importlib.import_module("vitext2sql.training.artifacts").TrainingArtifacts


TEMPLATE = "{% for message in messages %}{{ message['content'] }}{% endfor %}"


def make_model(base_path):
    base = Qwen2ForCausalLM(
        Qwen2Config(
            vocab_size=16,
            hidden_size=16,
            intermediate_size=32,
            num_hidden_layers=1,
            num_attention_heads=2,
            num_key_value_heads=2,
            max_position_embeddings=64,
            attention_dropout=0.0,
            use_cache=False,
            _name_or_path=str(base_path),
        )
    )
    base.save_pretrained(base_path)
    return get_peft_model(
        base,
        LoraConfig(
            r=2,
            lora_alpha=4,
            lora_dropout=0.0,
            target_modules=["q_proj", "v_proj"],
            bias="none",
            task_type="CAUSAL_LM",
        ),
    )


def make_optimizer(model):
    optimizer = torch.optim.AdamW(
        [parameter for parameter in model.parameters() if parameter.requires_grad], lr=0.01
    )
    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: max(0.1, 1 - step / 10))
    return optimizer, scheduler


def update(model, optimizer, scheduler):
    model.train()
    optimizer.zero_grad(set_to_none=True)
    tokens = torch.tensor([[3, 4, 5, 6]])
    model(input_ids=tokens, labels=tokens).loss.backward()
    optimizer.step()
    scheduler.step()
    optimizer.zero_grad(set_to_none=True)


def state(step, **fields):
    return {
        "global_step": step,
        "epoch": step / 10,
        "epoch_index": 0,
        "next_batch_index": step * 2,
        "microsteps_completed": step * 2,
        "samples_completed": step * 2,
        "total_input_tokens": step * 8,
        "total_supervised_tokens": step * 6,
        "pending_epoch_evaluation": False,
        **fields,
    }


@pytest.fixture
def stack(tmp_path):
    python_rng, numpy_rng, torch_rng = (
        random.getstate(),
        np.random.get_state(),
        torch.get_rng_state(),
    )
    tokenizer = PreTrainedTokenizerFast(
        tokenizer_object=Tokenizer(
            WordLevel(
                {"[UNK]": 0, "[PAD]": 1, "[EOS]": 2, **{str(i): i for i in range(3, 16)}},
                unk_token="[UNK]",
            )
        ),
        unk_token="[UNK]",
        pad_token="[PAD]",
        eos_token="[EOS]",
        chat_template=TEMPLATE,
    )
    config = {
        "model": {"hf_id": str(tmp_path / "base")},
        "lora": {
            "r": 2,
            "lora_alpha": 4,
            "lora_dropout": 0.0,
            "target_modules": ["q_proj", "v_proj"],
            "bias": "none",
            "task_type": "CAUSAL_LM",
        },
        "logging": {"tensorboard_steps": 10, "logging_first_step": True},
    }
    inputs = {
        "config": config,
        "data": {
            "fingerprint": "fixture",
            "tokenizer": {
                "chat_template_sha256": hashlib.sha256(
                    json.dumps(TEMPLATE, ensure_ascii=False, sort_keys=True).encode()
                ).hexdigest()
            },
        },
        "code": {"status": "verified", "dirty": False, "git_commit": "a" * 40},
        "environment": {"device": "cpu"},
    }
    attempt = metadata.create_attempt(tmp_path / "runs", inputs, [])
    artifacts = TrainingArtifacts(
        Path(attempt["run_dir"]),
        Path(attempt["attempt_dir"]),
        tmp_path / "external-backup",
        tokenizer,
        config,
    )
    model = make_model(tmp_path / "base")
    optimizer, scheduler = make_optimizer(model)
    yield artifacts, model, optimizer, scheduler
    artifacts.close()
    random.setstate(python_rng)
    np.random.set_state(numpy_rng)
    torch.set_rng_state(torch_rng)


def assert_state_equal(left, right):
    if isinstance(left, torch.Tensor):
        torch.testing.assert_close(left, right, rtol=0, atol=0)
    elif isinstance(left, dict):
        assert left.keys() == right.keys()
        for key in left:
            assert_state_equal(left[key], right[key])
    elif isinstance(left, (tuple, list)):
        assert len(left) == len(right)
        for first, second in zip(left, right, strict=True):
            assert_state_equal(first, second)
    else:
        assert left == right


def journal(artifacts):
    return [
        json.loads(line)
        for line in (artifacts.run_dir / "inventory" / "checkpoints.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]


def test_complete_checkpoint_restores_adapter_optimizer_scheduler_cursor_and_all_cpu_rng(
    stack, monkeypatch
):
    artifacts, model, optimizer, scheduler = stack
    update(model, optimizer, scheduler)
    random.seed(712)
    np.random.seed(713)
    torch.manual_seed(714)
    expected_adapter = {
        name: tensor.detach().clone() for name, tensor in get_peft_model_state_dict(model).items()
    }
    checkpoint = artifacts.save_checkpoint(model, optimizer, scheduler, state(1))
    expected_rng = (random.random(), np.random.rand(), torch.rand(4))
    expected_optimizer = torch.load(checkpoint / "optimizer.pt", weights_only=True)
    expected_scheduler = torch.load(checkpoint / "scheduler.pt", weights_only=True)
    update(model, optimizer, scheduler)
    random.random()
    np.random.rand()
    torch.rand(10)
    real_load = torch.load
    observed_loads = []

    def guarded_load(*args, **kwargs):
        observed_loads.append(kwargs.get("weights_only"))
        return real_load(*args, **kwargs)

    monkeypatch.setattr(torch, "load", guarded_load)
    restored = artifacts.load_checkpoint(checkpoint, model, optimizer, scheduler)
    assert restored == state(1)
    assert observed_loads == [True, True, True]
    assert_state_equal(get_peft_model_state_dict(model), expected_adapter)
    assert_state_equal(optimizer.state_dict(), expected_optimizer)
    assert_state_equal(scheduler.state_dict(), expected_scheduler)
    assert optimizer.param_groups[0]["lr"] == expected_scheduler["_last_lr"][0]
    assert random.random() == expected_rng[0]
    assert np.random.rand() == expected_rng[1]
    torch.testing.assert_close(torch.rand(4), expected_rng[2], rtol=0, atol=0)
    row = journal(artifacts)[-1]
    backup = Path(row["backup"])
    assert row["backup_verified"] is True
    assert backup != checkpoint
    assert {file.name: file.read_bytes() for file in backup.iterdir()} == {
        file.name: file.read_bytes() for file in checkpoint.iterdir()
    }


@pytest.mark.parametrize("damage", ["missing", "tamper", "manifest", "foreign"])
def test_damaged_checkpoint_rejected_before_any_torch_deserialization(stack, monkeypatch, damage):
    artifacts, model, optimizer, scheduler = stack
    checkpoint = artifacts.save_checkpoint(model, optimizer, scheduler, state(1))
    if damage == "missing":
        (checkpoint / "scheduler.pt").unlink()
    elif damage == "tamper":
        with (checkpoint / "optimizer.pt").open("ab") as stream:
            stream.write(b"tampered")
    else:
        path = checkpoint / "checkpoint_manifest.json"
        manifest = json.loads(path.read_text())
        manifest["inventory_sha256" if damage == "manifest" else "run_id"] = "foreign"
        path.write_text(json.dumps(manifest))

    def forbidden_load(*args, **kwargs):
        pytest.fail("Corrupted checkpoint reached torch.load")

    monkeypatch.setattr(torch, "load", forbidden_load)
    with pytest.raises(metadata.MetadataError):
        artifacts.load_checkpoint(checkpoint, model, optimizer, scheduler)
    with pytest.raises(metadata.MetadataError):
        artifacts.reload_adapter(checkpoint, model)


def test_same_step_pin_is_idempotent_but_different_cursor_never_overwrites(stack):
    artifacts, model, optimizer, scheduler = stack
    checkpoint = artifacts.save_checkpoint(model, optimizer, scheduler, state(1))
    manifest = (checkpoint / "checkpoint_manifest.json").read_bytes()
    assert (
        artifacts.save_checkpoint(model, optimizer, scheduler, state(1), epoch_end=True)
        == checkpoint
    )
    assert (checkpoint / "checkpoint_manifest.json").read_bytes() == manifest
    assert journal(artifacts)[-1]["epoch_pinned"] is True
    with pytest.raises(metadata.MetadataError, match="different trainer state"):
        artifacts.save_checkpoint(model, optimizer, scheduler, state(1, next_batch_index=4))
    assert (checkpoint / "checkpoint_manifest.json").read_bytes() == manifest


def test_retention_keeps_two_latest_plus_epoch_pins_and_all_external_backups(stack):
    artifacts, model, optimizer, scheduler = stack
    paths = [
        artifacts.save_checkpoint(model, optimizer, scheduler, state(step), epoch_end=step == 1)
        for step in range(1, 6)
    ]
    assert [path.exists() for path in paths] == [True, False, False, True, True]
    complete_rows = [row for row in journal(artifacts) if row["status"] == "complete"]
    assert all(Path(row["backup"]).is_dir() for row in complete_rows)
    deleted = [row for row in journal(artifacts) if row["status"] == "deleted"]
    assert {row["checkpoint"] for row in deleted} == {"checkpoint-2", "checkpoint-3"}


def test_unowned_directory_never_deleted_by_retention(stack):
    artifacts, model, optimizer, scheduler = stack
    foreign = artifacts.run_dir / "checkpoints" / "checkpoint-0"
    foreign.mkdir()
    (foreign / "user-file").write_text("keep")
    for step in range(1, 5):
        artifacts.save_checkpoint(model, optimizer, scheduler, state(step))
    assert (foreign / "user-file").read_text() == "keep"


def test_corrupt_backup_blocks_success_and_retention(stack):
    artifacts, model, optimizer, scheduler = stack
    checkpoint = artifacts.save_checkpoint(model, optimizer, scheduler, state(1))
    backup = Path(journal(artifacts)[-1]["backup"])
    (backup / "optimizer.pt").write_bytes(b"corrupt backup")
    with pytest.raises(metadata.MetadataError, match="backup verification"):
        artifacts.save_checkpoint(model, optimizer, scheduler, state(1), epoch_end=True)
    assert checkpoint.is_dir()
    assert journal(artifacts)[-1]["epoch_pinned"] is False


def test_failed_external_backup_leaves_complete_local_checkpoint_for_safe_retry(stack, monkeypatch):
    artifacts, model, optimizer, scheduler = stack
    import vitext2sql.training.artifacts as module

    copytree = module.shutil.copytree

    def fail_copy(*args, **kwargs):
        raise OSError("credential-bearing text should never be logged")

    monkeypatch.setattr(module.shutil, "copytree", fail_copy)
    with pytest.raises(OSError):
        artifacts.save_checkpoint(model, optimizer, scheduler, state(1))
    checkpoint = artifacts.run_dir / "checkpoints" / "checkpoint-1"
    assert (checkpoint / "checkpoint_manifest.json").is_file()
    assert not (artifacts.run_dir / "inventory" / "checkpoints.jsonl").exists()
    monkeypatch.setattr(module.shutil, "copytree", copytree)
    assert artifacts.save_checkpoint(model, optimizer, scheduler, state(1)) == checkpoint
    assert journal(artifacts)[-1]["backup_verified"] is True
    assert not list(checkpoint.parent.glob(".checkpoint-*"))


def test_adapter_reload_really_restores_saved_tensors(stack):
    artifacts, model, optimizer, scheduler = stack
    update(model, optimizer, scheduler)
    checkpoint = artifacts.save_checkpoint(model, optimizer, scheduler, state(1))
    expected = {name: tensor.clone() for name, tensor in get_peft_model_state_dict(model).items()}
    with torch.no_grad():
        for parameter in model.parameters():
            if parameter.requires_grad:
                parameter.add_(3)
    artifacts.reload_adapter(checkpoint, model)
    assert_state_equal(expected, get_peft_model_state_dict(model))


def test_attempt_logs_have_real_tensorboard_scalars_and_no_raw_exception_text(stack):
    artifacts, _, _, _ = stack
    from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

    with artifacts.phase("save"):
        artifacts.log_step(
            {
                "global_step": 1,
                "loss": 0.75,
                "gradient_norm": float("nan"),
                "resources": artifacts.resources(),
            }
        )
    artifacts.log_eval({"global_step": 1, "eval_loss": 0.5, "n": 2})
    with pytest.raises(RuntimeError):
        with artifacts.phase("failure"):
            raise RuntimeError("https://user:secret@example.invalid?token=private")
    artifacts.event("exception", error=ValueError("secret"), api_key="private")
    artifacts.close()
    for name in ("train_metrics.csv", "tune_loss.csv", "summary.json"):
        source = artifacts.attempt_dir / name
        backup = artifacts._backup.parent / "attempts" / artifacts.attempt_id / name
        assert source.is_file()
        assert backup.read_bytes() == source.read_bytes()
    steps = [
        json.loads(line)
        for line in (artifacts.attempt_dir / "steps.jsonl").read_text().splitlines()
    ]
    assert steps[0]["gradient_norm"] is None
    assert "gradient_norm" in steps[0]["nonfinite_fields"]
    assert steps[0]["resources"]["disk_free_bytes"] > 0
    assert steps[0]["resources"]["cpu_rss_bytes"] > 0
    for filename in ("steps.jsonl", "events.jsonl", "eval_loss.jsonl"):
        text = (artifacts.attempt_dir / filename).read_text()
        assert "private" not in text and "secret" not in text and "NaN" not in text
        for line in text.splitlines():
            record = json.loads(line)
            assert record["utc"].endswith("Z")
            assert record["run_id"] == artifacts.run_dir.name
            assert record["attempt_id"] == artifacts.attempt_dir.name
    accumulator = EventAccumulator(str(artifacts.attempt_dir / "tensorboard")).Reload()
    assert accumulator.Scalars("train/loss")[0].value == 0.75
    assert accumulator.Scalars("eval/eval_loss")[0].value == 0.5
    assert "train/gradient_norm" not in accumulator.Tags()["scalars"]


def test_nonfinite_trainer_state_is_rejected_without_publishing_checkpoint(stack):
    artifacts, model, optimizer, scheduler = stack
    with pytest.raises(metadata.MetadataError, match="finite"):
        artifacts.save_checkpoint(model, optimizer, scheduler, state(1, epoch=float("nan")))
    assert not (artifacts.run_dir / "checkpoints" / "checkpoint-1").exists()


def test_report_failure_still_backs_up_raw_logs_and_closes_writer(stack, monkeypatch):
    from vitext2sql.training import reporting

    artifacts, _, _, _ = stack
    artifacts.event("marker_before_close")

    def fail_report(path):
        raise OSError("report failed")

    monkeypatch.setattr(reporting, "export_attempt_metrics", fail_report)
    with pytest.raises(OSError, match="report failed"):
        artifacts.close()
    assert artifacts._closed is True
    backup = artifacts._backup.parent / "attempts" / artifacts.attempt_id / "events.jsonl"
    rows = [json.loads(line) for line in backup.read_text().splitlines()]
    assert any(row["event"] == "marker_before_close" for row in rows)
    assert rows[-1]["event"] == "attempt_closed"


class UnsafeOptimizerPayload:
    def __reduce__(self):
        return eval, ("123",)


def test_even_manifest_bound_pickle_globals_are_rejected_by_weights_only(stack):
    import pickle

    artifacts, model, optimizer, scheduler = stack
    checkpoint = artifacts.save_checkpoint(model, optimizer, scheduler, state(1))
    # Model an inventory-authorized but unsafe serialization. Hash validation is
    # not a replacement for PyTorch's restricted unpickler.
    torch.save(UnsafeOptimizerPayload(), checkpoint / "optimizer.pt")
    (checkpoint / "checkpoint_manifest.json").unlink()
    metadata.write_checkpoint_manifest(artifacts.run_dir, checkpoint)
    with pytest.raises(pickle.UnpicklingError, match="Weights only load failed"):
        artifacts.load_checkpoint(checkpoint, model, optimizer, scheduler)


def test_external_backup_restores_run_identity_logs_and_optimizer_after_runtime_loss(stack):
    import shutil

    artifacts, model, optimizer, scheduler = stack
    update(model, optimizer, scheduler)
    artifacts.log_step({"global_step": 1, "train_loss": 0.5})
    checkpoint = artifacts.save_checkpoint(model, optimizer, scheduler, state(1), epoch_end=True)
    expected = {key: value.clone() for key, value in get_peft_model_state_dict(model).items()}
    backup_run = artifacts._backup.parent
    run_dir = artifacts.run_dir
    config = artifacts.config
    tokenizer = artifacts.tokenizer
    artifacts.close()
    shutil.rmtree(run_dir)
    shutil.copytree(backup_run, run_dir)
    recovered = metadata._load_run(run_dir)
    assert recovered["run_id"] == artifacts.run_id
    assert json.loads((artifacts.attempt_dir / "steps.jsonl").read_text())["train_loss"] == 0.5
    attempt = metadata.create_attempt(
        run_dir.parent,
        {key: recovered[key] for key in ("code", "data", "config")}
        | {"environment": {"device": "cpu"}},
        [],
        run_dir=run_dir,
        resume_from=checkpoint,
    )
    base = Qwen2ForCausalLM.from_pretrained(config["model"]["hf_id"], local_files_only=True)
    replacement = get_peft_model(base, LoraConfig(**config["lora"]))
    restored_optimizer, restored_scheduler = make_optimizer(replacement)
    resumed = TrainingArtifacts(
        run_dir, Path(attempt["attempt_dir"]), backup_run.parent, tokenizer, config
    )
    try:
        actual = resumed.load_checkpoint(
            checkpoint, replacement, restored_optimizer, restored_scheduler
        )
        assert actual == state(1)
        assert_state_equal(get_peft_model_state_dict(replacement), expected)
        assert_state_equal(restored_optimizer.state_dict(), optimizer.state_dict())
        assert restored_scheduler.state_dict() == scheduler.state_dict()
    finally:
        resumed.close()


def with_persistence_hook(artifacts, callback):
    artifacts.close()
    return TrainingArtifacts(
        artifacts.run_dir,
        artifacts.attempt_dir,
        artifacts._backup.parent.parent,
        artifacts.tokenizer,
        artifacts.config,
        sync_callback=callback,
    )


def test_provider_commit_failure_preserves_checkpoints_and_never_records_success(stack):
    artifacts, model, optimizer, scheduler = stack
    first = artifacts.save_checkpoint(model, optimizer, scheduler, state(1))
    second = artifacts.save_checkpoint(model, optimizer, scheduler, state(2))
    failing = False
    calls = []

    def commit():
        calls.append("provider_commit")
        if failing:
            raise OSError("volume commit failed")

    hooked = with_persistence_hook(artifacts, commit)
    try:
        failing = True
        with pytest.raises(OSError, match="volume commit failed"):
            hooked.save_checkpoint(model, optimizer, scheduler, state(3))
        assert calls
        assert first.is_dir() and second.is_dir()
        third = hooked.run_dir / "checkpoints/checkpoint-3"
        assert third.is_dir()
        assert metadata._verify_checkpoint(hooked.run_dir, third, hooked._run)
        assert not any(
            row["global_step"] == 3 and row["status"] == "complete" for row in journal(hooked)
        )
        failing = False
        assert hooked.save_checkpoint(model, optimizer, scheduler, state(3)) == third
        assert not first.exists()
        assert journal(hooked)[-1]["status"] == "deleted"
    finally:
        failing = False
        hooked.close()


def test_checkpoint_complete_marker_commit_failure_blocks_retention(stack):
    artifacts, model, optimizer, scheduler = stack
    first = artifacts.save_checkpoint(model, optimizer, scheduler, state(1))
    artifacts.save_checkpoint(model, optimizer, scheduler, state(2))
    fail_complete = True

    def commit():
        entries = artifacts._entries()
        if fail_complete and entries.get("checkpoint-3", {}).get("status") == "complete":
            raise OSError("cannot publish completion metadata")

    hooked = with_persistence_hook(artifacts, commit)
    try:
        with pytest.raises(OSError, match="completion metadata"):
            hooked.save_checkpoint(model, optimizer, scheduler, state(3))
        assert first.is_dir()
        assert hooked._entries()["checkpoint-3"]["status"] == "persistence_failed"
        backup_journal = hooked._backup.parent / "inventory/checkpoints.jsonl"
        backup_rows = [json.loads(line) for line in backup_journal.read_text().splitlines()]
        assert backup_rows[-1]["status"] == "persistence_failed"
    finally:
        fail_complete = False
        hooked.close()


def test_real_provider_hook_makes_verified_backup_durable_before_retention(stack, tmp_path):
    import shutil

    artifacts, model, optimizer, scheduler = stack
    durable_backup = tmp_path / "provider-backups"
    durable_output = tmp_path / "provider-outputs"
    observed = []

    def commit():
        backup_run = artifacts._backup.parent
        shutil.copytree(backup_run, durable_backup, dirs_exist_ok=True)
        shutil.copytree(artifacts.run_dir, durable_output, dirs_exist_ok=True)
        for checkpoint in artifacts._checkpoints.glob("checkpoint-*"):
            if not (backup_run / "checkpoints" / checkpoint.name).exists():
                continue
            durable = durable_backup / "checkpoints" / checkpoint.name
            assert metadata._inventory(durable) == metadata._inventory(checkpoint)
            if checkpoint.name == "checkpoint-3" and not observed:
                assert (artifacts._checkpoints / "checkpoint-1").exists()
                observed.append("checkpoint-3-durable-before-retention")

    hooked = with_persistence_hook(artifacts, commit)
    try:
        for step in (1, 2, 3):
            hooked.save_checkpoint(model, optimizer, scheduler, state(step))
        assert observed
        assert not (hooked._checkpoints / "checkpoint-1").exists()
        for step in (1, 2, 3):
            checkpoint = durable_backup / "checkpoints" / f"checkpoint-{step}"
            assert (checkpoint / "checkpoint_manifest.json").is_file()
            assert (checkpoint / "optimizer.pt").is_file()
        assert (durable_output / "inventory/checkpoints.jsonl").is_file()
    finally:
        hooked.close()
