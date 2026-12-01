"""Single-device Vietnamese LoRA/QLoRA training with tokenizer-specific masks."""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import defaultdict
from collections.abc import Sequence
from importlib.metadata import PackageNotFoundError, version
from itertools import zip_longest
from pathlib import Path

from ..data import DATA_DIR, ROOT, load_examples
from .audit import _rows, audit_dataset, encode_messages
from .config import (
    CONFIG_PATH,
    SFT_MODELS,
    STACKS,
    _tokenizer,
    default_output,
    file_digest,
    lora_targets,
    resolve_config,
    resolve_schedule,
    sft_model,
    target_end_id,
)
from .metadata import (
    canonical_digest,
    code_snapshot,
    create_attempt,
    environment_snapshot,
    record_model_metadata,
)


class TrainingPreflightError(ValueError):
    """An actionable error from controlled, credential-free preflight validation."""


class SftDataset(Sequence):
    """Keep prompt text on the host; encode only the current accumulation window."""

    def __init__(self, records, tokenizer, max_length, end_id=None):
        self.records = records
        self.tokenizer = tokenizer
        self.max_length = max_length
        self.end_id = end_id

    def __len__(self):
        return len(self.records)

    def __getitem__(self, index):
        record = self.records[index]
        return {
            "id": record["id"],
            "db_id": record["db_id"],
            "features": encode_messages(
                record["messages"], self.tokenizer, self.max_length, self.end_id
            ),
        }


def read_records(data_dir: Path, split: str, tokens: str = "qwen") -> list[dict]:
    """Read the already audited parallel payload/index/length streams."""
    if split not in {"train", "tune"}:
        raise ValueError("SFT accepts train/tune only; dev is not a selection input")
    package = data_dir / "processed/vibird_sft_vi"
    records = []
    for sample, entry, length in zip_longest(
        _rows(package / f"{split}.jsonl"),
        _rows(package / f"{split}_index.jsonl"),
        _rows(package / f"{split}_token_lengths_{tokens}.jsonl"),
    ):
        if sample is None or entry is None or length is None or entry["id"] != length["id"]:
            raise ValueError("Misaligned SFT input streams")
        records.append(
            {
                "id": entry["id"],
                "db_id": entry["db_id"],
                "messages": sample["messages"],
                "meta": entry.get("meta", {}),
                "prompt_tokens": length["prompt_tokens"],
                "total_tokens": length["total_tokens"],
            }
        )
    if not records or len({record["id"] for record in records}) != len(records):
        raise ValueError("Empty or duplicate SFT IDs")
    return records


def select_smoke(records: list[dict], count=160, seed=42) -> list[dict]:
    """Cover every DB/class/length group and the longest record before random fill."""
    if not 0 < count <= len(records):
        raise ValueError("Smoke sample count is outside the training set")
    if len({record["id"] for record in records}) != len(records):
        raise ValueError("Duplicate smoke candidate IDs")
    rng = random.Random(seed)
    selected = {max(records, key=lambda row: (row["total_tokens"], row["id"]))["id"]}
    for axis in ("db_id", "sql_class", "length"):
        groups = defaultdict(list)
        for record in records:
            key = (
                record["db_id"]
                if axis == "db_id"
                else str(record.get("meta", {}).get("sql_class", "unknown"))
                if axis == "sql_class"
                else sum(record["total_tokens"] > edge for edge in (1024, 4096, 8192))
            )
            groups[key].append(record)
        for key in sorted(groups):
            candidates = groups[key]
            if not any(row["id"] in selected for row in candidates):
                selected.add(rng.choice(candidates)["id"])
    if len(selected) > count:
        raise ValueError("Smoke count cannot cover all database/class/length groups")
    remaining = [record["id"] for record in records if record["id"] not in selected]
    selected.update(rng.sample(remaining, count - len(selected)))
    return [record for record in records if record["id"] in selected]


