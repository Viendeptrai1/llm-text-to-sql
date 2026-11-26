"""Real tiny-Qwen/LoRA CPU tests; no downloaded weights or GPU required."""

import copy
import importlib
import random
import signal
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

from vitext2sql.training.audit import pad_batch

np = pytest.importorskip("numpy")
torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")
peft = pytest.importorskip("peft")

engine = importlib.import_module("vitext2sql.training.engine")


TOKENIZER = SimpleNamespace(pad_token_id=0)


def recipe(*, batch_size=1, accumulation=2, epochs=1):
    return {
        "training": {
            "optim": "adamw_torch",
            "adam_beta1": 0.9,
            "adam_beta2": 0.999,
            "adam_epsilon": 1e-8,
            "learning_rate": 0.002,
            "lr_scheduler_type": "cosine",
            "cosine_num_cycles": 0.5,
            "warmup_ratio": 0.0,
            "weight_decay": 0.01,
            "max_grad_norm": 1e6,
            "num_train_epochs": epochs,
            "per_device_train_batch_size": batch_size,
            "per_device_eval_batch_size": 2,
            "gradient_accumulation_steps": accumulation,
            "world_size": 1,
            "max_length": 64,
            "pad_to_multiple_of": 1,
            "bf16": False,
            "fp16": False,
            "dataloader_drop_last": False,
            "flush_accumulation_at_epoch_end": True,
        },
        "logging": {"eval_steps": 100, "save_steps": 100},
        "seeds": {"seed": 42, "data_seed": 13},
    }


def tiny_model(dropout=0.0):
    torch.manual_seed(7)
    config = transformers.Qwen2Config(
        vocab_size=37,
        hidden_size=16,
        intermediate_size=32,
        num_hidden_layers=1,
        num_attention_heads=2,
        num_key_value_heads=2,
        max_position_embeddings=64,
        attention_dropout=dropout,
        pad_token_id=0,
        eos_token_id=2,
        use_cache=False,
    )
    config._attn_implementation = "sdpa"
    model = transformers.Qwen2ForCausalLM(config)
    return peft.get_peft_model(
        model,
        peft.LoraConfig(
            r=2,
            lora_alpha=4,
            lora_dropout=dropout,
            target_modules=["q_proj", "v_proj"],
            task_type="CAUSAL_LM",
        ),
    )


def records(n=5):
    result = []
    for index in range(n):
        prompt = [3, 4] + [5] * (index % 3)
        target = [10 + index] * (1 + index % 3) + [2]
        ids = prompt + target
        result.append(
            {
                "id": f"sample-{index}",
                "db_id": "tiny-db",
                "features": {
                    "input_ids": ids,
                    "attention_mask": [1] * len(ids),
                    "labels": [-100] * len(prompt) + target,
                },
            }
        )
    return result


def tensor_batch(rows):
    padded = pad_batch([row["features"] for row in rows], 0, pad_to_multiple_of=1, max_length=64)
    return {key: torch.tensor(value, dtype=torch.long) for key, value in padded.items()}


def full_loss(model, batch):
    logits = model(
        input_ids=batch["input_ids"], attention_mask=batch["attention_mask"], use_cache=False
    ).logits
    return torch.nn.functional.cross_entropy(
        logits[:, :-1].float().reshape(-1, logits.shape[-1]),
        batch["labels"][:, 1:].reshape(-1),
        ignore_index=-100,
        reduction="sum",
    )


