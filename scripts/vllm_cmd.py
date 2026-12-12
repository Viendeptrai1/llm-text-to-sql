"""Print the `vllm serve` command for one model on a given GPU setup.

    uv run python scripts/vllm_cmd.py qwen2.5-coder-7b --gpu l4

The model, revision, context length and model-specific flags come from
notebooks/sft/configs/model_registry.yaml, as in the Modal app serve_inference.py, so every machine
serves the same weights under the same name. Only the hardware flags differ:

    l4     one 24 GB GPU with bf16 (Colab L4): the checkpoint's own dtype
    t4x2   two 16 GB T4 (Kaggle): no bf16, so fp16, split over both cards

The server listens on 127.0.0.1:8000; point vits-run at it with
--base-url http://127.0.0.1:8000/v1.
"""

from __future__ import annotations

import argparse
import shlex

from vitext2sql.llm import load_model_config

PORT = 8000
GPU_FLAGS = {
    "l4": ["--dtype", "auto", "--tensor-parallel-size", "1"],
    "t4x2": ["--dtype", "half", "--tensor-parallel-size", "2"],
}


def command(model: str, gpu: str) -> list[str]:
    entry = load_model_config(model)
    cmd = [
        "vllm", "serve", entry["hf_id"],
        "--served-model-name", model,
        "--host", "127.0.0.1",
        "--port", str(PORT),
        "--max-model-len", str(entry["max_model_len"]),
        "--gpu-memory-utilization", str(entry.get("gpu_memory_utilization", 0.92)),
        *GPU_FLAGS[gpu],
    ]  # fmt: skip
    if entry.get("revision"):
        cmd += ["--revision", entry["revision"]]
    return cmd + entry.get("vllm_args", [])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("model")
    ap.add_argument("--gpu", choices=sorted(GPU_FLAGS), default="l4")
    args = ap.parse_args()
    print(shlex.join(command(args.model, args.gpu)))