def training_config(config: dict, records: list[dict], smoke: bool) -> dict:
    """Bind exact training IDs and smoke overrides instead of relabeling full runs."""
    config = json.loads(json.dumps(config))
    ids = [record["id"] for record in records]
    config["experiment"] = {
        "mode": "smoke" if smoke else "full",
        "training_ids": ids,
        "training_ids_sha256": canonical_digest(ids),
        "training_samples": len(ids),
        "sampler": "python_random_seed_plus_epoch_shuffle",
        "shuffle": True,
        "loss_reduction": "sum_target_nll_over_accumulation_window_target_count",
        "logits_policy": "target prediction positions only; labels shift once",
    }
    if smoke:
        config["training"]["num_train_epochs"] = 2
        config["training"]["warmup_ratio"] = 0.1
        config["logging"]["save_steps"] = 10
        config["logging"]["eval_steps"] = 10
    config["schedule"] = resolve_schedule(config, len(records))
    return config


def _require_gpu_stack(stack="train"):
    import torch

    for package, pin in STACKS[stack].items():
        if version(package).split("+")[0] != pin:
            raise ValueError(f"Training package {package} differs from the pinned {stack} group")
    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported(including_emulation=False):
        raise ValueError("SFT requires a CUDA GPU with native bf16; no CPU fallback")
    if torch.distributed.is_initialized() and torch.distributed.get_world_size() != 1:
        raise ValueError("This recipe supports a single training process/device")


def _loaded_revision(model, config: dict):
    """The commit the weights came from. transformers 4 records it on the config;
    transformers 5 dropped that and loads a full 40-hex revision straight from its
    snapshot, so check that this snapshot is the one in the cache."""
    commit = getattr(model.config, "_commit_hash", None)
    if commit is not None:
        return commit
    from huggingface_hub import try_to_load_from_cache

    revision = config["model"]["revision"]
    cached = try_to_load_from_cache(config["model"]["hf_id"], "config.json", revision=revision)
    if isinstance(cached, str) and Path(cached).parent.name == revision:
        return revision
    return None


def load_model(config: dict, local_files_only=False):
    """The base model with a fresh LoRA adapter: QLoRA when the recipe declares NF4
    quantization, otherwise LoRA on the bf16 base (the weights vLLM later serves)."""
    import torch
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, BitsAndBytesConfig, set_seed

    entry = sft_model(config)
    _require_gpu_stack(entry["stack"])
    set_seed(config["seeds"]["seed"])
    quantized = config["quantization"] is not None
    extra = {}
    if quantized:
        quantization = {**config["quantization"], "bnb_4bit_compute_dtype": torch.bfloat16}
        extra["quantization_config"] = BitsAndBytesConfig(**quantization)
    model = AutoModelForCausalLM.from_pretrained(
        config["model"]["hf_id"],
        revision=config["model"]["revision"],
        dtype=torch.bfloat16,
        device_map={"": torch.cuda.current_device()},
        attn_implementation=entry["attention"] or config["training"]["attn_implementation"],
        trust_remote_code=False,
        local_files_only=local_files_only,
        **extra,
    )
    if (
        model.config.model_type != entry["model_type"]
        or _loaded_revision(model, config) != config["model"]["revision"]
    ):
        raise ValueError("Loaded model architecture/revision differs from the declared base")
    model.config.use_cache = False
    checkpointing = config["training"]["gradient_checkpointing"]
    if quantized:
        model = prepare_model_for_kbit_training(
            model,
            use_gradient_checkpointing=checkpointing,
            gradient_checkpointing_kwargs={"use_reentrant": False},
        )
    elif checkpointing:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        # Frozen embeddings: let checkpointed blocks still pass gradients to the adapters.
        model.enable_input_require_grads()
    return get_peft_model(
        model,
        LoraConfig(
            **{**config["lora"], "target_modules": lora_targets(config)},
            base_model_name_or_path=config["model"]["hf_id"],
            revision=config["model"]["revision"],
        ),
    )


