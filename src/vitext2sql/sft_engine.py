"""Single-device SFT with target-token-normalized updates and resumable cursors.

The caller supplies an already prepared causal LM/PEFT model. Production uses
CUDA bf16; CPU float32 is an explicit library diagnostic, never a GPU fallback.
"""

import math
import random
import signal
import threading
import time
from contextlib import contextmanager, nullcontext
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from .prepare_run import resolve_schedule
from .sft_audit import pad_batch


def _positive_integer(value, name):
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _device(model, config):
    try:
        device = next(model.parameters()).device
    except StopIteration as exc:
        raise ValueError("The model has no parameters") from exc
    train = config["training"]
    if train.get("fp16", False):
        raise ValueError("fp16 training is not supported")
    if device.type == "cpu":
        if train.get("bf16", False):
            raise ValueError("bf16 production training requires CUDA; no CPU fallback")
        if any(p.is_floating_point() and p.dtype != torch.float32 for p in model.parameters()):
            raise ValueError("CPU diagnostics require a float32 model")
    elif device.type == "cuda":
        if not train.get("bf16", False) or not torch.cuda.is_bf16_supported():
            raise ValueError("CUDA training requires bf16 support and training.bf16=true")
    else:
        raise ValueError("Only CUDA bf16 or explicit CPU float32 diagnostics are supported")
    if any(p.device != device for p in model.parameters()):
        raise ValueError("The SFT engine requires the model on one device")
    return device


def _autocast(device):
    return torch.autocast("cuda", dtype=torch.bfloat16) if device.type == "cuda" else nullcontext()


def _synchronize(device):
    if device.type == "cuda":
        torch.cuda.synchronize(device)


def _gpu_memory(device):
    return {
        "gpu_allocated_bytes": torch.cuda.memory_allocated(device)
        if device.type == "cuda"
        else None,
        "gpu_reserved_bytes": torch.cuda.memory_reserved(device) if device.type == "cuda" else None,
        "gpu_peak_allocated_bytes": torch.cuda.max_memory_allocated(device)
        if device.type == "cuda"
        else None,
        "gpu_peak_reserved_bytes": torch.cuda.max_memory_reserved(device)
        if device.type == "cuda"
        else None,
        "gpu_unavailable_reason": None if device.type == "cuda" else "CPU float32 diagnostic",
    }


def _batch(rows, tokenizer, train):
    padded = pad_batch(
        [row["features"] for row in rows],
        tokenizer.pad_token_id,
        pad_to_multiple_of=train["pad_to_multiple_of"],
        max_length=train["max_length"],
    )
    tensors = {key: torch.tensor(value, dtype=torch.long) for key, value in padded.items()}
    targets = int((tensors["labels"][:, 1:] != -100).sum().item())
    return tensors, targets


def causal_loss_sum(model, batch):
    """Return summed shifted CE and its token count without prompt-position logits.

    ``batch`` contains unshifted labels. Keep labels on CPU so selecting prediction
    positions never synchronizes a full labels tensor from the GPU. The union of
    supervised positions supports variable target/prompt lengths within a batch.
    """
    labels = batch["labels"]
    if labels.device.type != "cpu" or labels.ndim != 2:
        raise ValueError("Causal loss requires two-dimensional CPU labels")
    if batch["input_ids"].shape != labels.shape or batch["attention_mask"].shape != labels.shape:
        raise ValueError("Input, attention and label shapes must match")
    supervised = labels[:, 1:] != -100
    counts = supervised.sum(dim=1)
    if bool((counts == 0).any().item()):
        raise ValueError("Every sample must contain a supervised shifted target")
    positions = supervised.any(dim=0).nonzero(as_tuple=False).flatten()
    device = next(model.parameters()).device
    outputs = model(
        input_ids=batch["input_ids"].to(device),
        attention_mask=batch["attention_mask"].to(device),
        use_cache=False,
        logits_to_keep=positions.to(device),
        return_dict=True,
    )
    logits = outputs.logits
    if logits.ndim != 3 or logits.shape[:2] != (labels.shape[0], positions.numel()):
        raise ValueError("The model must implement tensor-valued logits_to_keep")
    targets = labels[:, positions + 1].to(device)
    loss = F.cross_entropy(
        logits.float().reshape(-1, logits.shape[-1]),
        targets.reshape(-1),
        ignore_index=-100,
        reduction="sum",
    )
    if not bool(torch.isfinite(loss).item()):
        raise FloatingPointError("Non-finite target-token cross entropy")
    return loss, int(counts.sum().item())


