"""Explicit Gemma base-only dev recheck. No adapters mounted, loaded or applied."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[3] if modal.is_local() else Path("/unused")
IMAGE = "vllm/vllm-openai@sha256:cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484"
MODEL = "google/gemma-4-E4B-it"
REVISION = "4ecc2ba63bcac23ba4a767fc87025b1450f84c9c"
RUN = "20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c"
EXPERIMENT = "dev-base-recheck-v1"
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
hf_cache = modal.Volume.from_name("vits-sft-hf-cache", version=2)
app = modal.App("vits-gemma-base-dev-recheck")


@app.function(
    image=image.env({"HF_HUB_OFFLINE": "0", "TRANSFORMERS_OFFLINE": "0"}),
    cpu=4,
    memory=8192,
    timeout=1800,
    volumes={"/root/.cache/huggingface": hf_cache},
)
def prepare_cache():
    from huggingface_hub import snapshot_download

    path = Path(
        snapshot_download(
            MODEL,
            revision=REVISION,
            token=False,
            allow_patterns=["*.json", "*.jinja", "*.safetensors"],
        )
    )
    assert path.name == REVISION
    files = {f.name: f.stat().st_size for f in path.iterdir() if f.is_file()}
    assert files["model.safetensors"] == 15992595884
    hf_cache.commit()
    return {"model": MODEL, "revision": REVISION, "files": files, "gpu_used": False}


@app.function(
    image=image,
    gpu="L40S",
    cpu=4,
    memory=32768,
    timeout=1800,
    scaledown_window=2,
    max_containers=1,
    volumes={
        "/root/.cache/huggingface": hf_cache,
        "/root/.cache/vllm": modal.Volume.from_name("vllm-cache"),
        "/backups": backups,
    },
)
def infer(payload):
    from importlib.metadata import version

    import torch
    from vllm import LLM, SamplingParams

    assert payload["model"] == MODEL and payload["revision"] == REVISION
    assert len(payload["rows"]) == len({r["id"] for r in payload["rows"]}) == 1534
    assert all(set(r) == {"id", "db_id", "fixed_ids"} for r in payload["rows"])
    folder = Path("/backups") / RUN / "audits" / EXPERIMENT
    folder.mkdir(parents=True, exist_ok=True)
    output_file = folder / "inference.jsonl"
    if output_file.exists():
        raise FileExistsError("Remote evidence already exists; refusing duplicate execution")

    def persist(row):
        with output_file.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        return row

    yield persist(
        {
            "kind": "metadata",
            "model": MODEL,
            "revision": REVISION,
            "variant": "base",
            "applied_adapter": None,
            "adapter_volume_mounted": False,
            "payload_sha256": payload["sha256"],
            "image": IMAGE,
            "gpu": torch.cuda.get_device_name(0),
            "dtype": "bfloat16",
            "packages": {p: version(p) for p in ("torch", "transformers", "tokenizers", "vllm")},
            "split": "dev",
            "n": 1534,
            "training": False,
            "batch_size": 32,
            "max_model_len": 16384,
            "max_tokens": 1024,
            "seed": 42,
            "temperature": 0,
            "repetition_penalty": 1.0,
            "stop_token_ids": payload["stop_token_ids"],
        }
    )
    # Keep the same engine settings as the SFT comparison. No LoRARequest is
    # created, and no adapter directory is available in this container.
    engine = LLM(
        model=MODEL,
        revision=REVISION,
        dtype="bfloat16",
        max_model_len=16384,
        language_model_only=True,
        max_num_seqs=64,
        max_num_batched_tokens=2048,
        kv_cache_memory_bytes=3221225472,
        seed=42,
        enable_lora=True,
        max_lora_rank=16,
        max_loras=1,
    )
    params = SamplingParams(
        temperature=0,
        max_tokens=1024,
        repetition_penalty=1.0,
        stop_token_ids=payload["stop_token_ids"],
        seed=42,
    )
    for start in range(0, 1534, 32):
        batch = payload["rows"][start : start + 32]
        outputs = engine.generate(
            [{"prompt_token_ids": r["fixed_ids"]} for r in batch],
            params,
            lora_request=None,
            use_tqdm=False,
        )
        for row, generated in zip(batch, outputs, strict=True):
            result = generated.outputs[0]
            yield persist(
                {
                    "kind": "case",
                    "variant": "base",
                    "id": row["id"],
                    "raw": result.text,
                    "output_ids": list(result.token_ids),
                    "prompt_tokens": len(row["fixed_ids"]),
                    "finish_reason": result.finish_reason,
                }
            )
    yield persist({"kind": "complete", "n": 1534})
    backups.commit()


@app.local_entrypoint()
def main():
    folder = ROOT / "outputs/training/gemma_base_dev_recheck"
    folder.mkdir(parents=True, exist_ok=True)
    destination = folder / "inference.jsonl"
    if destination.exists():
        raise FileExistsError("Evidence exists; refusing duplicate execution")
    payload = json.loads((folder / "payload.json").read_text(encoding="utf-8"))
    audit = json.loads((folder / "input_audit.json").read_text(encoding="utf-8"))
    assert audit["all_1534_prompts_match_sft"] and audit["gold_independent"]
    expected = payload.pop("sha256")
    actual = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    assert actual == expected
    payload["sha256"] = expected
    cache = prepare_cache.remote()
    (folder / "cache_receipt.json").write_text(json.dumps(cache, indent=2), encoding="utf-8")
    print("Pinned Gemma weights cached on CPU; starting GPU inference.", flush=True)
    with destination.open("x", encoding="utf-8") as stream:
        count = 0
        for row in infer.remote_gen(payload):
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
            count += row["kind"] == "case"
            if row["kind"] != "case" or count % 256 == 0:
                print(f"{row['kind']}: generated {count}/1534", flush=True)
