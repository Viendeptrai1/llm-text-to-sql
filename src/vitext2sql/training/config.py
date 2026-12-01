"""Prepare reproducibility metadata and CPU mask audits; never start training."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import yaml

from ..data import DATA_DIR, ROOT
from ..llm import load_model_config
from .audit import audit_dataset
from .metadata import code_snapshot, create_attempt, environment_snapshot

CONFIG_PATH = ROOT / "notebooks/sft/configs" / "shared_sft_lora_bf16.yaml"
MODEL_KEY = "qwen2.5-coder-7b"
MODEL_ID = "Qwen/Qwen2.5-Coder-7B-Instruct"
# Base models a recipe may name (model_key). Everything else in the recipe is shared.
#   model_type  checked on the loaded model
#   tokens      suffix of the package's token audit files for this tokenizer
#               (token_audit_<tokens>.json, <split>_token_lengths_<tokens>.jsonl)
#   turn_end    token closing an assistant turn in the chat template: the last
#               supervised token (None: the tokenizer's EOS, which Qwen's template emits)
#   stack       uv dependency group the GPU job runs (Gemma 4 needs transformers 5)
#   context     served context the recipe must fit, when it differs from model_registry.yaml
#               (Gemma was served at 16384 for the prompts with column descriptions)
#   lora_scope  regex the LoRA target modules must also match: Gemma 4 is multimodal
#               and its vision/audio towers reuse the projection names
#   attention   per-tower attn_implementation (None: the recipe's value everywhere);
#               Gemma's audio tower has no SDPA and never runs here, so it uses eager
SFT_MODELS = {
    MODEL_KEY: {
        "hf_id": MODEL_ID,
        "model_type": "qwen2",
        "tokens": "qwen",
        "turn_end": None,
        "stack": "train",
        "context": None,
        "lora_scope": None,
        "attention": None,
    },
    "gemma-4-e4b": {
        "hf_id": "google/gemma-4-E4B-it",
        "model_type": "gemma4",
        "tokens": "gemma",
        "turn_end": "<turn|>",
        "stack": "train-gemma",
        "context": 16384,
        "lora_scope": r"model\.language_model\.layers\.\d+\.(self_attn|mlp)",
        "attention": {
            "": "sdpa",
            "text_config": "sdpa",
            "vision_config": "sdpa",
            "audio_config": "eager",
        },
    },
}
# Exact training packages per stack, checked on the GPU before loading weights.
STACKS = {
    "train": {
        "torch": "2.9.1",
        "transformers": "4.57.6",
        "tokenizers": "0.22.2",
        "peft": "0.17.1",
        "accelerate": "1.11.0",
        "bitsandbytes": "0.48.2",
        "tensorboard": "2.20.0",
    },
    "train-gemma": {
        "torch": "2.9.1",
        "transformers": "5.24.1",
        "tokenizers": "0.23.3",
        "peft": "0.22.0",
        "accelerate": "1.16.0",
        "tensorboard": "2.20.0",
    },
}


def default_output(config_path: Path, model_key: str | None = None) -> Path:
    """outputs/training/vibird-vi/<model_key of the recipe>."""
    key = model_key or yaml.safe_load(Path(config_path).read_text(encoding="utf-8")).get(
        "model_key"
    )
    if key not in SFT_MODELS:
        raise ValueError(f"The SFT base model must be one of: {', '.join(SFT_MODELS)}")
    return ROOT / "outputs/training/vibird-vi" / key


def sft_model(config: dict) -> dict:
    """The registry entry of a resolved recipe's base model."""
    return SFT_MODELS[config["model_key"]]


def lora_targets(config: dict):
    """PEFT target_modules: the recipe's names, limited to the text decoder if needed."""
    names = config["lora"]["target_modules"]
    scope = sft_model(config)["lora_scope"]
    if scope is None:
        return list(names)
    return rf"{scope}\.({'|'.join(sorted(names))})"


def target_end_id(tokenizer, config: dict) -> int:
    """Token ID of the last supervised token of every assistant target."""
    token = sft_model(config)["turn_end"]
    if token is None:
        return tokenizer.eos_token_id
    ids = tokenizer.convert_tokens_to_ids([token])
    if len(ids) != 1 or type(ids[0]) is not int or ids[0] == tokenizer.unk_token_id:
        raise ValueError(f"Tokenizer does not define the turn-end token {token}")
    return ids[0]