class MemoryArtifacts:
    """Isolate engine math/cursors; persistence security is tested by its owner."""

    def __init__(self):
        self.steps = []
        self.evals = []
        self.events = []
        self.checkpoints = {}
        self.pinned = []

    @contextmanager
    def phase(self, name):
        yield

    def event(self, name, **fields):
        self.events.append({"name": name, **fields})

    def log_step(self, record):
        self.steps.append(copy.deepcopy(record))

    def log_eval(self, record):
        self.evals.append(copy.deepcopy(record))

    def resources(self):
        return {"cpu_rss_bytes": 0, "disk_free_bytes": 0}

    def save_checkpoint(self, model, optimizer, scheduler, state, *, epoch_end=False):
        path = Path(f"checkpoint-{state['global_step']}")
        if path in self.checkpoints:
            assert self.checkpoints[path]["state"] == state
        else:
            self.checkpoints[path] = {
                "model": copy.deepcopy(model.state_dict()),
                "optimizer": copy.deepcopy(optimizer.state_dict()),
                "scheduler": copy.deepcopy(scheduler.state_dict()),
                "state": copy.deepcopy(state),
                "python_rng": random.getstate(),
                "numpy_rng": copy.deepcopy(np.random.get_state()),
                "torch_rng": torch.get_rng_state().clone(),
            }
        if epoch_end:
            self.pinned.append(path)
        return path

    def load_checkpoint(self, checkpoint, model, optimizer, scheduler):
        saved = self.checkpoints[Path(checkpoint)]
        model.load_state_dict(saved["model"])
        optimizer.load_state_dict(copy.deepcopy(saved["optimizer"]))
        scheduler.load_state_dict(copy.deepcopy(saved["scheduler"]))
        random.setstate(saved["python_rng"])
        np.random.set_state(saved["numpy_rng"])
        torch.set_rng_state(saved["torch_rng"])
        return copy.deepcopy(saved["state"])


def assert_trainable_equal(left, right, *, atol=2e-7):
    for (left_name, left_parameter), (right_name, right_parameter) in zip(
        left.named_parameters(), right.named_parameters(), strict=True
    ):
        assert left_name == right_name
        if left_parameter.requires_grad:
            torch.testing.assert_close(left_parameter, right_parameter, rtol=1e-5, atol=atol)


def test_target_only_logits_match_full_causal_loss_and_gradients():
    model = tiny_model()
    reference = copy.deepcopy(model)
    batch = tensor_batch(records(3))
    requested = []

    def observe(module, args, kwargs):
        requested.append(kwargs["logits_to_keep"].clone())

    hook = model.register_forward_pre_hook(observe, with_kwargs=True)
    loss, count = engine.causal_loss_sum(model, batch)
    hook.remove()
    expected = full_loss(reference, batch)
    assert count == int((batch["labels"][:, 1:] != -100).sum())
    expected_positions = (batch["labels"][:, 1:] != -100).any(dim=0).nonzero().flatten()
    torch.testing.assert_close(requested[0], expected_positions)
    assert requested[0].numel() < batch["input_ids"].shape[1]
    torch.testing.assert_close(loss, expected)
    loss.backward()
    expected.backward()
    for (name, parameter), (other_name, other) in zip(
        model.named_parameters(), reference.named_parameters(), strict=True
    ):
        assert name == other_name
        if parameter.requires_grad:
            torch.testing.assert_close(parameter.grad, other.grad, rtol=1e-5, atol=2e-7)


def test_accumulation_gradient_is_one_token_weighted_full_batch(monkeypatch):
    model = tiny_model()
    reference = copy.deepcopy(model)
    rows = records(2)
    batch = tensor_batch(rows)
    denominator = int((batch["labels"][:, 1:] != -100).sum())
    (full_loss(reference, batch) / denominator).backward()
    expected_gradients = [
        parameter.grad.clone() for parameter in reference.parameters() if parameter.requires_grad
    ]
    original_adamw = torch.optim.AdamW
    optimizers = []

    class CapturingAdamW(original_adamw):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.captured = []
            optimizers.append(self)

        def step(self, closure=None):
            self.captured.append(
                {
                    id(parameter): parameter.grad.clone()
                    for group in self.param_groups
                    for parameter in group["params"]
                    if parameter.grad is not None
                }
            )
            return super().step(closure)

    monkeypatch.setattr(engine.torch.optim, "AdamW", CapturingAdamW)
    artifacts = MemoryArtifacts()
    result = engine.train_model(model, TOKENIZER, rows, rows, recipe(), artifacts)
    assert result["global_step"] == 1
    captured = optimizers[0].captured[0]
    for parameter, gradient in zip(
        (p for p in model.parameters() if p.requires_grad), expected_gradients, strict=True
    ):
        torch.testing.assert_close(captured[id(parameter)], gradient, rtol=2e-5, atol=2e-7)
    assert artifacts.steps[0]["supervised_tokens"] == denominator
    assert artifacts.steps[0]["train_loss"] == pytest.approx(
        artifacts.steps[0]["loss_sum"] / denominator
    )


