"""Matched base/QLoRA evaluation on the frozen Vietnamese ViBIRD dev split.

The runner uses the training prompt builder and evaluator, disables SQL timeouts,
loads the frozen adapter once, and keeps resumable per-ID outputs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from dataclasses import replace
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vitext2sql.column_descriptions import load_column_descriptions  # noqa: E402
from vitext2sql.data import load_examples  # noqa: E402
from vitext2sql.prompts import zero_shot_messages  # noqa: E402
from vitext2sql.schema import schema_text  # noqa: E402
from vitext2sql.training.config import resolve_config  # noqa: E402
from vitext2sql.training.evaluation import evaluate_sql  # noqa: E402
from vitext2sql.training.metadata import canonical_digest  # noqa: E402


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def _percentile(values: list[int], p: float) -> int:
    ordered = sorted(values)
    return ordered[max(0, int(len(ordered) * p + 0.999999999) - 1)]


def _verify_selection(
    root: Path, selection_path: Path, checkpoint_override: Path | None, config: dict
):
    selection = json.loads(selection_path.read_text(encoding="utf-8"))
    chosen = selection["selected_checkpoint"]
    if selection.get("decision") != "select_checkpoint_1022" or chosen.get("global_step") != 1022:
        raise ValueError("Selection record does not freeze the expected tune-selected checkpoint")
    if selection.get("selection_data", {}).get("dev_used") is not False:
        raise ValueError("Checkpoint selection must be based on tune only")
    if selection.get("base_model", {}).get("revision") != config["model"]["revision"]:
        raise ValueError("Frozen selection and configured base revision differ")
    checkpoint = Path(checkpoint_override) if checkpoint_override else root / chosen["path"]
    checkpoint = checkpoint.resolve()
    manifest_path = checkpoint / "checkpoint_manifest.json"
    adapter_path = checkpoint / "adapter_model.safetensors"
    if not manifest_path.is_file() or not adapter_path.is_file():
        raise FileNotFoundError(f"Selected adapter files are incomplete: {checkpoint}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (
        manifest.get("fingerprint") != chosen["checkpoint_manifest_fingerprint"]
        or manifest.get("run_id") != selection["run_id"]
        or manifest.get("status") != "complete"
        or manifest.get("trainer_state", {}).get("global_step") != 1022
    ):
        raise ValueError("Selected checkpoint manifest fingerprint differs from selection.json")
    if (
        manifest.get("files", {}).get("adapter_model.safetensors", {}).get("sha256")
        != chosen["adapter_model_sha256"]
        or _sha256(adapter_path) != chosen["adapter_model_sha256"]
    ):
        raise ValueError("Selected adapter SHA-256 differs from selection.json")
    return selection, checkpoint


def build_dev_records(root: Path, data_dir: Path, metadata_path: Path, tokenizer, config: dict):
    """Build inference-only prompts; gold SQL is never passed to the prompt builder."""
    manifest_path = metadata_path.parent / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("dataset") != "vibird" or manifest.get("language") != "vi":
        raise ValueError("Prepared Vietnamese ViBIRD manifest is missing or mismatched")
    if _sha256(metadata_path) != manifest.get("output_sha256", {}).get("metadata.jsonl"):
        raise ValueError("Prepared description metadata does not match its manifest")
    dev_json = data_dir / "vibird" / "vibird_dev.json"
    if _sha256(dev_json) != manifest.get("source_sha256", {}).get("data/vibird/vibird_dev.json"):
        raise ValueError("Mounted ViBIRD dev JSON differs from the prepared-data manifest")

    examples = load_examples("vibird", "dev", "vi", data_dir)
    if len(examples) != manifest["counts"]["dev"]:
        raise ValueError("ViBIRD dev example count differs from the prepared-data manifest")
    expected_db_ids = {example.db_id for example in examples}
    if len(expected_db_ids) != manifest["counts"]["dev_databases"]:
        raise ValueError("ViBIRD dev database count differs from the prepared-data manifest")
    ids = [example.id for example in examples]
    if len(set(ids)) != len(ids) or any(not isinstance(identifier, str) for identifier in ids):
        raise ValueError("ViBIRD dev IDs must be unique strings")

    split = json.loads((root / "splits" / "vibird_train.json").read_text(encoding="utf-8"))
    raw_train_path = data_dir / "vibird" / "vibird_train.json"
    if _sha256(raw_train_path) != manifest.get("source_sha256", {}).get(
        "data/vibird/vibird_train.json"
    ):
        raise ValueError("Mounted ViBIRD train JSON differs from the prepared-data manifest")
    raw_train_rows = json.loads(raw_train_path.read_text(encoding="utf-8"))
    raw_train = {row["id"]: row for row in raw_train_rows}
    if len(raw_train) != len(raw_train_rows):
        raise ValueError("Raw ViBIRD train IDs are not unique")
    fit_ids = set(split["subsets"]["fit"])
    tune_ids = set(split["subsets"]["tune"])
    if not (fit_ids | tune_ids).issubset(raw_train):
        raise ValueError("Official fit/tune IDs are absent from raw ViBIRD train")
    if set(ids) & set(raw_train):
        raise ValueError("ViBIRD dev IDs overlap raw training IDs")
    heldout_db_ids = {raw_train[identifier]["db_id"] for identifier in fit_ids | tune_ids}
    tune_db_ids = {raw_train[identifier]["db_id"] for identifier in tune_ids}
    if set(split["tune_dbs"]) != tune_db_ids or expected_db_ids & heldout_db_ids:
        raise ValueError("Dev overlaps an official fit/tune database")

    metadata_db_ids = set()
    with metadata_path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                row = json.loads(line)
                if row.get("split") == "dev":
                    metadata_db_ids.add(row["db_id"])
    if metadata_db_ids != expected_db_ids:
        raise ValueError("Dev column-description databases do not match the dev questions")

    descriptions = load_column_descriptions(metadata_path)
    schema_text.cache_clear()
    max_length = config["training"]["max_length"]
    max_new_tokens = config["evaluation"]["max_new_tokens"]
    records = []
    prompt_lengths = []
    for example in examples:
        prompt_example = replace(example, gold_sql="")
        messages = zero_shot_messages(prompt_example, descriptions=descriptions)
        prompt_ids = tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            truncation=False,
        )
        prompt_tokens = len(prompt_ids)
        if prompt_tokens + max_new_tokens > max_length:
            raise ValueError(
                f"Dev prompt plus generation budget exceeds {max_length}; no truncation is allowed"
            )
        records.append(
            {
                "id": example.id,
                "db_id": example.db_id,
                "messages": messages,
                "meta": dict(example.meta),
                "prompt_tokens": prompt_tokens,
            }
        )
        prompt_lengths.append(prompt_tokens)
    if len(records) != len(examples):
        raise ValueError("Prompt creation lost dev examples")
    return (
        examples,
        records,
        manifest,
        {
            "n": len(records),
            "database_count": len(expected_db_ids),
            "id_sha256": canonical_digest(ids),
            "prompt_sha256": canonical_digest([record["messages"] for record in records]),
            "prompt_tokens": {
                "min": min(prompt_lengths),
                "median": _percentile(prompt_lengths, 0.50),
                "p90": _percentile(prompt_lengths, 0.90),
                "p95": _percentile(prompt_lengths, 0.95),
                "p99": _percentile(prompt_lengths, 0.99),
                "max": max(prompt_lengths),
            },
            "truncated_inputs": 0,
            "sql_timeout_s": None,
        },
    )


def _load_model(config: dict, checkpoint: Path):
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, BitsAndBytesConfig

    if not torch.cuda.is_available():
        raise RuntimeError("Kaggle GPU is not available")
    gpu_names = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
    if not any("T4" in name.upper() for name in gpu_names):
        raise RuntimeError(f"Expected a Kaggle T4 GPU; found {gpu_names}")

    quant = dict(config["quantization"])
    quant["bnb_4bit_compute_dtype"] = torch.float16
    base = AutoModelForCausalLM.from_pretrained(
        config["model"]["hf_id"],
        revision=config["model"]["revision"],
        quantization_config=BitsAndBytesConfig(**quant),
        dtype=torch.float16,
        device_map={"": torch.cuda.current_device()},
        attn_implementation="sdpa",
        trust_remote_code=False,
    )
    model = PeftModel.from_pretrained(base, checkpoint, is_trainable=False)
    model.eval()
    for name in ("temperature", "top_p", "top_k"):
        if hasattr(model.generation_config, name):
            setattr(model.generation_config, name, None)
    return model, gpu_names


def _progress(label: str):
    counts = {"correct": 0, "executable": 0}

    def report(done: int, total: int, row: dict) -> None:
        counts["correct"] += bool(row["correct"])
        counts["executable"] += bool(row["pred_executable"])
        if done % 25 == 0 or done == total:
            print(
                f"{label}: {done}/{total} | EX {counts['correct']}/{done} "
                f"({100 * counts['correct'] / done:.2f}%) | "
                f"executable {counts['executable']}/{done} "
                f"({100 * counts['executable'] / done:.2f}%)",
                flush=True,
            )

    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument(
        "--metadata", type=Path, default=ROOT / "data/processed/vibird_sft_vi/metadata.jsonl"
    )
    parser.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Recipe from the frozen QLoRA run being evaluated; use vLLM for new BF16 runs",
    )
    parser.add_argument("--selection", type=Path, default=ROOT / "selection.json")
    parser.add_argument(
        "--checkpoint", type=Path, help="Local selected adapter path; defaults to selection.json"
    )
    parser.add_argument("--source-commit", default=os.environ.get("VITS_BENCHMARK_SOURCE_COMMIT"))
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args(argv)

    config = resolve_config(args.config.resolve(), root=ROOT)
    selection, checkpoint = _verify_selection(
        ROOT, args.selection.resolve(), args.checkpoint, config
    )
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        checkpoint, local_files_only=True, trust_remote_code=False
    )
    tokenizer.padding_side = config["training"]["padding_side"]
    examples, records, data_manifest, data_summary = build_dev_records(
        ROOT, args.data_dir.resolve(), args.metadata.resolve(), tokenizer, config
    )
    print(
        json.dumps({"preflight": data_summary, "checkpoint_step": 1022}, ensure_ascii=False),
        flush=True,
    )
    if args.preflight_only:
        return 0
    if args.out_dir is None:
        parser.error("--out-dir is required unless --preflight-only is set")

    import torch

    started_at = datetime.now(UTC)
    started_clock = time.perf_counter()
    model, gpu_names = _load_model(config, checkpoint)
    output_dir = args.out_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    config["evaluation_runtime"] = {
        "backend": "transformers+peft+bitsandbytes",
        "gpu_names": gpu_names,
        "base_weight_dtype": "float16",
        "bnb_4bit_compute_dtype": "float16",
        "quantization": "NF4 double-quantized 4-bit",
        "attention": "sdpa",
        "generation": "greedy, batch_size=1",
        "sql_timeout_s": None,
    }
    db_hashes = {example.db_id: _sha256(example.db_path) for example in examples}
    runtime = {
        "run_id": selection["run_id"],
        "status": "running",
        "started_at_utc": started_at.isoformat(),
        "source_commit": args.source_commit,
        "runner_sha256": _sha256(Path(__file__).resolve()),
        "asset_archive_sha256": os.environ.get("VITS_BENCHMARK_ASSET_SHA256"),
        "source_files_sha256": {
            path.relative_to(ROOT).as_posix(): _sha256(path)
            for path in sorted((ROOT / "src/vitext2sql").rglob("*.py"))
        },
        "models_yaml_sha256": _sha256(ROOT / "notebooks/sft/configs/model_registry.yaml"),
        "pyproject_sha256": _sha256(ROOT / "pyproject.toml"),
        "uv_lock_sha256": _sha256(ROOT / "uv.lock"),
        "selection_sha256": _sha256(args.selection.resolve()),
        "config_sha256": _sha256(args.config.resolve()),
        "selected_checkpoint": str(checkpoint),
        "adapter_sha256": _sha256(checkpoint / "adapter_model.safetensors"),
        "checkpoint_manifest_sha256": _sha256(checkpoint / "checkpoint_manifest.json"),
        "base_model": config["model"],
        "dataset_manifest_sha256": _sha256(args.metadata.parent / "manifest.json"),
        "metadata_sha256": _sha256(args.metadata),
        "dev_json_sha256": _sha256(args.data_dir / "vibird/vibird_dev.json"),
        "database_sha256": db_hashes,
        "dev_id_sha256": data_summary["id_sha256"],
        "prompt_sha256": data_summary["prompt_sha256"],
        "prompt_tokens": data_summary["prompt_tokens"],
        "dev_examples": data_summary["n"],
        "dev_databases": data_summary["database_count"],
        "input_truncation_count": 0,
        "sql_timeout_s": None,
        "evaluation_config": config,
        "versions": {
            name: version(name)
            for name in (
                "torch",
                "transformers",
                "peft",
                "accelerate",
                "bitsandbytes",
                "tokenizers",
            )
        },
        "cuda_version": torch.version.cuda,
        "gpu_names": gpu_names,
    }
    _write_json(output_dir / "runtime.json", runtime)

    base_dir = output_dir / "base"
    print("Starting matched base evaluation", flush=True)
    base_metrics = evaluate_sql(
        model,
        tokenizer,
        records,
        examples,
        config,
        base_dir,
        base=True,
        progress_callback=_progress("base"),
    )
    if base_metrics["status"] != "completed":
        raise RuntimeError("Base dev evaluation is incomplete; inspect base/metrics.json")

    print("Starting selected SFT adapter evaluation", flush=True)
    sft_metrics = evaluate_sql(
        model,
        tokenizer,
        records,
        examples,
        config,
        output_dir / checkpoint.name,
        checkpoint=checkpoint,
        base_results=base_dir / "results.jsonl",
        progress_callback=_progress("sft"),
    )
    if sft_metrics["status"] != "completed":
        raise RuntimeError("SFT dev evaluation is incomplete; inspect checkpoint metrics")
    summary = {"base": base_metrics, "sft": sft_metrics}
    _write_json(output_dir / "benchmark_summary.json", summary)
    runtime["status"] = "completed"
    runtime["completed_at_utc"] = datetime.now(UTC).isoformat()
    runtime["elapsed_seconds"] = round(time.perf_counter() - started_clock, 3)
    _write_json(output_dir / "runtime.json", runtime)
    print(json.dumps({"base": base_metrics, "sft": sft_metrics}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