def prepare_training(args):
    """Strict code/data preflight before creating an attempt or loading 7B weights."""
    started = time.perf_counter()
    config = resolve_config(args.config.resolve(), model_key=getattr(args, "model", None))
    if args.command == "evaluate" and config["quantization"] is None:
        raise ValueError("Evaluate BF16 checkpoints with select_sft_checkpoint.py and vLLM")
    code = code_snapshot(ROOT)
    tokenizer = _tokenizer(config, args.data_dir, args.local_files_only)
    entry = sft_model(config)
    data, mask_examples = audit_dataset(
        ROOT,
        args.data_dir,
        tokenizer,
        config["training"]["max_length"],
        pad_to_multiple_of=config["training"]["pad_to_multiple_of"],
        seed=config["seeds"]["seed"],
        verify_sqlite=True,
        tokens=entry["tokens"],
        end_id=target_end_id(tokenizer, config),
    )
    config["sources"]["dataset_manifest_sha256"] = data["manifest_sha256"]
    all_train = read_records(args.data_dir, "train", entry["tokens"])
    tune = read_records(args.data_dir, "tune", entry["tokens"])
    selected = (
        select_smoke(all_train, seed=config["seeds"]["data_seed"]) if args.smoke else all_train
    )
    examples_by_id = {
        example.id: example for example in load_examples("vibird", "train", "vi", args.data_dir)
    }
    examples = [examples_by_id[record["id"]] for record in tune]
    package = args.data_dir / "processed/vibird_sft_vi"
    for split in ("train", "tune"):
        lengths = f"{split}_token_lengths_{entry['tokens']}.jsonl"
        for name in (f"{split}.jsonl", f"{split}_index.jsonl", lengths):
            if file_digest(package / name) != data["file_sha256"][name]:
                raise ValueError("Training payload changed after audit")
    raw_label = "data/vibird/vibird_train.json"
    if file_digest(args.data_dir / "vibird/vibird_train.json") != data["file_sha256"][raw_label]:
        raise ValueError("Authoritative gold source changed after audit")
    config = training_config(config, selected, args.smoke)
    if code_snapshot(ROOT)["fingerprint"] != code["fingerprint"]:
        raise ValueError("Source changed during training preflight")
    for record in tune:
        if (
            record["prompt_tokens"] + config["evaluation"]["max_new_tokens"]
            > config["training"]["max_length"]
        ):
            raise ValueError("Tune prompt plus generation budget exceeds the declared context")
    environment = environment_snapshot(args.out)
    environment["preflight_duration_s"] = time.perf_counter() - started
    environment["paths"] = {
        "data_dir": str(args.data_dir),
        "source_root": str(ROOT),
        "output_root": str(args.out),
        "backup_root": str(args.backup_dir),
    }
    _require_gpu_stack(entry["stack"])
    attempt = create_attempt(
        args.out,
        {"config": config, "data": data, "code": code, "environment": environment},
        mask_examples,
        run_dir=args.run_dir,
        resume_from=args.resume_from,
    )
    attempt["preflight_duration_s"] = environment["preflight_duration_s"]
    return config, tokenizer, selected, tune, examples, attempt