def test_remainder_flushes_every_record_and_scheduler_uses_original_plan():
    rows = records(5)
    config = recipe(batch_size=2, accumulation=2, epochs=2)
    config["training"]["warmup_ratio"] = 0.25
    config["logging"] = {"eval_steps": 1, "save_steps": 1}
    artifacts = MemoryArtifacts()
    state = engine.train_model(tiny_model(), TOKENIZER, rows, rows[:2], config, artifacts)
    assert state["status"] == "completed"
    assert state["global_step"] == 4
    assert state["microsteps_completed"] == 6
    assert state["samples_completed"] == 10
    assert state["epochs_completed"] == 2
    assert state["epoch_index"] == 2 and state["next_batch_index"] == 0
    assert state["pending_epoch_evaluation"] is False
    assert [row["microbatches"] for row in artifacts.steps] == [2, 1, 2, 1]
    assert [row["samples"] for row in artifacts.steps] == [4, 1, 4, 1]
    for epoch in (0, 1):
        seen = [
            value
            for step in artifacts.steps[epoch * 2 : epoch * 2 + 2]
            for value in step["batch_ids"]
        ]
        assert sorted(seen) == sorted(row["id"] for row in rows)
    assert state["total_input_tokens"] == 2 * sum(len(row["features"]["input_ids"]) for row in rows)
    assert state["total_supervised_tokens"] == 2 * sum(
        sum(value != -100 for value in row["features"]["labels"][1:]) for row in rows
    )
    assert [row["learning_rate_used"] for row in artifacts.steps[:2]] == [0.0, 0.002]
    assert artifacts.steps[-1]["learning_rate_next"] == pytest.approx(0.0)
    assert [row["global_step"] for row in artifacts.evals] == [0, 1, 2, 3, 4]
    assert artifacts.pinned == [Path("checkpoint-2"), Path("checkpoint-4")]
    assert artifacts.steps[0]["gpu_peak_allocated_bytes"] is None
    assert artifacts.steps[0]["gpu_unavailable_reason"] == "CPU float32 diagnostic"
    assert all(row["step_time_s"] > 0 and row["metrics_overhead_s"] >= 0 for row in artifacts.steps)


@pytest.mark.parametrize("boundary", [1, 2])
def test_interrupted_resume_is_identical_with_dropout_and_pending_callback(boundary):
    initial = tiny_model(dropout=0.2)
    continuous = copy.deepcopy(initial)
    resumed = copy.deepcopy(initial)
    rows = records(5)
    config = recipe(batch_size=2, accumulation=2, epochs=2)
    continuous_artifacts = MemoryArtifacts()
    resumed_artifacts = MemoryArtifacts()
    callback_values = {"continuous": [], "resumed": []}

    def callback(which):
        def evaluate(checkpoint, state):
            assert state["pending_epoch_evaluation"] is True
            callback_values[which].append(
                (
                    checkpoint.name,
                    state["global_step"],
                    float(torch.rand(())),
                    random.random(),
                    float(np.random.random()),
                )
            )

        return evaluate

    expected = engine.train_model(
        continuous,
        TOKENIZER,
        rows,
        rows[:2],
        config,
        continuous_artifacts,
        on_epoch=callback("continuous"),
    )
    interrupted = engine.train_model(
        resumed,
        TOKENIZER,
        rows,
        rows[:2],
        config,
        resumed_artifacts,
        on_epoch=callback("resumed"),
        stop_after_step=boundary,
    )
    assert interrupted["status"] == "interrupted"
    assert interrupted["global_step"] == boundary
    assert interrupted["epochs_completed"] == 0
    assert interrupted["pending_epoch_evaluation"] is (boundary == 2)
    # Disturb every RNG and adapter parameter; load must recover actual saved state.
    random.seed(999)
    np.random.seed(999)
    torch.manual_seed(999)
    with torch.no_grad():
        for parameter in resumed.parameters():
            if parameter.requires_grad:
                parameter.add_(1.0)
    actual = engine.train_model(
        resumed,
        TOKENIZER,
        rows,
        rows[:2],
        config,
        resumed_artifacts,
        on_epoch=callback("resumed"),
        resume_from=interrupted["last_checkpoint"],
    )
    assert actual["status"] == "completed"
    for field in (
        "global_step",
        "epoch",
        "epoch_index",
        "next_batch_index",
        "epochs_completed",
        "microsteps_completed",
        "samples_completed",
        "total_input_tokens",
        "total_supervised_tokens",
    ):
        assert actual[field] == expected[field]
    assert callback_values["continuous"] == callback_values["resumed"]
    assert [row["batch_ids"] for row in continuous_artifacts.steps] == [
        row["batch_ids"] for row in resumed_artifacts.steps
    ]
    assert [row["train_loss"] for row in continuous_artifacts.steps] == pytest.approx(
        [row["train_loss"] for row in resumed_artifacts.steps], abs=0.0, rel=0.0
    )
    assert_trainable_equal(continuous, resumed, atol=0.0)