def evaluate_loss(model, records, tokenizer, config):
    """Evaluate every record, weighting NLL by supervised tokens, not samples."""
    if not len(records):
        raise ValueError("Tune loss requires a nonempty record sequence")
    train = config["training"]
    batch_size = _positive_integer(train["per_device_eval_batch_size"], "eval batch size")
    device = _device(model, config)
    was_training = model.training
    _synchronize(device)
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)
    started = time.perf_counter()
    loss_sum = 0.0
    tokens = input_tokens = batches = 0
    model.eval()
    try:
        with torch.no_grad():
            for start in range(0, len(records), batch_size):
                rows = [
                    records[index] for index in range(start, min(start + batch_size, len(records)))
                ]
                batch, count = _batch(rows, tokenizer, train)
                with _autocast(device):
                    loss, actual_count = causal_loss_sum(model, batch)
                if actual_count != count:
                    raise RuntimeError("Target-token accounting changed during evaluation")
                loss_sum += float(loss.item())
                if not math.isfinite(loss_sum):
                    raise FloatingPointError("Non-finite accumulated tune loss")
                tokens += count
                input_tokens += int(batch["attention_mask"].sum().item())
                batches += 1
        _synchronize(device)
    finally:
        model.train(was_training)
    duration = time.perf_counter() - started
    return {
        "loss_sum": loss_sum,
        "supervised_tokens": tokens,
        "eval_loss": loss_sum / tokens,
        "n": len(records),
        "batches": batches,
        "input_tokens": input_tokens,
        "duration_s": duration,
        "supervised_tokens_per_second": tokens / duration if duration else None,
        **_gpu_memory(device),
    }


def _optimizer(model, train):
    decay, no_decay = [], []
    for name, parameter in model.named_parameters():
        if not parameter.requires_grad:
            continue
        destination = (
            no_decay if parameter.ndim < 2 or "bias" in name or "norm" in name.lower() else decay
        )
        destination.append(parameter)
    if not decay and not no_decay:
        raise ValueError("The supplied model has no trainable parameters")
    groups = []
    if decay:
        groups.append({"params": decay, "weight_decay": train["weight_decay"]})
    if no_decay:
        groups.append({"params": no_decay, "weight_decay": 0.0})
    return torch.optim.AdamW(
        groups,
        lr=train["learning_rate"],
        betas=(train["adam_beta1"], train["adam_beta2"]),
        eps=train["adam_epsilon"],
    )


def _scheduler(optimizer, schedule, train):
    total, warmup = schedule["total_optimizer_updates"], schedule["warmup_steps"]

    def multiplier(step):
        if step < warmup:
            return step / max(1, warmup)
        progress = (step - warmup) / max(1, total - warmup)
        return max(
            0.0, 0.5 * (1.0 + math.cos(2.0 * math.pi * train["cosine_num_cycles"] * progress))
        )

    return torch.optim.lr_scheduler.LambdaLR(optimizer, multiplier)


@contextmanager
def _deferred_interrupts():
    """Turn process interrupts into a checkpoint at the next complete update."""
    interrupted = {"signal": None, "defer": True}
    previous = {}

    def request_stop(signum, frame):
        interrupted["signal"] = signum
        if not interrupted["defer"]:
            raise KeyboardInterrupt

    if threading.current_thread() is threading.main_thread():
        for signum in (signal.SIGINT, signal.SIGTERM):
            previous[signum] = signal.signal(signum, request_stop)
    try:
        yield interrupted
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)