SECTIONS = {
    "quantization": {
        "load_in_4bit",
        "bnb_4bit_quant_type",
        "bnb_4bit_use_double_quant",
        "bnb_4bit_compute_dtype",
    },
    "lora": {"r", "lora_alpha", "lora_dropout", "target_modules", "bias", "task_type"},
    "training": {
        "optim",
        "adam_beta1",
        "adam_beta2",
        "adam_epsilon",
        "learning_rate",
        "lr_scheduler_type",
        "cosine_num_cycles",
        "warmup_ratio",
        "weight_decay",
        "max_grad_norm",
        "num_train_epochs",
        "per_device_train_batch_size",
        "per_device_eval_batch_size",
        "gradient_accumulation_steps",
        "world_size",
        "max_length",
        "pad_to_multiple_of",
        "padding_side",
        "dynamic_padding",
        "group_by_length",
        "packing",
        "padding_free",
        "gradient_checkpointing",
        "gradient_checkpointing_use_reentrant",
        "use_cache",
        "attn_implementation",
        "bf16",
        "fp16",
        "loss_type",
        "loss_masking",
        "label_ignore_index",
        "label_smoothing_factor",
        "mask_post_eos_whitespace",
        "dataloader_drop_last",
        "flush_accumulation_at_epoch_end",
    },
    "evaluation": {
        "sql_timeout_s",
        "do_sample",
        "num_beams",
        "max_new_tokens",
        "repetition_penalty",
        "sample_rows",
    },
    "logging": {
        "jsonl_steps",
        "tensorboard_steps",
        "logging_first_step",
        "logging_nan_inf_filter",
        "eval_steps",
        "save_steps",
        "eval_at_epoch_end",
        "pin_epoch_checkpoints",
        "save_only_model",
        "keep_recent_resume_checkpoints",
    },
    "seeds": {"seed", "data_seed"},
}
TARGET_MODULES = {"q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"}


def file_digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _number(value, field: str, *, minimum=0, maximum=None, integer=False, inclusive=True):
    valid = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not valid or not math.isfinite(value) or integer and not isinstance(value, int):
        raise ValueError(f"Invalid numeric configuration: {field}")
    if value < minimum if inclusive else value <= minimum:
        raise ValueError(f"Configuration below supported minimum: {field}")
    if maximum is not None and value > maximum:
        raise ValueError(f"Configuration above supported maximum: {field}")