def test_failed_epoch_callback_is_retried_before_advancing_cursor():
    model = tiny_model()
    artifacts = MemoryArtifacts()
    config = recipe(epochs=2)
    rows = records(1)
    calls = []

    def fail_once(checkpoint, state):
        calls.append((checkpoint.name, state["epoch_index"], state["next_batch_index"]))
        if len(calls) == 1:
            raise RuntimeError("SQL evaluation interrupted")

    with pytest.raises(RuntimeError, match="SQL evaluation interrupted"):
        engine.train_model(model, TOKENIZER, rows, rows, config, artifacts, on_epoch=fail_once)
    checkpoint = Path("checkpoint-1")
    assert artifacts.checkpoints[checkpoint]["state"]["pending_epoch_evaluation"] is True
    assert len(artifacts.steps) == 1
    final = engine.train_model(
        model,
        TOKENIZER,
        rows,
        rows,
        config,
        artifacts,
        on_epoch=fail_once,
        resume_from=checkpoint,
    )
    assert calls == [("checkpoint-1", 0, 1), ("checkpoint-1", 0, 1), ("checkpoint-2", 1, 1)]
    assert final["epochs_completed"] == 2
    assert final["samples_completed"] == 2
    assert [step["global_step"] for step in artifacts.steps] == [1, 2]


def test_process_interrupt_is_deferred_until_a_resumable_update():
    model = tiny_model()
    artifacts = MemoryArtifacts()
    previous_handler = signal.getsignal(signal.SIGINT)
    fired = []

    def interrupt_training(module, args):
        if module.training and not fired:
            fired.append(True)
            signal.raise_signal(signal.SIGINT)

    hook = model.register_forward_pre_hook(interrupt_training)
    try:
        result = engine.train_model(model, TOKENIZER, records(5), records(1), recipe(), artifacts)
    finally:
        hook.remove()
    assert signal.getsignal(signal.SIGINT) is previous_handler
    assert result["status"] == "interrupted"
    assert result["global_step"] == 1 and result["next_batch_index"] == 2
    assert result["epochs_completed"] == 0
    saved = artifacts.checkpoints[Path(result["last_checkpoint"])]["state"]
    assert saved["global_step"] == 1 and saved["next_batch_index"] == 2
    assert artifacts.events[-1]["signal"] == signal.SIGINT


@pytest.mark.parametrize("was_training", [True, False])
def test_evaluate_loss_is_token_weighted_and_restores_model_mode(was_training):
    model = tiny_model()
    model.train(was_training)
    rows = records(3)
    batch = tensor_batch(rows)
    with torch.no_grad():
        expected_sum = float(full_loss(model, batch))
    expected_tokens = int((batch["labels"][:, 1:] != -100).sum())
    result = engine.evaluate_loss(model, rows, TOKENIZER, recipe())
    assert result["loss_sum"] == pytest.approx(expected_sum, rel=1e-6)
    assert result["supervised_tokens"] == expected_tokens
    assert result["eval_loss"] == pytest.approx(expected_sum / expected_tokens, rel=1e-6)
    assert result["n"] == len(rows) and result["batches"] == 2
    assert model.training is was_training


def test_allmasked_sample_is_rejected_instead_of_skipped():
    model = tiny_model()
    rows = records(2)
    rows[1]["features"]["labels"] = [-100] * len(rows[1]["features"]["input_ids"])
    batch = tensor_batch(rows[:1])
    batch["labels"].fill_(-100)
    with pytest.raises(ValueError, match="supervised shifted target"):
        engine.causal_loss_sum(model, batch)
    artifacts = MemoryArtifacts()
    with pytest.raises(ValueError, match="Invalid unpadded feature"):
        engine.train_model(model, TOKENIZER, rows, records(1), recipe(), artifacts)
    assert artifacts.steps == [] and artifacts.checkpoints == {}


