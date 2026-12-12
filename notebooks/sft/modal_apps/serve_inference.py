"""Serve one model from configs/model_registry.yaml with vLLM on Modal (OpenAI-compatible API).

One Modal app per model, named vits-<model key>:

    export MODEL=qwen2.5-coder-7b
    uv run --group serve modal deploy notebooks/sft/modal_apps/serve_inference.py
    uv run --group serve modal app stop vits-qwen2.5-coder-7b

Optional: GPU=L40S (default), e.g. GPU=A100-40GB. HF_CACHE_VOLUME=<volume> reuses a workspace's
existing weight cache instead of the one in configs/modal_training_runtime.json
(HF_CACHE_VOLUME_VERSION=1 if that volume is a v1 volume).
Optional overrides of configs/model_registry.yaml for this deploy only (configs stay the record of
earlier runs): MAX_MODEL_LEN=16384, VLLM_ARGS='["--language-model-only"]' (JSON list that
replaces the model's vllm_args).

A LoRA adapter (e.g. the Qwen-SFT checkpoint) is served next to its base model from the
Modal volume vits-adapters, under its own app so the base app is untouched:

    modal volume put vits-adapters <checkpoint dir> /qwen-sft-1022
    MODEL=qwen2.5-coder-7b APP_SUFFIX=sft LORA=qwen2.5-coder-7b-sft=/adapters/qwen-sft-1022 \
      uv run --group serve modal deploy notebooks/sft/modal_apps/serve_inference.py

Clients then request model "qwen2.5-coder-7b-sft" (vits-run --served-model). To compare
checkpoints in one session, list several adapters separated by spaces:
LORA="sft-512=/adapters/run/checkpoint-512 sft-1022=/adapters/run/checkpoint-1022".

Requires a Modal secret holding the bearer key clients must send:

    modal secret create vits-vllm VLLM_API_KEY=<a long random string>

The deploy command prints the server URL; put "<url>/v1" in LLM_BASE_URL and the
same key in LLM_API_KEY (.env). The GPU is billed while a container is up; it
shuts down after SCALEDOWN_MINUTES without requests.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import modal

MINUTES = 60
PORT = 8000
SCALEDOWN_MINUTES = 5
GPU = os.environ.get("GPU", "L40S")
ADAPTER_VOLUME = "vits-adapters"
# Official v0.34.0 linux/amd64 release image. Keep its matched CUDA/Torch/dependencies.
INFERENCE_IMAGE = (
    "vllm/vllm-openai@sha256:cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484"
)

# This module is imported twice: on your machine (where configs/ exists) and in
# the container (where it does not). The command is built locally and handed to
# the container through the image environment.
if modal.is_local():
    import yaml

    MODEL = os.environ.get("MODEL")
    runtime_settings = json.loads(
        (Path(__file__).resolve().parents[1] / "configs/modal_training_runtime.json").read_text(
            encoding="utf-8"
        )
    )
    # Another workspace may already hold the weights under another name (huggingface-cache).
    HF_CACHE_VOLUME = os.environ.get("HF_CACHE_VOLUME") or runtime_settings["volumes"]["hf_cache"]
    HF_CACHE_VERSION = int(os.environ.get("HF_CACHE_VOLUME_VERSION", "2"))
    cfg = yaml.safe_load(
        (Path(__file__).resolve().parents[1] / "configs" / "model_registry.yaml").read_text()
    )
    if MODEL not in cfg["models"]:
        raise SystemExit(f"Set MODEL to one of: {', '.join(cfg['models'])}")
    entry = {**cfg.get("defaults", {}), **cfg["models"][MODEL]}
    if os.environ.get("SFT_COMPARISON") == "1":
        if MODEL not in {"qwen2.5-coder-7b", "gemma-4-e4b"}:
            raise ValueError("SFT comparison supports Qwen and Gemma only")
        if GPU != "L40S":
            raise ValueError("SFT comparison requires L40S")
        if os.environ.get("VLLM_ARGS"):
            raise ValueError("SFT comparison uses the pinned registry flags; clear VLLM_ARGS")
        if os.environ.get("LORA_RANK", "16") != "16":
            raise ValueError("SFT comparison requires LoRA rank 16")
        entry["max_model_len"] = 16384
    if os.environ.get("MAX_MODEL_LEN"):
        entry["max_model_len"] = int(os.environ["MAX_MODEL_LEN"])
    if os.environ.get("VLLM_ARGS"):
        entry["vllm_args"] = json.loads(os.environ["VLLM_ARGS"])
    if os.environ.get("SFT_COMPARISON") == "1" and entry["max_model_len"] != 16384:
        raise ValueError("SFT comparison requires context 16384")
    VLLM_CMD = [
        "vllm", "serve", entry["hf_id"],
        "--served-model-name", MODEL,
        "--dtype", "bfloat16",
        "--host", "0.0.0.0",
        "--port", str(PORT),
        "--max-model-len", str(entry["max_model_len"]),
        "--uvicorn-log-level=info",
    ]  # fmt: skip
    if entry.get("revision"):
        VLLM_CMD += ["--revision", entry["revision"]]
    VLLM_CMD += entry.get("vllm_args", [])
    if os.environ.get("SFT_COMPARISON") == "1":
        # Frozen SFT messages contain string content. vLLM's auto detection
        # converts Gemma content to OpenAI lists; its template then adds a
        # trailing space to the system turn, changing the input token IDs.
        VLLM_CMD += ["--seed", "42", "--chat-template-content-format", "string"]
    # "<served name>=/adapters/<dir>", or several separated by spaces (checkpoint selection)
    LORA = os.environ.get("LORA", "")
    if LORA:
        modules = LORA.split()
        VLLM_CMD += ["--enable-lora", "--max-lora-rank", os.environ.get("LORA_RANK", "16")]
        VLLM_CMD += ["--max-loras", str(len(modules)), "--lora-modules", *modules]
    APP_NAME = f"vits-{MODEL}" + (
        f"-{os.environ['APP_SUFFIX']}" if os.environ.get("APP_SUFFIX") else ""
    )
else:
    MODEL = os.environ["MODEL"]
    VLLM_CMD = json.loads(os.environ["VLLM_CMD"])
    LORA = os.environ.get("LORA", "")
    APP_NAME = os.environ["APP_NAME"]
    HF_CACHE_VOLUME = os.environ["HF_CACHE_VOLUME"]
    HF_CACHE_VERSION = int(os.environ["HF_CACHE_VOLUME_VERSION"])

image = (
    modal.Image.from_registry(
        INFERENCE_IMAGE,
        # The release image provides python3; Modal needs an executable named
        # python for its lifecycle hooks. Reuse that interpreter and packages.
        setup_dockerfile_commands=[
            "RUN ln -sf /usr/bin/python3 /usr/local/bin/python && python -m pip --version"
        ],
    )
    .entrypoint([])
    .env(
        {
            "HF_XET_HIGH_PERFORMANCE": "1",
            "HF_HOME": "/root/.cache/huggingface",
            "HF_HUB_CACHE": "/root/.cache/huggingface/hub",
            "HUGGINGFACE_HUB_CACHE": "/root/.cache/huggingface/hub",
            "MODEL": MODEL,
            "VLLM_CMD": json.dumps(VLLM_CMD),
            "LORA": LORA,
            "APP_NAME": APP_NAME,
            "INFERENCE_IMAGE": INFERENCE_IMAGE,
            "GPU": GPU,
            "HF_CACHE_VOLUME": HF_CACHE_VOLUME,
            "HF_CACHE_VOLUME_VERSION": str(HF_CACHE_VERSION),
        }
    )
)

app = modal.App(APP_NAME)


@app.server(
    image=image,
    gpu=GPU,
    port=PORT,
    # Modal's own auth is off; vLLM itself rejects requests without VLLM_API_KEY.
    unauthenticated=True,
    secrets=[modal.Secret.from_name("vits-vllm", required_keys=["VLLM_API_KEY"])],
    volumes={
        "/root/.cache/huggingface": modal.Volume.from_name(
            HF_CACHE_VOLUME, create_if_missing=True, version=HF_CACHE_VERSION
        ),
        "/root/.cache/vllm": modal.Volume.from_name("vllm-cache", create_if_missing=True),
        **(
            {"/adapters": modal.Volume.from_name(ADAPTER_VOLUME, create_if_missing=True)}
            if LORA
            else {}
        ),
    },
    scaledown_window=SCALEDOWN_MINUTES * MINUTES,
    startup_timeout=20 * MINUTES,  # the first start downloads the weights
    max_containers=1,
    target_concurrency=64,
)
class Server:
    @modal.enter()
    def start(self):
        import subprocess
        from importlib.metadata import version

        versions = {
            package: version(package) for package in ("vllm", "torch", "transformers", "tokenizers")
        }
        if versions["vllm"] != "0.34.0":
            raise RuntimeError("Inference image differs from the pinned vLLM release")
        runtime = {
            "image": os.environ["INFERENCE_IMAGE"],
            "packages": versions,
            "gpu": os.environ["GPU"],
            "command": VLLM_CMD,
        }
        print(json.dumps(runtime, sort_keys=True), flush=True)
        if LORA:
            runtime_dir = Path("/adapters/.runtime")
            runtime_dir.mkdir(parents=True, exist_ok=True)
            (runtime_dir / f"{APP_NAME}.json").write_text(
                json.dumps(runtime, sort_keys=True, indent=2), encoding="utf-8"
            )
        print(*VLLM_CMD)
        self.process = subprocess.Popen(VLLM_CMD)

    @modal.exit()
    def stop(self):
        self.process.terminate()
