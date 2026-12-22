#!/bin/bash
# Install vLLM, fetch the base model and the adapter, then serve both on 127.0.0.1:8000.
set -e
export PATH=$HOME/.local/bin:$PATH HF_HOME=/workspace/hf
command -v uv >/dev/null || (curl -LsSf https://astral.sh/uv/install.sh | sh)
cd /workspace
[ -d vl ] || uv venv -p 3.12 vl
uv pip install -p vl/bin/python vllm==0.34.0 huggingface_hub
echo "== installed"
vl/bin/hf download google/gemma-4-E4B-it --revision 4ecc2ba63bcac23ba4a767fc87025b1450f84c9c >/dev/null
vl/bin/hf download huyicpc/vibird-gemma-cp1022-alpha16 --local-dir /workspace/adapter >/dev/null
sha256sum adapter/adapter_model.safetensors; grep -E '"(r|lora_alpha)"' adapter/adapter_config.json
echo "== downloaded"
exec vl/bin/vllm serve google/gemma-4-E4B-it --revision 4ecc2ba63bcac23ba4a767fc87025b1450f84c9c \
  --served-model-name gemma-4-e4b --host 127.0.0.1 --port 8000 --max-model-len 8192 \
  --gpu-memory-utilization 0.92 --dtype auto --language-model-only --max-num-seqs 64 \
  --max-num-batched-tokens 2048 --kv-cache-memory-bytes 3221225472 \
  --enable-lora --max-lora-rank 16 --lora-modules gemma-sft=/workspace/adapter