def resolve_config(path: Path, *, root: Path = ROOT, model_key: str | None = None) -> dict:
    """Read a complete declared recipe, excluding endpoint settings and secrets."""
    try:
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError("Invalid YAML in the SFT recipe") from exc
    expected = {
        "schema_version",
        "model_key",
        "dataset",
        "language",
        "descriptions_policy",
        *SECTIONS,
    }
    if not isinstance(config, dict) or set(config) != expected:
        raise ValueError("The SFT recipe has missing or unsupported top-level fields")
    if model_key is not None:
        config["model_key"] = model_key
    for name, keys in SECTIONS.items():
        if name == "quantization" and config[name] is None:
            continue  # LoRA on the bf16 base
        if not isinstance(config[name], dict) or set(config[name]) != keys:
            raise ValueError(f"The SFT recipe has missing or unsupported {name} fields")
    fixed = {
        "schema_version": 1,
        "dataset": "vibird",
        "language": "vi",
        "descriptions_policy": "all",
    }
    if any(type(config[k]) is not type(v) or config[k] != v for k, v in fixed.items()):
        raise ValueError("This preflight supports the Vietnamese ViBIRD SFT only")
    if not isinstance(config["model_key"], str) or config["model_key"] not in SFT_MODELS:
        raise ValueError(f"The SFT base model must be one of: {', '.join(SFT_MODELS)}")
    entry = SFT_MODELS[config["model_key"]]
    if config["quantization"] is not None and config["model_key"] != MODEL_KEY:
        raise ValueError("Only the Qwen recipe may declare QLoRA quantization")

    q, lora, train = config["quantization"], config["lora"], config["training"]
    evaluation, logging = config["evaluation"], config["logging"]
    expected_quantization = {
        "load_in_4bit": True,
        "bnb_4bit_quant_type": "nf4",
        "bnb_4bit_use_double_quant": True,
        "bnb_4bit_compute_dtype": "bfloat16",
    }
    if q is not None and any(
        type(q[k]) is not type(v) or q[k] != v for k, v in expected_quantization.items()
    ):
        raise ValueError("The declared quantization must be null (bf16) or NF4/double-quant")
    modules = lora["target_modules"]
    if (
        not isinstance(modules, list)
        or any(not isinstance(x, str) for x in modules)
        or len(modules) != len(TARGET_MODULES)
        or set(modules) != TARGET_MODULES
        or lora["bias"] != "none"
        or lora["task_type"] != "CAUSAL_LM"
    ):
        raise ValueError("Unsupported LoRA target modules, bias or task type")
    for field in ("r", "lora_alpha"):
        _number(lora[field], f"lora.{field}", minimum=1, integer=True)
    _number(lora["lora_dropout"], "lora.lora_dropout", maximum=1)
    for field in (
        "num_train_epochs",
        "per_device_train_batch_size",
        "per_device_eval_batch_size",
        "gradient_accumulation_steps",
        "max_length",
        "pad_to_multiple_of",
    ):
        _number(train[field], f"training.{field}", minimum=1, integer=True)
    if train["num_train_epochs"] > 2:
        raise ValueError("The selected baseline allows at most two epochs")
    for field in ("learning_rate", "adam_epsilon", "max_grad_norm"):
        _number(train[field], f"training.{field}", inclusive=False)
    for field in ("adam_beta1", "adam_beta2"):
        _number(train[field], f"training.{field}", maximum=1)
        if train[field] == 1:
            raise ValueError("Adam beta must be strictly below one")
    _number(train["weight_decay"], "training.weight_decay")
    _number(train["warmup_ratio"], "training.warmup_ratio", maximum=1)
    supported = {
        "world_size": 1,
        "optim": "adamw_torch",
        "lr_scheduler_type": "cosine",
        "cosine_num_cycles": 0.5,
        "padding_side": "right",
        "dynamic_padding": True,
        "group_by_length": False,
        "packing": False,
        "padding_free": False,
        "gradient_checkpointing": True,
        "gradient_checkpointing_use_reentrant": False,
        "use_cache": False,
        "attn_implementation": "sdpa",
        "bf16": True,
        "fp16": False,
        "loss_type": "nll",
        "loss_masking": "prefix",
        "label_ignore_index": -100,
        "label_smoothing_factor": 0.0,
        "mask_post_eos_whitespace": True,
        "dataloader_drop_last": False,
        "flush_accumulation_at_epoch_end": True,
    }
    if any(type(train[k]) is not type(v) or train[k] != v for k, v in supported.items()):
        raise ValueError("Unsupported precision, masking, scheduler or batching policy")
    if (
        evaluation["sql_timeout_s"] != (30 if q is None else None)
        or evaluation["do_sample"] is not False
    ):
        raise ValueError("BF16 evaluation requires a 30-second SQL limit and greedy decoding")
    _number(evaluation["num_beams"], "evaluation.num_beams", minimum=1, integer=True)
    _number(evaluation["sample_rows"], "evaluation.sample_rows", integer=True)
    _number(evaluation["repetition_penalty"], "evaluation.repetition_penalty", inclusive=False)
    if (
        evaluation["num_beams"] != 1
        or evaluation["repetition_penalty"] != 1.0
        or evaluation["sample_rows"] != 0
    ):
        raise ValueError("Unsupported matched-generation policy")
    _number(evaluation["max_new_tokens"], "evaluation.max_new_tokens", minimum=1, integer=True)
    for field in (
        "jsonl_steps",
        "tensorboard_steps",
        "eval_steps",
        "save_steps",
        "keep_recent_resume_checkpoints",
    ):
        _number(logging[field], f"logging.{field}", minimum=1, integer=True)
    if (
        logging["jsonl_steps"] != 1
        or logging["logging_first_step"] is not True
        or logging["logging_nan_inf_filter"] is not False
        or logging["eval_at_epoch_end"] is not True
        or logging["pin_epoch_checkpoints"] is not True
        or logging["save_only_model"] is not False
    ):
        raise ValueError("Raw step logging, finite checks and resumable checkpoints are required")
    for field in ("seed", "data_seed"):
        _number(config["seeds"][field], f"seeds.{field}", integer=True)

    models_path = root / "notebooks/sft/configs" / "model_registry.yaml"
    model = load_model_config(config["model_key"], models_path)
    if model["hf_id"] != entry["hf_id"] or not isinstance(model.get("revision"), str):
        raise ValueError("The model registry does not describe the selected base model")
    import re

    if not re.fullmatch(r"[0-9a-f]{40}", model["revision"]):
        raise ValueError("The selected model revision must be an immutable commit")
    if train["max_length"] > (entry["context"] or model["max_model_len"]):
        raise ValueError("The recipe exceeds the selected model's configured context")
    config["model"] = {
        "key": config["model_key"],
        "hf_id": model["hf_id"],
        "revision": model["revision"],
    }
    config["sources"] = {
        "config_sha256": file_digest(path),
        "models_sha256": file_digest(models_path),
        "lock_sha256": file_digest(root / "uv.lock"),
    }
    return config


def resolve_schedule(config: dict, train_samples: int) -> dict:
    """Plan explicit remainder flushing; this is not an observed Trainer step count."""
    _number(train_samples, "train_samples", minimum=1, integer=True)
    train = config["training"]
    batch = train["per_device_train_batch_size"]
    accumulation = train["gradient_accumulation_steps"]
    microsteps = (train_samples + batch - 1) // batch
    updates = (microsteps + accumulation - 1) // accumulation
    total = updates * train["num_train_epochs"]
    return {
        "status": "planned_not_observed",
        "train_samples": train_samples,
        "microsteps_per_epoch": microsteps,
        "optimizer_updates_per_epoch": updates,
        "total_optimizer_updates": total,
        "warmup_steps": math.ceil(train["warmup_ratio"] * total),
        "effective_batch_size": batch * accumulation * train["world_size"],
        "last_update_samples": train_samples - (updates - 1) * batch * accumulation,
    }