def test_nonfinite_loss_fails_and_evaluation_restores_mode():
    model = tiny_model()

    def corrupt_logits(module, args, output):
        output.logits = output.logits * float("nan")
        return output

    hook = model.register_forward_hook(corrupt_logits)
    model.train()
    with pytest.raises(FloatingPointError, match="Non-finite"):
        engine.evaluate_loss(model, records(1), TOKENIZER, recipe())
    assert model.training is True
    artifacts = MemoryArtifacts()
    with pytest.raises(FloatingPointError, match="Non-finite"):
        engine.train_model(model, TOKENIZER, records(2), records(1), recipe(), artifacts)
    hook.remove()
    assert artifacts.steps == [] and artifacts.checkpoints == {}
    assert artifacts.events[-1]["exception_type"] == "FloatingPointError"


def test_nonfinite_gradient_fails_before_optimizer_update():
    model = tiny_model()
    before = copy.deepcopy(model)
    parameter = next(parameter for parameter in model.parameters() if parameter.requires_grad)
    hook = parameter.register_hook(lambda gradient: torch.full_like(gradient, float("inf")))
    artifacts = MemoryArtifacts()
    with pytest.raises(FloatingPointError, match="Non-finite trainable gradient"):
        engine.train_model(model, TOKENIZER, records(2), records(1), recipe(), artifacts)
    hook.remove()
    assert artifacts.steps == [] and artifacts.checkpoints == {}
    assert artifacts.events[-1]["global_step"] == 0
    assert sorted(artifacts.events[-1]["batch_ids"]) == ["sample-0", "sample-1"]
    assert_trainable_equal(model, before, atol=0.0)


@pytest.mark.parametrize(
    "field", ["learning_rate", "adam_epsilon", "max_grad_norm", "weight_decay", "warmup_ratio"]
)
def test_nonfinite_hyperparameters_are_rejected(field):
    config = recipe()
    config["training"][field] = float("nan")
    with pytest.raises(ValueError, match="finite"):
        engine.train_model(
            tiny_model(), TOKENIZER, records(1), records(1), config, MemoryArtifacts()
        )


def test_cpu_diagnostic_never_silently_accepts_production_bf16():
    config = recipe()
    config["training"]["bf16"] = True
    with pytest.raises(ValueError, match="no CPU fallback"):
        engine.train_model(
            tiny_model(), TOKENIZER, records(1), records(1), config, MemoryArtifacts()
        )


def test_resume_rejects_changed_sampler_schedule():
    model = tiny_model()
    config = recipe(epochs=2)
    artifacts = MemoryArtifacts()
    interrupted = engine.train_model(
        model,
        TOKENIZER,
        records(5),
        records(1),
        config,
        artifacts,
        stop_after_step=1,
    )
    config["training"]["gradient_accumulation_steps"] = 3
    with pytest.raises(ValueError, match="schedule or sampler"):
        engine.train_model(
            model,
            TOKENIZER,
            records(5),
            records(1),
            config,
            artifacts,
            resume_from=interrupted["last_checkpoint"],
        )


def test_interrupt_during_epoch_generation_stops_immediately_and_keeps_callback_pending():
    model = tiny_model()
    artifacts = MemoryArtifacts()
    config = recipe(accumulation=1)

    def interrupted_evaluation(checkpoint, state):
        signal.raise_signal(signal.SIGINT)

    with pytest.raises(KeyboardInterrupt):
        engine.train_model(
            model,
            TOKENIZER,
            records(1),
            records(1),
            config,
            artifacts,
            on_epoch=interrupted_evaluation,
        )
    checkpoint = Path("checkpoint-1")
    assert artifacts.checkpoints[checkpoint]["state"]["pending_epoch_evaluation"] is True
    resumed = engine.train_model(
        tiny_model(),
        TOKENIZER,
        records(1),
        records(1),
        config,
        artifacts,
        resume_from=checkpoint,
    )
    assert resumed["status"] == "completed"
    assert resumed["global_step"] == 1
    assert resumed["epochs_completed"] == 1
