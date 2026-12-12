"""Explicit, bounded GPU comparison of an existing Gemma adapter; never trains.

Run with Modal --profile ayaka-cursor4 --env main and --backend hf or vllm.
Reads a frozen diagnostic payload of token IDs. Keeps results apart from EX runs.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[3] if modal.is_local() else Path("/unused")
IMAGE = "vllm/vllm-openai@sha256:cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484"
if modal.is_local():
    exported = subprocess.run(
        [
            "uv",
            "export",
            "--frozen",
            "--no-default-groups",
            "--group",
            "train-gemma",
            "--group",
            "modal",
            "--no-emit-project",
            "--no-hashes",
            "--no-header",
            "--format",
            "requirements.txt",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    requirements = [
        line.strip()
        for line in exported.stdout.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
else:
    requirements = json.loads(base64.b64decode(os.environ["GEMMA_DIAGNOSTIC_REQUIREMENTS"]))

env = {
    "HF_HOME": "/root/.cache/huggingface",
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
    "TOKENIZERS_PARALLELISM": "false",
    "PYTHONUNBUFFERED": "1",
    "GEMMA_DIAGNOSTIC_REQUIREMENTS": base64.b64encode(json.dumps(requirements).encode()).decode(),
}
hf_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libgomp1")
    .uv_pip_install(requirements)
    .env(env)
)
vllm_image = (
    modal.Image.from_registry(
        IMAGE,
        setup_dockerfile_commands=[
            "RUN ln -sf /usr/bin/python3 /usr/local/bin/python && python -m pip --version"
        ],
    )
    .entrypoint([])
    .env(env)
)
volumes = {
    "/root/.cache/huggingface": modal.Volume.from_name("vits-sft-hf-cache", version=2),
    "/root/.cache/vllm": modal.Volume.from_name("vllm-cache"),
    "/adapters": modal.Volume.from_name("vits-adapters"),
    "/audit-backups": modal.Volume.from_name("vits-sft-backups", version=2),
}
app = modal.App("vits-gemma-runtime-diagnostic")


def metadata(backend, payload):
    import hashlib
    from importlib.metadata import version

    import torch

    adapter = Path("/adapters/gemma-4-e4b") / payload["run_id"] / "checkpoint-1022"
    expected = "b6712e510f5be0a1c4a621e3c8f0adaccc2176b57f7028a101665f0a423c911e"
    actual = hashlib.sha256((adapter / "adapter_model.safetensors").read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError("The diagnostic adapter differs from the evaluated checkpoint")
    if torch.cuda.get_device_name(0).find("L40S") < 0:
        raise ValueError("Diagnostic requires L40S for both backends")
    packages = (
        ("torch", "transformers", "tokenizers", "peft")
        if backend == "hf"
        else ("torch", "transformers", "tokenizers", "vllm")
    )
    return {
        "kind": "metadata",
        "backend": backend,
        "payload_sha256": payload["sha256"],
        "packages": {key: version(key) for key in packages},
        "gpu": torch.cuda.get_device_name(0),
        "adapter_sha256": actual,
        "model": payload["model"],
        "revision": payload["revision"],
        "training": False,
        "max_new_tokens": payload["max_new_tokens"],
        "stop_token_ids": payload["stop_token_ids"],
    }


def persist(row, payload, backend, experiment):
    import os

    folder = Path("/audit-backups") / payload["run_id"] / "audits" / experiment
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / f"{backend}.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    if row["kind"] != "case":
        print(json.dumps({k: v for k, v in row.items() if k != "generation_config"}), flush=True)
    return row


@app.function(
    image=hf_image,
    gpu="L40S",
    cpu=4,
    memory=32768,
    timeout=1200,
    scaledown_window=2,
    max_containers=1,
    volumes=volumes,
)
def hf(payload, experiment):
    from contextlib import nullcontext

    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.manual_seed(42)
    torch.set_grad_enabled(False)
    info = metadata("hf", payload)
    if info["packages"]["transformers"] != "5.24.1" or info["packages"]["peft"] != "0.22.0":
        raise ValueError("HF diagnostic must use the exact training transformer/PEFT pins")
    yield persist(info, payload, "hf", experiment)
    tokenizer = AutoTokenizer.from_pretrained(
        payload["model"],
        revision=payload["revision"],
        local_files_only=True,
    )
    base = AutoModelForCausalLM.from_pretrained(
        payload["model"],
        revision=payload["revision"],
        local_files_only=True,
        dtype=torch.bfloat16,
        device_map={"": "cuda"},
        attn_implementation={
            "": "sdpa",
            "text_config": "sdpa",
            "vision_config": "sdpa",
            "audio_config": "eager",
        },
    )
    adapter = Path("/adapters/gemma-4-e4b") / payload["run_id"] / "checkpoint-1022"
    model = PeftModel.from_pretrained(base, str(adapter), is_trainable=False)
    model.eval()
    yield persist(
        {
            "kind": "loaded",
            "backend": "hf",
            "model_class": type(base).__name__,
            "lora_dtypes": sorted(
                {str(p.dtype) for n, p in model.named_parameters() if "lora_" in n}
            ),
            "generation_config": model.generation_config.to_dict(),
        },
        payload,
        "hf",
        experiment,
    )
    for mode in ("base", "sft"):
        with model.disable_adapter() if mode == "base" else nullcontext():
            for format_name in ("fixed", "auto"):
                for sample in payload["rows"]:
                    prompt = sample[f"{format_name}_ids"]
                    target = sample["target_ids"]
                    ids = torch.tensor([prompt + target], device="cuda")
                    positions = torch.arange(
                        len(prompt) - 1, len(prompt) + len(target) - 1, device="cuda"
                    )
                    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
                        output = model(
                            input_ids=ids,
                            attention_mask=torch.ones_like(ids),
                            use_cache=False,
                            logits_to_keep=positions,
                            return_dict=True,
                        )
                        probs = output.logits[0].float().log_softmax(-1)
                        target_tensor = torch.tensor(target, device="cuda")
                        actual = probs.gather(-1, target_tensor[:, None])[:, 0]
                        top_values, top_ids = probs.topk(2, dim=-1)
                    scored = {
                        "target_logprobs": actual.tolist(),
                        "top_ids": top_ids.tolist(),
                        "top_logprobs": top_values.tolist(),
                        "nll": -actual.mean().item(),
                    }
                    del output, probs, ids
                    input_ids = torch.tensor([prompt], device="cuda")
                    with torch.inference_mode(), torch.autocast("cuda", dtype=torch.bfloat16):
                        generated = model.generate(
                            input_ids=input_ids,
                            attention_mask=torch.ones_like(input_ids),
                            do_sample=False,
                            max_new_tokens=payload["max_new_tokens"],
                            repetition_penalty=1.0,
                            use_cache=True,
                            eos_token_id=payload["stop_token_ids"],
                            pad_token_id=tokenizer.pad_token_id,
                        )[0, len(prompt) :].tolist()
                    row = {
                        "kind": "case",
                        "backend": "hf",
                        "mode": mode,
                        "format": format_name,
                        "id": sample["id"],
                        "prompt_tokens": len(prompt),
                        "scoring": scored,
                        "output_ids": generated,
                        "raw": tokenizer.decode(generated, skip_special_tokens=True),
                        "finish_reason": "stop"
                        if generated[-1] in payload["stop_token_ids"]
                        else "length",
                    }
                    yield persist(row, payload, "hf", experiment)
    yield persist({"kind": "complete", "backend": "hf"}, payload, "hf", experiment)


@app.function(
    image=vllm_image,
    gpu="L40S",
    cpu=4,
    memory=32768,
    timeout=1200,
    scaledown_window=2,
    max_containers=1,
    volumes=volumes,
)
def vllm(payload, experiment):
    from vllm import LLM, SamplingParams
    from vllm.lora.request import LoRARequest

    info = metadata("vllm", payload)
    if info["packages"]["vllm"] != "0.34.0":
        raise ValueError("The vLLM diagnostic differs from the evaluation engine")
    yield persist(info, payload, "vllm", experiment)
    engine = LLM(
        model=payload["model"],
        revision=payload["revision"],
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
    adapter = Path("/adapters/gemma-4-e4b") / payload["run_id"] / "checkpoint-1022"
    for mode in ("base", "sft"):
        request = None if mode == "base" else LoRARequest("gemma-diagnostic-sft", 1, str(adapter))
        for format_name in ("fixed", "auto"):
            prompts = [{"prompt_token_ids": row[f"{format_name}_ids"]} for row in payload["rows"]]
            full_prompts = [
                {"prompt_token_ids": row[f"{format_name}_ids"] + row["target_ids"]}
                for row in payload["rows"]
            ]
            references = engine.generate(
                full_prompts,
                SamplingParams(temperature=0, max_tokens=1, prompt_logprobs=2, seed=42),
                lora_request=request,
                use_tqdm=False,
            )
            outputs = engine.generate(
                prompts,
                SamplingParams(
                    temperature=0,
                    max_tokens=payload["max_new_tokens"],
                    repetition_penalty=1.0,
                    stop_token_ids=payload["stop_token_ids"],
                    seed=42,
                ),
                lora_request=request,
                use_tqdm=False,
            )
            for sample, reference, output in zip(payload["rows"], references, outputs, strict=True):
                start = len(sample[f"{format_name}_ids"])
                actual, top_ids, top_values = [], [], []
                for position, tid in enumerate(sample["target_ids"], start):
                    values = reference.prompt_logprobs[position]
                    actual.append(values[tid].logprob)
                    ranked = sorted(values.items(), key=lambda x: x[1].logprob, reverse=True)[:2]
                    top_ids.append([x[0] for x in ranked])
                    top_values.append([x[1].logprob for x in ranked])
                generated = output.outputs[0]
                row = {
                    "kind": "case",
                    "backend": "vllm",
                    "mode": mode,
                    "format": format_name,
                    "id": sample["id"],
                    "prompt_tokens": start,
                    "scoring": {
                        "target_logprobs": actual,
                        "top_ids": top_ids,
                        "top_logprobs": top_values,
                        "nll": -sum(actual) / len(actual),
                    },
                    "output_ids": list(generated.token_ids),
                    "raw": generated.text,
                    "finish_reason": generated.finish_reason,
                }
                yield persist(row, payload, "vllm", experiment)
    yield persist({"kind": "complete", "backend": "vllm"}, payload, "vllm", experiment)


@app.function(
    image=vllm_image,
    gpu="L40S",
    cpu=4,
    memory=32768,
    timeout=1800,
    scaledown_window=2,
    max_containers=1,
    volumes=volumes,
)
def sweep(payload, experiment):
    """Full tune inference only: frozen base, earlier checkpoints and adapter strength."""
    import hashlib
    import shutil

    from vllm import LLM, SamplingParams
    from vllm.lora.request import LoRARequest

    info = metadata("vllm", payload)
    info["backend"] = "sweep"
    yield persist(info, payload, "sweep", experiment)
    checkpoint_root = Path("/audit-backups") / payload["run_id"] / "checkpoints"
    paths = {}
    for step in (300, 511, 1022):
        path = checkpoint_root / f"checkpoint-{step}"
        manifest = json.loads((path / "checkpoint_manifest.json").read_text())
        if manifest["status"] != "complete" or manifest["run_id"] != payload["run_id"]:
            raise ValueError("Wrong or incomplete checkpoint")
        for name in ("adapter_model.safetensors", "adapter_config.json"):
            digest = hashlib.sha256((path / name).read_bytes()).hexdigest()
            if digest != manifest["files"][name]["sha256"]:
                raise ValueError("Checkpoint adapter fails its saved manifest")
        paths[f"cp{step}"] = path
    half = Path("/tmp/gemma-diagnostic-half")
    half.mkdir(exist_ok=True)
    shutil.copyfile(
        paths["cp1022"] / "adapter_model.safetensors", half / "adapter_model.safetensors"
    )
    config = json.loads((paths["cp1022"] / "adapter_config.json").read_text())
    config["lora_alpha"] //= 2
    (half / "adapter_config.json").write_text(json.dumps(config))
    paths["cp1022-half"] = half
    yield persist(
        {
            "kind": "verified_adapters",
            "backend": "sweep",
            "variants": list(paths),
            "scaling": {"cp1022": 1.0, "cp1022-half": 0.5},
        },
        payload,
        "sweep",
        experiment,
    )
    engine = LLM(
        model=payload["model"],
        revision=payload["revision"],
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
        max_tokens=payload["max_new_tokens"],
        repetition_penalty=1.0,
        stop_token_ids=payload["stop_token_ids"],
        seed=42,
    )
    variants = payload.get("variants", ["base", "cp1022", "cp300", "cp511", "cp1022-half"])
    if not variants or len(set(variants)) != len(variants) or not set(variants) <= {"base", *paths}:
        raise ValueError("Unknown or repeated diagnostic variants")
    for adapter_id, variant in enumerate(variants, start=1):
        request = (
            None if variant == "base" else LoRARequest(variant, adapter_id, str(paths[variant]))
        )
        for start in range(0, len(payload["rows"]), 32):
            samples = payload["rows"][start : start + 32]
            prompts = [{"prompt_token_ids": row["fixed_ids"]} for row in samples]
            outputs = engine.generate(prompts, params, lora_request=request, use_tqdm=False)
            for sample, output in zip(samples, outputs, strict=True):
                generated = output.outputs[0]
                yield persist(
                    {
                        "kind": "case",
                        "backend": "sweep",
                        "variant": variant,
                        "id": sample["id"],
                        "prompt_tokens": len(sample["fixed_ids"]),
                        "output_ids": list(generated.token_ids),
                        "raw": generated.text,
                        "finish_reason": generated.finish_reason,
                    },
                    payload,
                    "sweep",
                    experiment,
                )
        yield persist(
            {
                "kind": "variant_complete",
                "backend": "sweep",
                "variant": variant,
                "n": len(payload["rows"]),
            },
            payload,
            "sweep",
            experiment,
        )
    yield persist({"kind": "complete", "backend": "sweep"}, payload, "sweep", experiment)


@app.local_entrypoint()
def main(backend: str, experiment: str = "runtime-v1", payload_name: str = ""):
    import os

    if backend not in {"hf", "vllm", "sweep"}:
        raise ValueError("Choose hf, vllm or sweep explicitly; importing this app runs no GPU")
    if not experiment.replace("-", "").isalnum():
        raise ValueError("Experiment must be an alphanumeric tag")
    folder = ROOT / "outputs/training/gemma_runtime_diagnostic"
    if payload_name and (
        Path(payload_name).name != payload_name or not payload_name.endswith(".json")
    ):
        raise ValueError("Payload must be a JSON filename in the diagnostic directory")
    payload_path = folder / (
        payload_name or ("full_payload.json" if backend == "sweep" else "payload.json")
    )
    payload = json.loads(payload_path.read_text(encoding="utf-8"))
    destination = folder / f"{experiment}-{backend}.jsonl"
    if destination.exists():
        raise FileExistsError("Refusing to overwrite diagnostic evidence; use a new experiment tag")
    function = {"hf": hf, "vllm": vllm, "sweep": sweep}[backend]
    with destination.open("x", encoding="utf-8") as stream:
        count = 0
        for row in function.remote_gen(payload, experiment):
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
            count += row["kind"] == "case"
            if row["kind"] == "case" and count % 32:
                continue
            print(
                json.dumps(
                    {
                        key: row[key]
                        for key in ("kind", "backend", "id", "mode", "format", "variant")
                        if key in row
                    }
                )
            )
