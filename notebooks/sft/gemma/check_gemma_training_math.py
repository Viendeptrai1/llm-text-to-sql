"""CPU mathematical checks on a small Gemma text model in the exact training stack."""

import json
from pathlib import Path

import modal

from notebooks.sft.gemma.diagnose_gemma_runtime import hf_image, volumes

if modal.is_local():
    hf_image = hf_image.add_local_file(
        Path(__file__).resolve().with_name("diagnose_gemma_runtime.py"),
        "/root/notebooks/sft/gemma/diagnose_gemma_runtime.py",
        copy=True,
    )
app = modal.App("vits-gemma-training-math-cpu")


@app.function(image=hf_image, cpu=2, memory=8192, timeout=600, volumes=volumes)
def check():
    import copy
    import traceback
    from importlib.metadata import version

    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import Gemma4ForCausalLM, Gemma4TextConfig

    r = {
        "device": "cpu",
        "packages": {p: version(p) for p in ("torch", "transformers", "peft")},
        "weights_updated": False,
    }
    try:
        torch.set_num_threads(2)
        torch.manual_seed(7)
        config_path = Path(
            "/root/.cache/huggingface/hub/models--google--gemma-4-E4B-it/snapshots/4ecc2ba63bcac23ba4a767fc87025b1450f84c9c/config.json"
        )
        kwargs = json.loads(config_path.read_text())["text_config"]
        kwargs.update(
            hidden_size=32,
            intermediate_size=64,
            num_attention_heads=4,
            num_key_value_heads=2,
            head_dim=8,
            global_head_dim=16,
            num_global_key_value_heads=2,
            vocab_size=128,
            vocab_size_per_layer_input=128,
            hidden_size_per_layer_input=8,
            max_position_embeddings=128,
            sliding_window=32,
            use_cache=False,
        )
        # Fresh constructor rebuilds the per-layer heterogeneity tables.
        # Keep all 42 layers, the original attention pattern and 18 KV-shared layers.
        c = Gemma4TextConfig(**kwargs)
        c._attn_implementation = "sdpa"
        base = Gemma4ForCausalLM(c)
        base = get_peft_model(
            base,
            LoraConfig(
                r=2,
                lora_alpha=4,
                lora_dropout=0.05,
                target_modules=[
                    "q_proj",
                    "k_proj",
                    "v_proj",
                    "o_proj",
                    "gate_proj",
                    "up_proj",
                    "down_proj",
                ],
                task_type="CAUSAL_LM",
            ),
        )
        with torch.no_grad():
            for n, p in base.named_parameters():
                if "lora_" in n:
                    p.normal_(0, 0.03)
        torch.manual_seed(9)
        ids = torch.randint(3, 128, (2, 64))
        mask = torch.ones_like(ids)
        mask[1, -4:] = 0
        labels = ids.clone()
        labels[:, :24] = -100
        labels[1, -4:] = -100
        positions = (labels[:, 1:] != -100).any(0).nonzero().flatten()

        def run(gc, subset):
            model = copy.deepcopy(base)
            model.train()
            model.enable_input_require_grads()
            if gc:
                model.gradient_checkpointing_enable(
                    gradient_checkpointing_kwargs={"use_reentrant": False}
                )
            else:
                model.gradient_checkpointing_disable()
            torch.manual_seed(123)
            out = model(
                input_ids=ids,
                attention_mask=mask,
                use_cache=False,
                logits_to_keep=positions if subset else 0,
                return_dict=True,
            )
            logits = out.logits if subset else out.logits[:, :-1]
            target = labels[:, positions + 1] if subset else labels[:, 1:]
            loss = torch.nn.functional.cross_entropy(
                logits.float().reshape(-1, 128),
                target.reshape(-1),
                ignore_index=-100,
                reduction="sum",
            )
            loss.backward()
            grads = {
                n: p.grad.detach().clone()
                for n, p in model.named_parameters()
                if p.requires_grad and p.grad is not None
            }
            return float(loss.detach()), grads

        full = run(False, False)
        subset = run(False, True)
        gc = run(True, True)

        def compare(a, b):
            assert set(a[1]) == set(b[1])
            err = sum((a[1][k] - b[1][k]).square().sum().item() for k in a[1])
            norm = sum(a[1][k].square().sum().item() for k in a[1])
            return {
                "loss_a": a[0],
                "loss_b": b[0],
                "gradient_relative_l2": (err / norm) ** 0.5,
                "gradient_max_abs": max((a[1][k] - b[1][k]).abs().max().item() for k in a[1]),
                "gradient_tensors": len(a[1]),
            }

        r.update(
            {
                "config": c.to_dict(),
                "selected_vs_full": compare(full, subset),
                "checkpointing_vs_no_checkpointing": compare(subset, gc),
            }
        )
    except Exception:
        r["error"] = traceback.format_exc()
    return json.dumps(r)


@app.local_entrypoint()
def main():
    r = json.loads(check.remote())
    out = Path.cwd() / "outputs/training/gemma_runtime_diagnostic/training_math_cpu.json"
    out.write_text(json.dumps(r, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in r.items() if k != "config"}))