def _validate_resume(state, signature, schedule):
    if state.get("training_signature") != signature or state.get("schedule") != schedule:
        raise ValueError("Checkpoint training schedule or sampler does not match this run")
    for name in (
        "global_step",
        "epoch_index",
        "next_batch_index",
        "microsteps_completed",
        "samples_completed",
        "total_input_tokens",
        "total_supervised_tokens",
        "epochs_completed",
    ):
        if type(state.get(name)) is not int or state[name] < 0:
            raise ValueError(f"Invalid checkpoint counter: {name}")
    epoch, cursor = state["epoch_index"], state["next_batch_index"]
    microsteps = schedule["microsteps_per_epoch"]
    if epoch > signature["num_train_epochs"] or cursor > microsteps:
        raise ValueError("Checkpoint cursor exceeds the original training schedule")
    if epoch == signature["num_train_epochs"] and cursor:
        raise ValueError("Completed checkpoint must have a zero microbatch cursor")
    if cursor % signature["gradient_accumulation_steps"] and cursor != microsteps:
        raise ValueError("Checkpoint cursor is not an optimizer-update boundary")
    if bool(state.get("pending_epoch_evaluation")) != (cursor == microsteps):
        raise ValueError("Checkpoint epoch callback and microbatch cursor disagree")
    expected_steps = epoch * schedule["optimizer_updates_per_epoch"] + math.ceil(
        cursor / signature["gradient_accumulation_steps"]
    )
    expected_samples = epoch * schedule["train_samples"] + min(
        cursor * signature["batch_size"], schedule["train_samples"]
    )
    if (
        state["global_step"] != expected_steps
        or state["microsteps_completed"] != epoch * microsteps + cursor
        or state["samples_completed"] != expected_samples
        or state["epochs_completed"] != epoch
    ):
        raise ValueError("Checkpoint counters do not describe its resumable data cursor")


