"""Compare LoRA alpha on tune, or explicitly evaluate alpha 16 on dev; never trains.

Run from the repository: python -m modal run --profile huynghiem --env main
notebooks/sft/qwen/compare_lora_alpha.py
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[3] if modal.is_local() else Path("/unused")
IMAGE = "vllm/vllm-openai@sha256:cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484"
RUN = "20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e"
MODEL = "Qwen/Qwen2.5-Coder-7B-Instruct"
REVISION = "c03e6d358207e414f1eca0bb1891e29f1db0e242"
ADAPTER = f"/adapters/qwen2.5-coder-7b/{RUN}/checkpoint-511"
WEIGHT_SHA = "582bfa822f1963362082f22b671a0eaa7cd5955d5a910d0e2e1a13a6c4848485"
CONFIG_SHA = "921db636b9a65d8b7709a9b39fe30679c63bcd1aefdf2ae51fa82f9f1baef9f4"

image = (
    modal.Image.from_registry(
        IMAGE,
        setup_dockerfile_commands=[
            "RUN ln -sf /usr/bin/python3 /usr/local/bin/python && python -m pip --version"
        ],
    )
    .entrypoint([])
    .env(
        {
            "HF_HOME": "/root/.cache/huggingface",
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "TOKENIZERS_PARALLELISM": "false",
        }
    )
)
backups = modal.Volume.from_name("vits-sft-backups", version=2)
volumes = {
    "/root/.cache/huggingface": modal.Volume.from_name("vits-sft-hf-cache", version=2),
    "/root/.cache/vllm": modal.Volume.from_name("vllm-cache"),
    "/adapters": modal.Volume.from_name("vits-adapters"),
    "/backups": backups,
}
app = modal.App("vits-qwen-tune-alpha-comparison")


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_adapter():
    path = Path(ADAPTER)
    if digest(path / "adapter_model.safetensors") != WEIGHT_SHA:
        raise ValueError("Checkpoint weights differ from the selected checkpoint")
    if digest(path / "adapter_config.json") != CONFIG_SHA:
        raise ValueError("Checkpoint config differs from the selected checkpoint")
    config = json.loads((path / "adapter_config.json").read_text())
    assert config["r"] == 16 and config["lora_alpha"] == 32
    assert not config.get("use_rslora") and not config.get("use_dora")
    return config


def experiment(split):
    return "tune-alpha16-v1" if split == "tune" else "dev-alpha16-v1"


def persist(row, payload):
    folder = Path("/backups") / RUN / "audits" / experiment(payload["split"])
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "inference.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    return row


@app.function(image=image, cpu=2, memory=8192, timeout=300, volumes=volumes)
def prepare(rows, split):
    from transformers import AutoTokenizer

    verify_adapter()
    assert split in {"tune", "dev"}
    expected_n = 551 if split == "tune" else 1534
    assert len(rows) == len({r["id"] for r in rows}) == expected_n
    existing = Path("/backups") / RUN / "audits" / experiment(split) / "inference.jsonl"
    if existing.exists():
        raise FileExistsError("Remote experiment already exists; do not start a duplicate")
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, local_files_only=True)
    for row in rows:
        assert [m["role"] for m in row["messages"]] == ["system", "user"]
        row["input_ids"] = tokenizer.apply_chat_template(
            row.pop("messages"),
            tokenize=True,
            add_generation_prompt=True,
            return_dict=False,
            enable_thinking=False,
        )
        assert len(row["input_ids"]) + 1024 <= 16384
    payload = {
        "rows": rows,
        "split": split,
        "variants": ["alpha32", "alpha16"] if split == "tune" else ["alpha16"],
        "eos_token_id": tokenizer.eos_token_id,
        "model": MODEL,
        "revision": REVISION,
        "run_id": RUN,
        "step": 511,
    }
    payload["sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return payload


@app.function(
    image=image,
    gpu="L40S",
    cpu=4,
    memory=32768,
    timeout=1800,
    scaledown_window=2,
    max_containers=1,
    volumes=volumes,
)
def infer(payload):
    import shutil
    from importlib.metadata import version

    import torch
    from vllm import LLM, SamplingParams
    from vllm.lora.request import LoRARequest

    config = verify_adapter()
    half = Path("/tmp/qwen-alpha16")
    half.mkdir()
    shutil.copyfile(Path(ADAPTER) / "adapter_model.safetensors", half / "adapter_model.safetensors")
    config["lora_alpha"] = 16
    (half / "adapter_config.json").write_text(json.dumps(config))
    assert digest(half / "adapter_model.safetensors") == WEIGHT_SHA
    yield persist(
        {
            "kind": "metadata",
            "model": MODEL,
            "revision": REVISION,
            "run_id": RUN,
            "step": 511,
            "payload_sha256": payload["sha256"],
            "adapter_sha256": WEIGHT_SHA,
            "image": IMAGE,
            "gpu": torch.cuda.get_device_name(0),
            "dtype": "bfloat16",
            "packages": {p: version(p) for p in ("torch", "transformers", "tokenizers", "vllm")},
            "training": False,
            "split": payload["split"],
            "n": len(payload["rows"]),
            "seed": 42,
            "temperature": 0,
            "repetition_penalty": 1.0,
            "max_tokens": 1024,
            "max_model_len": 16384,
            "stop_token_ids": [payload["eos_token_id"]],
            "batch_size": 32,
            "variants": {v: int(v.removeprefix("alpha")) for v in payload["variants"]},
        },
        payload,
    )
    engine = LLM(
        model=MODEL,
        revision=REVISION,
        dtype="bfloat16",
        max_model_len=16384,
        max_num_seqs=64,
        max_num_batched_tokens=2048,
        kv_cache_memory_bytes=3221225472,
        seed=42,
        enable_lora=True,
        max_lora_rank=16,
        max_loras=1,
    )
    sampling = SamplingParams(
        temperature=0,
        max_tokens=1024,
        repetition_penalty=1.0,
        stop_token_ids=[payload["eos_token_id"]],
        seed=42,
    )
    paths = {"alpha32": ADAPTER, "alpha16": str(half)}
    for adapter_id, variant in enumerate(payload["variants"], 1):
        path = paths[variant]
        request = LoRARequest(variant, adapter_id, path)
        for start in range(0, len(payload["rows"]), 32):
            batch = payload["rows"][start : start + 32]
            outputs = engine.generate(
                [{"prompt_token_ids": r["input_ids"]} for r in batch],
                sampling,
                lora_request=request,
                use_tqdm=False,
            )
            for row, output in zip(batch, outputs, strict=True):
                result = output.outputs[0]
                yield persist(
                    {
                        "kind": "case",
                        "variant": variant,
                        "id": row["id"],
                        "raw": result.text,
                        "output_ids": list(result.token_ids),
                        "prompt_tokens": len(row["input_ids"]),
                        "finish_reason": result.finish_reason,
                    },
                    payload,
                )
        yield persist(
            {"kind": "variant_complete", "variant": variant, "n": len(payload["rows"])}, payload
        )
    yield persist({"kind": "complete"}, payload)
    backups.commit()


@app.local_entrypoint()
def main(split: str = "tune"):
    if split not in {"tune", "dev"}:
        raise ValueError("Choose tune or dev explicitly")
    name = "qwen_alpha_comparison" if split == "tune" else "qwen_alpha_dev"
    folder = ROOT / "outputs/training" / name
    folder.mkdir(parents=True, exist_ok=True)
    destination = folder / "inference.jsonl"
    if destination.exists():
        raise FileExistsError("Experiment exists; do not overwrite or start a duplicate")
    package = ROOT / "data/processed/vibird_sft_vi"
    if split == "tune":
        records = [
            json.loads(s) for s in (package / "tune.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        index = [
            json.loads(s)
            for s in (package / "tune_index.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        rows = [
            {"id": ix["id"], "messages": rec["messages"][:2]}
            for rec, ix in zip(records, index, strict=True)
        ]
    else:
        from dataclasses import replace

        from vitext2sql.column_descriptions import load_column_descriptions
        from vitext2sql.data import select_examples
        from vitext2sql.prompts import zero_shot_messages

        descriptions = load_column_descriptions(package / "metadata.jsonl")
        examples = select_examples({"dataset": "vibird", "split": "dev", "lang": "vi"})
        rows = [
            {
                "id": ex.id,
                "messages": zero_shot_messages(replace(ex, gold_sql=""), descriptions=descriptions),
            }
            for ex in examples
        ]
    payload = prepare.remote(rows, split)
    (folder / "payload.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    max_prompt = max(len(r["input_ids"]) for r in payload["rows"])
    print(
        f"CPU preflight passed: split={split}, n={len(rows)}, step=511, max prompt={max_prompt}",
        flush=True,
    )
    with destination.open("x", encoding="utf-8") as stream:
        count = 0
        for row in infer.remote_gen(payload):
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
            count += row["kind"] == "case"
            if row["kind"] != "case" or count % 128 == 0:
                print(
                    json.dumps({k: row[k] for k in ("kind", "variant", "n") if k in row})
                    + f" cases={count}",
                    flush=True,
                )