def _tokenizer(config: dict, data_dir: Path, local_files_only: bool):
    name = f"token_audit_{sft_model(config)['tokens']}.json"
    audit = json.loads((data_dir / "processed/vibird_sft_vi" / name).read_bytes())
    for package in ("transformers", "tokenizers"):
        try:
            installed = version(package)
        except PackageNotFoundError as exc:
            raise ValueError("Install the project's preflight dependency group first") from exc
        if installed != audit[f"{package}_version"]:
            raise ValueError(f"Installed {package} does not match the saved tokenizer audit")
    model = config["model"]
    if audit["model"] != model["hf_id"] or audit["revision"] != model["revision"]:
        raise ValueError("The selected model/tokenizer does not match the saved data audit")
    from transformers import AutoTokenizer

    try:
        tokenizer = AutoTokenizer.from_pretrained(
            model["hf_id"],
            revision=model["revision"],
            trust_remote_code=False,
            local_files_only=local_files_only,
        )
    except Exception as exc:
        raise ValueError("Could not load the pinned public tokenizer; check cache/network") from exc
    tokenizer.padding_side = config["training"]["padding_side"]
    return tokenizer


def prepare(
    config_path: Path,
    data_dir: Path,
    output_root: Path,
    *,
    inspection=False,
    verify_sqlite=False,
    local_files_only=False,
    run_dir=None,
    resume_from=None,
    model_key=None,
) -> dict:
    config = resolve_config(config_path, model_key=model_key)
    code = code_snapshot(ROOT, inspection=inspection)
    tokenizer = _tokenizer(config, data_dir, local_files_only)
    train = config["training"]
    data, examples = audit_dataset(
        ROOT,
        data_dir,
        tokenizer,
        train["max_length"],
        pad_to_multiple_of=train["pad_to_multiple_of"],
        seed=config["seeds"]["seed"],
        audit_count=20,
        verify_sqlite=verify_sqlite or not inspection,
        tokens=sft_model(config)["tokens"],
        end_id=target_end_id(tokenizer, config),
    )
    config["schedule"] = resolve_schedule(config, data["counts"]["train"])
    if code_snapshot(ROOT, inspection=inspection)["fingerprint"] != code["fingerprint"]:
        raise ValueError("Code changed during CPU preflight; prepare again from stable source")
    if file_digest(config_path) != config["sources"]["config_sha256"]:
        raise ValueError("The SFT recipe changed during CPU preflight")
    environment = environment_snapshot(output_root)
    environment["paths"] = {
        "source_root": str(ROOT),
        "data_dir": str(data_dir),
        "package_dir": str(data_dir / "processed/vibird_sft_vi"),
        "recipe": str(config_path),
        "output_root": str(output_root),
    }
    metadata = {
        "config": config,
        "data": data,
        "code": code,
        "environment": environment,
    }
    return create_attempt(
        output_root,
        metadata,
        examples,
        inspection=inspection,
        run_dir=run_dir,
        resume_from=resume_from,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=tuple(SFT_MODELS))
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--out", type=Path, help="default: outputs/training/vibird-vi/<model>")
    parser.add_argument(
        "--inspect", action="store_true", help="label dirty-source CPU audit as inspection only"
    )
    parser.add_argument(
        "--verify-sqlite",
        action="store_true",
        help="hash SQLite in inspection too; always checked outside inspection; runs no SQL",
    )
    parser.add_argument(
        "--local-files-only", action="store_true", help="load tokenizer from cache only"
    )
    parser.add_argument(
        "--run-dir", type=Path, help="existing run for a new resume metadata attempt"
    )
    parser.add_argument(
        "--resume-from", type=Path, help="complete, bound checkpoint; does not load model"
    )
    args = parser.parse_args(argv)
    if (args.run_dir is None) != (args.resume_from is None):
        parser.error("--run-dir and --resume-from must be supplied together")
    try:
        result = prepare(
            args.config.resolve(),
            args.data_dir.resolve(),
            (args.out or default_output(args.config, args.model)).resolve(),
            model_key=args.model,
            inspection=args.inspect,
            verify_sqlite=args.verify_sqlite,
            local_files_only=args.local_files_only,
            run_dir=args.run_dir.absolute() if args.run_dir is not None else None,
            resume_from=args.resume_from.absolute() if args.resume_from is not None else None,
        )
    except (ValueError, RuntimeError, OSError, ImportError) as exc:
        print(f"Run preparation refused: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