def train_model(
    model,
    tokenizer,
    train_records,
    tune_records,
    config,
    artifacts,
    *,
    on_epoch=None,
    resume_from=None,
    stop_after_step=None,
):
    """Train the supplied real model, checkpointing only complete optimizer updates.

    ``stop_after_step`` is an absolute diagnostic interruption boundary. It never
    shortens the planned scheduler or treats a partial epoch as completed.
    """
    train, logging = config["training"], config["logging"]
    if not len(train_records) or not len(tune_records):
        raise ValueError("Train and tune record sequences must both be nonempty")
    for key in ("num_train_epochs", "per_device_train_batch_size", "gradient_accumulation_steps"):
        _positive_integer(train[key], f"training.{key}")
    if train.get("world_size", 1) != 1:
        raise ValueError("The SFT engine supports world_size=1 only")
    if train.get("dataloader_drop_last", False) or not train.get(
        "flush_accumulation_at_epoch_end", True
    ):
        raise ValueError("Dropping records or unflushed accumulation is forbidden")
    if (
        train.get("optim", "adamw_torch") != "adamw_torch"
        or train.get("lr_scheduler_type", "cosine") != "cosine"
    ):
        raise ValueError("Only AdamW and the planned cosine scheduler are supported")
    for key in ("eval_steps", "save_steps"):
        _positive_integer(logging[key], f"logging.{key}")
    if stop_after_step is not None and (type(stop_after_step) is not int or stop_after_step < 0):
        raise ValueError("stop_after_step must be a nonnegative absolute update index")
    if on_epoch is not None and not callable(on_epoch):
        raise ValueError("on_epoch must be callable")
    for key in ("learning_rate", "adam_epsilon", "max_grad_norm"):
        value = train[key]
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value <= 0
        ):
            raise ValueError(f"training.{key} must be finite and positive")
    for key, upper in (("adam_beta1", 1.0), ("adam_beta2", 1.0), ("warmup_ratio", 1.0)):
        value = train[key]
        if (
            not math.isfinite(value)
            or value < 0
            or value > upper
            or (key.startswith("adam_beta") and value == upper)
        ):
            raise ValueError(f"Invalid finite training.{key}")
    if not math.isfinite(train["weight_decay"]) or train["weight_decay"] < 0:
        raise ValueError("training.weight_decay must be finite and nonnegative")
    if train["cosine_num_cycles"] != 0.5:
        raise ValueError("The planned cosine schedule requires one half-cycle")
    device = _device(model, config)
    schedule = resolve_schedule(config, len(train_records))
    if config.get("schedule", schedule) != schedule:
        raise ValueError("The declared schedule does not cover the complete training sequence")
    batch_size = train["per_device_train_batch_size"]
    accumulation = train["gradient_accumulation_steps"]
    signature = {
        "train_samples": len(train_records),
        "batch_size": batch_size,
        "gradient_accumulation_steps": accumulation,
        "num_train_epochs": train["num_train_epochs"],
        "data_seed": config["seeds"]["data_seed"],
    }
    optimizer = _optimizer(model, train)
    scheduler = _scheduler(optimizer, schedule, train)
    parameters = [p for group in optimizer.param_groups for p in group["params"]]
    state = {
        "global_step": 0,
        "epoch": 0.0,
        "epoch_index": 0,
        "next_batch_index": 0,
        "epochs_completed": 0,
        "microsteps_completed": 0,
        "samples_completed": 0,
        "total_input_tokens": 0,
        "total_supervised_tokens": 0,
        "total_padded_input_tokens": 0,
        "pending_epoch_evaluation": False,
        "initial_tune_evaluated": False,
        "last_eval_step": None,
        "training_signature": signature,
        "schedule": schedule,
        "compute_duration_s": 0.0,
        "metrics_overhead_s": 0.0,
    }
    last_checkpoint = None
    if resume_from is not None:
        last_checkpoint = Path(resume_from)
        state = artifacts.load_checkpoint(last_checkpoint, model, optimizer, scheduler)
        _validate_resume(state, signature, schedule)
        if scheduler.last_epoch != state["global_step"]:
            raise ValueError("Checkpoint scheduler does not match the optimizer-update count")
    else:
        seed = config["seeds"]["seed"]
        random.seed(seed)
        np.random.seed(seed)
        torch.manual_seed(seed)
        if device.type == "cuda":
            torch.cuda.manual_seed_all(seed)
    model.train()
    optimizer.zero_grad(set_to_none=True)
    current_ids = []
    last_saved_step = state["global_step"] if last_checkpoint is not None else None

    def tune(reason):
        started = time.perf_counter()
        with artifacts.phase("tune_loss"):
            result = evaluate_loss(model, tune_records, tokenizer, config)
            artifacts.log_eval(
                {
                    **result,
                    "global_step": state["global_step"],
                    "epoch": state["epoch"],
                    "reason": reason,
                }
            )
        state["last_eval_step"] = state["global_step"]
        state["metrics_overhead_s"] += time.perf_counter() - started

    def save(epoch_end=False):
        nonlocal last_checkpoint, last_saved_step
        with artifacts.phase("checkpoint"):
            last_checkpoint = artifacts.save_checkpoint(
                model, optimizer, scheduler, dict(state), epoch_end=epoch_end
            )
        last_saved_step = state["global_step"]
        return last_checkpoint

    def finish_pending_epoch():
        if not state["pending_epoch_evaluation"]:
            return
        if last_checkpoint is None:
            raise RuntimeError("An epoch callback requires its pinned checkpoint")
        interrupted["defer"] = False
        try:
            with artifacts.phase("epoch_evaluation"):
                if on_epoch is not None:
                    on_epoch(Path(last_checkpoint), dict(state))
        finally:
            interrupted["defer"] = True
        state["pending_epoch_evaluation"] = False
        state["epoch_index"] += 1
        state["next_batch_index"] = 0
        state["epochs_completed"] = state["epoch_index"]
        state["epoch"] = float(state["epoch_index"])

    def result(status):
        return {
            **state,
            "status": status,
            "last_checkpoint": str(last_checkpoint) if last_checkpoint else None,
        }

    with _deferred_interrupts() as interrupted:
        try:
            artifacts.event(
                "training_started",
                resumed=resume_from is not None,
                global_step=state["global_step"],
            )
            if not state["initial_tune_evaluated"]:
                tune("before_training")
                state["initial_tune_evaluated"] = True
            finish_pending_epoch()
            if interrupted["signal"] is not None or (
                stop_after_step is not None and state["global_step"] >= stop_after_step
            ):
                if last_checkpoint is None:
                    save()
                artifacts.event(
                    "training_interrupted",
                    global_step=state["global_step"],
                    signal=interrupted["signal"],
                )
                return result("interrupted")
            while state["epoch_index"] < train["num_train_epochs"]:
                epoch_index = state["epoch_index"]
                indices = list(range(len(train_records)))
                random.Random(config["seeds"]["data_seed"] + epoch_index).shuffle(indices)
                microsteps = schedule["microsteps_per_epoch"]
                while state["next_batch_index"] < microsteps:
                    _synchronize(device)
                    if device.type == "cuda":
                        torch.cuda.reset_peak_memory_stats(device)
                    started = time.perf_counter()
                    cursor = state["next_batch_index"]
                    end = min(cursor + accumulation, microsteps)
                    batches = []
                    current_ids = []
                    for batch_index in range(cursor, end):
                        selected = indices[
                            batch_index * batch_size : (batch_index + 1) * batch_size
                        ]
                        rows = [train_records[index] for index in selected]
                        current_ids.extend(row["id"] for row in rows)
                        batch, count = _batch(rows, tokenizer, train)
                        batches.append((batch, count))
                    denominator = sum(count for _, count in batches)
                    if denominator <= 0:
                        raise ValueError("An accumulation window has no supervised target tokens")
                    data_finished = time.perf_counter()
                    loss_sum = 0.0
                    input_tokens = padded_tokens = 0
                    optimizer.zero_grad(set_to_none=True)
                    for batch, count in batches:
                        with _autocast(device):
                            loss, actual_count = causal_loss_sum(model, batch)
                        if actual_count != count:
                            raise RuntimeError("Target-token accounting changed during training")
                        (loss / denominator).backward()
                        loss_sum += float(loss.detach().item())
                        if not math.isfinite(loss_sum):
                            raise FloatingPointError("Non-finite accumulated training loss")
                        input_tokens += int(batch["attention_mask"].sum().item())
                        padded_tokens += batch["input_ids"].numel()
                    _synchronize(device)
                    backward_finished = time.perf_counter()
                    if not any(parameter.grad is not None for parameter in parameters):
                        raise RuntimeError("The loss did not produce any trainable gradients")
                    try:
                        grad_norm = torch.nn.utils.clip_grad_norm_(
                            parameters, train["max_grad_norm"], error_if_nonfinite=True
                        )
                    except RuntimeError as exc:
                        if any(
                            p.grad is not None and not bool(torch.isfinite(p.grad).all().item())
                            for p in parameters
                        ):
                            raise FloatingPointError("Non-finite trainable gradient") from exc
                        raise
                    learning_rates = [group["lr"] for group in optimizer.param_groups]
                    optimizer.step()
                    scheduler.step()
                    optimizer.zero_grad(set_to_none=True)
                    _synchronize(device)
                    optimizer_finished = time.perf_counter()
                    duration = optimizer_finished - started
                    state["global_step"] += 1
                    state["next_batch_index"] = end
                    state["microsteps_completed"] += end - cursor
                    state["samples_completed"] += len(current_ids)
                    state["total_input_tokens"] += input_tokens
                    state["total_supervised_tokens"] += denominator
                    state["total_padded_input_tokens"] += padded_tokens
                    state["epoch"] = epoch_index + end / microsteps
                    state["compute_duration_s"] += duration
                    epoch_end = end == microsteps
                    state["pending_epoch_evaluation"] = epoch_end
                    metric_started = time.perf_counter()
                    gpu = _gpu_memory(device)
                    resources = (
                        artifacts.resources()
                        if state["global_step"] == 1 or state["global_step"] % 10 == 0
                        else None
                    )
                    record = {
                        "global_step": state["global_step"],
                        "optimizer_updates_completed": state["global_step"],
                        "epoch": state["epoch"],
                        "epoch_index": epoch_index,
                        "next_batch_index": end,
                        "batch_ids": current_ids,
                        "microbatches": end - cursor,
                        "samples": len(current_ids),
                        "loss_sum": loss_sum,
                        "train_loss": loss_sum / denominator,
                        "supervised_tokens": denominator,
                        "input_tokens": input_tokens,
                        "padded_input_tokens": padded_tokens,
                        "padding_tokens": padded_tokens - input_tokens,
                        "padding_ratio": (padded_tokens - input_tokens) / padded_tokens,
                        "max_sequence_length": max(
                            batch["input_ids"].shape[1] for batch, _ in batches
                        ),
                        "grad_norm_pre_clip": float(grad_norm.item()),
                        "clip_threshold": train["max_grad_norm"],
                        "clipped": float(grad_norm.item()) > train["max_grad_norm"],
                        "status": "completed",
                        "oom": False,
                        "skipped_update": False,
                        "nan_or_inf": False,
                        "loss_finite": True,
                        "gradients_finite": True,
                        "learning_rate_used": learning_rates[0],
                        "learning_rates_used": learning_rates,
                        "learning_rate_next": scheduler.get_last_lr()[0],
                        "learning_rates_next": scheduler.get_last_lr(),
                        "step_time_s": duration,
                        "data_duration_s": data_finished - started,
                        "forward_backward_duration_s": backward_finished - data_finished,
                        "optimizer_duration_s": optimizer_finished - backward_finished,
                        "tokens_per_s": input_tokens / duration,
                        "supervised_tokens_per_s": denominator / duration,
                        "microsteps_completed": state["microsteps_completed"],
                        "samples_completed": state["samples_completed"],
                        "total_input_tokens": state["total_input_tokens"],
                        "total_supervised_tokens": state["total_supervised_tokens"],
                        "resources": resources,
                        **gpu,
                    }
                    record["metrics_overhead_s"] = time.perf_counter() - metric_started
                    artifacts.log_step(record)
                    state["metrics_overhead_s"] += time.perf_counter() - metric_started
                    if epoch_end or state["global_step"] % logging["eval_steps"] == 0:
                        tune("epoch_end" if epoch_end else "periodic")
                    stop = interrupted["signal"] is not None or (
                        stop_after_step is not None and state["global_step"] >= stop_after_step
                    )
                    if epoch_end or stop or state["global_step"] % logging["save_steps"] == 0:
                        save(epoch_end=epoch_end)
                    if stop or interrupted["signal"] is not None:
                        if last_saved_step != state["global_step"]:
                            save(epoch_end=epoch_end)
                        artifacts.event(
                            "training_interrupted",
                            global_step=state["global_step"],
                            batch_ids=current_ids,
                            signal=interrupted["signal"],
                        )
                        return result("interrupted")
                    if epoch_end:
                        finish_pending_epoch()
                        if interrupted["signal"] is not None:
                            artifacts.event(
                                "training_interrupted",
                                global_step=state["global_step"],
                                batch_ids=current_ids,
                                signal=interrupted["signal"],
                            )
                            return result("interrupted")
                        break
            artifacts.event(
                "training_completed",
                global_step=state["global_step"],
                epochs_completed=state["epochs_completed"],
            )
            return result("completed")
        except BaseException as exc:
            artifacts.event(
                "training_interrupted" if isinstance(exc, KeyboardInterrupt) else "training_failed",
                exception_type=type(exc).__name__,
                global_step=state["global_step"],
                batch_ids=current_ids,
                oom=isinstance(exc, (torch.OutOfMemoryError, MemoryError)),
                nan_or_inf=isinstance(exc, FloatingPointError),
                skipped_update=False,
            )
            raise