def execute(args, *, sync_callback=None) -> dict:
    try:
        config, tokenizer, train, tune, examples, attempt = prepare_training(args)
    except (ValueError, OSError, ImportError, PackageNotFoundError) as exc:
        raise TrainingPreflightError(str(exc)) from exc
    from .artifacts import TrainingArtifacts
    from .engine import train_model
    from .evaluation import evaluate_sql

    run_dir, attempt_dir = Path(attempt["run_dir"]), Path(attempt["attempt_dir"])
    end_id = target_end_id(tokenizer, config)
    artifacts = TrainingArtifacts(
        run_dir, attempt_dir, args.backup_dir, tokenizer, config, sync_callback=sync_callback
    )
    artifacts.event("preflight_completed", duration_s=attempt["preflight_duration_s"])
    try:
        with artifacts.phase("load_model"):
            model = load_model(config, args.local_files_only)
            record_model_metadata(attempt_dir, model)
            runtime = environment_snapshot(run_dir)
            artifacts.event("loaded_environment", **runtime)
        base_dir = run_dir / "evaluation" / "base"
        if args.command == "evaluate":
            artifacts.reload_adapter(args.resume_from, model)
            with artifacts.phase("generation_sql"):
                result = evaluate_sql(
                    model,
                    tokenizer,
                    tune,
                    examples,
                    config,
                    run_dir / "evaluation" / args.resume_from.name,
                    checkpoint=args.resume_from,
                    base_results=base_dir / "results.jsonl"
                    if (base_dir / "results.jsonl").exists()
                    else None,
                )
            if result["status"] != "completed":
                raise RuntimeError("SQL evaluation is incomplete; inspect per-ID artifacts")
            artifacts.event("evaluation_completed", checkpoint=str(args.resume_from))
            return result

        def on_epoch(checkpoint, state):
            with artifacts.phase("generation_sql"):
                metrics = evaluate_sql(
                    model,
                    tokenizer,
                    tune,
                    examples,
                    config,
                    run_dir / "evaluation" / checkpoint.name,
                    checkpoint=checkpoint,
                    base_results=base_dir / "results.jsonl"
                    if (base_dir / "results.jsonl").exists()
                    else None,
                )
                if metrics["status"] != "completed":
                    raise RuntimeError(
                        "Checkpoint SQL evaluation is incomplete; epoch remains pending"
                    )

        result = train_model(
            model,
            tokenizer,
            SftDataset(train, tokenizer, config["training"]["max_length"], end_id),
            SftDataset(tune, tokenizer, config["training"]["max_length"], end_id),
            config,
            artifacts,
            on_epoch=None if args.smoke or config["quantization"] is None else on_epoch,
            resume_from=args.resume_from,
        )
        artifacts.event("training_finished", **result)
        if (
            not args.smoke
            and result["status"] == "completed"
            and config["quantization"] is not None
        ):
            with artifacts.phase("base_generation_sql"):
                base_metrics = evaluate_sql(
                    model, tokenizer, tune, examples, config, base_dir, base=True
                )
                if base_metrics["status"] != "completed":
                    raise RuntimeError(
                        "Matched base evaluation is incomplete; training itself completed"
                    )
            artifacts.event("base_evaluation_completed", metrics=base_metrics)
            result["base_evaluation"] = base_metrics
        return {
            "run_id": attempt["run_id"],
            "attempt_id": attempt["attempt_id"],
            "run_dir": str(run_dir),
            "model": config["model"],
            "sources": config["sources"],
            **result,
        }
    except BaseException as exc:
        artifacts.event("attempt_failed", error_type=type(exc).__name__)
        raise
    finally:
        artifacts.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("train", "evaluate"))
    parser.add_argument("--model", choices=tuple(SFT_MODELS))
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--out", type=Path, help="default: outputs/training/vibird-vi/<model>")
    parser.add_argument(
        "--backup-dir",
        type=Path,
        required=True,
        help="separate durable backup destination; verify persistence yourself",
    )
    parser.add_argument(
        "--smoke", action="store_true", help="separate 160-sample, 20-update GPU smoke"
    )
    parser.add_argument("--run-dir", type=Path)
    parser.add_argument(
        "--resume-from", type=Path, help="verified checkpoint inside its owning run"
    )
    parser.add_argument("--local-files-only", action="store_true")
    args = parser.parse_args(argv)
    if (args.run_dir is None) != (args.resume_from is None):
        parser.error("--run-dir and --resume-from must be supplied together")
    if args.command == "evaluate" and args.resume_from is None:
        parser.error("evaluate requires --run-dir and --resume-from")
    if args.out is None:
        args.out = default_output(args.config, args.model)
    for name in ("data_dir", "out", "backup_dir"):
        setattr(args, name, getattr(args, name).resolve())
    for name in ("run_dir", "resume_from"):
        if getattr(args, name) is not None:
            setattr(args, name, getattr(args, name).absolute())
    if args.backup_dir == args.out or args.backup_dir.is_relative_to(args.out):
        parser.error("backup-dir must be outside the training output tree")
    if args.backup_dir == ROOT.resolve() or args.backup_dir.is_relative_to(ROOT.resolve()):
        parser.error("backup-dir must be outside the source checkout/release")
    try:
        result = execute(args)
    except TrainingPreflightError as exc:
        print(f"Training preflight refused: {exc}", file=sys.stderr)
        return 1
    except (Exception, KeyboardInterrupt) as exc:
        # Transport/library errors may contain private endpoints or credentials.
        print(
            f"Training stopped: {type(exc).__name__}. See the attempt events/preflight.",
            file=sys.stderr,
        )
        return 130 if isinstance(exc, KeyboardInterrupt) else 1
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
