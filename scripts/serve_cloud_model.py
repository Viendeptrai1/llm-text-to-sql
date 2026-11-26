"""Serve a frozen base or LoRA via localhost OpenAI-compatible greedy chat.

The SSH host's newer vLLM no longer supports bitsandbytes. This server uses the
same Transformers/PEFT NF4 loading policy as the T4 dev benchmark instead.
Startup is offline, GPU-pinned, and refuses to evict another process.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import socket
import sys
import threading
import time
import traceback
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version
from pathlib import Path


def preflight(config: dict, profile: str) -> None:
    entry = config["profiles"][profile]
    snapshot = Path(config["model_snapshot"])
    if snapshot.name != config["revision"] or not (snapshot / "config.json").is_file():
        raise RuntimeError("The pinned base snapshot is not cached.")
    index = json.loads((snapshot / "model.safetensors.index.json").read_text())
    for name in set(index["weight_map"].values()):
        if not (snapshot / name).is_file():
            raise RuntimeError(f"Missing base model shard: {name}")
    if profile == "sft":
        adapter = Path(config["adapter_directory"])
        adapter_config = json.loads((adapter / "adapter_config.json").read_text())
        if (
            adapter_config["base_model_name_or_path"] != config["hf_id"]
            or adapter_config["revision"] != config["revision"]
        ):
            raise RuntimeError("Adapter and base model identity differ.")
        digest = hashlib.sha256()
        with (adapter / "adapter_model.safetensors").open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != config["adapter_sha256"]:
            raise RuntimeError("Selected adapter SHA-256 mismatch.")
    import subprocess

    output = subprocess.check_output(
        [
            "nvidia-smi",
            "-i",
            entry["gpu_uuid"],
            "--query-gpu=index,memory.free",
            "--format=csv,noheader,nounits",
        ],
        text=True,
        timeout=15,
    )
    index, free_mib = next(csv.reader(output.splitlines(), skipinitialspace=True))
    if int(index) != entry["gpu_index"] or float(free_mib) < 12000:
        raise RuntimeError("Assigned GPU identity or available VRAM does not match.")
    processes = subprocess.check_output(
        [
            "nvidia-smi",
            "-i",
            entry["gpu_uuid"],
            "--query-compute-apps=pid",
            "--format=csv,noheader,nounits",
        ],
        text=True,
        timeout=15,
    ).strip()
    if processes:
        raise RuntimeError("Assigned GPU is occupied; refusing to evict existing work.")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", entry["port"]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--profile", choices=("base", "sft"), required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    entry = config["profiles"][args.profile]
    preflight(config, args.profile)
    os.environ.update(
        CUDA_VISIBLE_DEVICES=entry["gpu_uuid"],
        CUDA_DEVICE_ORDER="PCI_BUS_ID",
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        OMP_NUM_THREADS="4",
        TOKENIZERS_PARALLELISM="false",
    )
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
        raise RuntimeError("Expected exactly the one assigned CUDA device.")
    torch.set_num_threads(4)
    torch.manual_seed(42)
    tokenizer = AutoTokenizer.from_pretrained(
        config["model_snapshot"],
        local_files_only=True,
        trust_remote_code=False,
    )
    model = AutoModelForCausalLM.from_pretrained(
        config["model_snapshot"],
        local_files_only=True,
        trust_remote_code=False,
        quantization_config=BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
        ),
        dtype=torch.float16,
        device_map={"": 0},
        attn_implementation="sdpa",
    )
    if args.profile == "sft":
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, config["adapter_directory"], is_trainable=False)
    model.eval()
    for name in ("temperature", "top_p", "top_k"):
        setattr(model.generation_config, name, None)
    model.generation_config.do_sample = False
    # Qwen's generation_config.json sets repetition_penalty 1.1; the dev benchmark and the
    # tune evaluation decode with 1.0, so pin it (and the EOS list) to the evaluated setup.
    model.generation_config.repetition_penalty = 1.0
    eos_ids = list(model.generation_config.eos_token_id or [])
    if isinstance(model.generation_config.eos_token_id, int):
        eos_ids = [model.generation_config.eos_token_id]
    if tokenizer.eos_token_id is not None and tokenizer.eos_token_id not in eos_ids:
        eos_ids.append(tokenizer.eos_token_id)
    lock = threading.Lock()
    runtime = {
        "generation": {
            "do_sample": False,
            "num_beams": 1,
            "repetition_penalty": 1.0,
            "eos_token_id": eos_ids,
        },
        "profile": args.profile,
        "served_name": entry["served_name"],
        "gpu_index": entry["gpu_index"],
        "gpu_uuid": entry["gpu_uuid"],
        "gpu_name": torch.cuda.get_device_name(0),
        "pid": os.getpid(),
        "hf_id": config["hf_id"],
        "revision": config["revision"],
        "adapter_sha256": config["adapter_sha256"] if args.profile == "sft" else None,
        "backend": "transformers+peft",
        "quantization": "NF4 double quantization",
        "compute_dtype": "float16",
        "max_model_len": config["max_model_len"],
        "versions": {
            name: version(name)
            for name in ("torch", "transformers", "peft", "bitsandbytes", "tokenizers")
        },
    }

    class Handler(BaseHTTPRequestHandler):
        def respond(self, status: int, body: dict) -> None:
            payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self) -> None:
            if self.path == "/health":
                self.respond(200, {"status": "ready", **runtime})
            elif self.path == "/v1/models":
                self.respond(
                    200,
                    {
                        "object": "list",
                        "data": [
                            {
                                "id": entry["served_name"],
                                "object": "model",
                                "created": 0,
                                "owned_by": "local",
                                "root": config["hf_id"],
                            }
                        ],
                    },
                )
            else:
                self.respond(404, {"error": {"message": "Unknown endpoint"}})

        def do_POST(self) -> None:
            if self.path != "/v1/chat/completions":
                self.respond(404, {"error": {"message": "Unknown endpoint"}})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 2 * 1024 * 1024:
                    raise ValueError("Request must have a body no larger than 2 MiB.")
                request = json.loads(self.rfile.read(length))
                if not isinstance(request, dict):
                    raise ValueError("Expected a JSON object.")
                unsupported = set(request) - {
                    "model",
                    "messages",
                    "max_tokens",
                    "max_completion_tokens",
                    "temperature",
                    "stream",
                    "n",
                }
                if unsupported:
                    raise ValueError(f"Unsupported request fields: {sorted(unsupported)}")
                if request.get("model") != entry["served_name"]:
                    raise ValueError(f"Use model={entry['served_name']!r} on this endpoint.")
                if request.get("stream", False) or request.get("temperature", 0) != 0:
                    raise ValueError(
                        "This evaluation server supports non-streaming greedy decoding."
                    )
                if request.get("n", 1) != 1:
                    raise ValueError("Only n=1 is supported.")
                messages = request.get("messages")
                if not isinstance(messages, list) or not messages:
                    raise ValueError("messages must be a non-empty list.")
                for message in messages:
                    if (
                        not isinstance(message, dict)
                        or message.get("role") not in ("system", "user", "assistant")
                        or not isinstance(message.get("content"), str)
                    ):
                        raise ValueError("Messages must have a text content and supported role.")
                max_tokens = request.get("max_completion_tokens", request.get("max_tokens", 1024))
                if type(max_tokens) is not int or not 1 <= max_tokens <= config["max_model_len"]:
                    raise ValueError("Invalid max_tokens.")
                with lock, torch.inference_mode():
                    inputs = tokenizer.apply_chat_template(
                        messages,
                        tokenize=True,
                        add_generation_prompt=True,
                        return_tensors="pt",
                        return_dict=True,
                    ).to("cuda:0")
                    prompt_tokens = inputs["input_ids"].shape[1]
                    if prompt_tokens + max_tokens > config["max_model_len"]:
                        raise ValueError(
                            "Prompt plus requested output exceeds context; no truncation."
                        )
                    output = model.generate(
                        **inputs,
                        max_new_tokens=max_tokens,
                        do_sample=False,
                        num_beams=1,
                        repetition_penalty=1.0,
                        eos_token_id=eos_ids,
                        pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id,
                        use_cache=True,
                    )
                    generated = output[0, prompt_tokens:]
                    completion_tokens = len(generated)
                    text = tokenizer.decode(generated, skip_special_tokens=True)
                self.respond(
                    200,
                    {
                        "id": "chatcmpl-" + uuid.uuid4().hex,
                        "object": "chat.completion",
                        "created": int(time.time()),
                        "model": entry["served_name"],
                        "choices": [
                            {
                                "index": 0,
                                "message": {"role": "assistant", "content": text},
                                "finish_reason": "length"
                                if completion_tokens == max_tokens
                                else "stop",
                            }
                        ],
                        "usage": {
                            "prompt_tokens": prompt_tokens,
                            "completion_tokens": completion_tokens,
                            "total_tokens": prompt_tokens + completion_tokens,
                        },
                    },
                )
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                self.respond(400, {"error": {"message": str(exc), "type": "invalid_request_error"}})
            except (BrokenPipeError, ConnectionResetError):
                return
            except Exception:
                traceback.print_exc(file=sys.stderr)
                self.respond(
                    500, {"error": {"message": "Inference failed; inspect the service journal."}}
                )

    (args.config.parent / f"runtime-{args.profile}.json").write_text(
        json.dumps(runtime, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"ready": True, **runtime}), flush=True)
    ThreadingHTTPServer(("127.0.0.1", entry["port"]), Handler).serve_forever()


if __name__ == "__main__":
    main()
