"""The SFT recipe on both base models: one shared recipe, model handling in SFT_MODELS."""

import re
from types import SimpleNamespace

import pytest
import yaml

from vitext2sql.training.config import (
    CONFIG_PATH,
    GEMMA_CONFIG_PATH,
    default_output,
    lora_targets,
    resolve_config,
    target_end_id,
)


def test_gemma_recipe_differs_from_qwen_only_in_the_base_model():
    qwen, gemma = resolve_config(CONFIG_PATH), resolve_config(GEMMA_CONFIG_PATH)
    assert gemma["model"]["hf_id"] == "google/gemma-4-E4B-it"
    assert gemma["quantization"] is None
    for key in ("model_key", "model", "sources"):
        qwen.pop(key), gemma.pop(key)
    assert qwen == gemma
    assert default_output(GEMMA_CONFIG_PATH).name == "gemma-4-e4b"


def test_gemma_lora_targets_only_the_text_decoder():
    gemma = resolve_config(GEMMA_CONFIG_PATH)
    pattern = lora_targets(gemma)
    assert isinstance(pattern, str)  # PEFT full-matches a string against module names
    for name in (
        "model.language_model.layers.0.self_attn.q_proj",
        "model.language_model.layers.41.mlp.down_proj",
    ):
        assert re.fullmatch(pattern, name)
    for name in (
        "model.vision_tower.encoder.layers.0.self_attn.q_proj",
        "model.audio_tower.layers.0.self_attn.q_proj",
        "model.language_model.layers.0.self_attn.q_norm",
    ):
        assert not re.fullmatch(pattern, name)
    assert lora_targets(resolve_config(CONFIG_PATH)) == gemma["lora"]["target_modules"]


def test_target_end_is_the_turn_token_for_gemma_and_eos_for_qwen():
    class Tokenizer(SimpleNamespace):
        def convert_tokens_to_ids(self, tokens):
            return [{"<turn|>": 106}.get(token, 3) for token in tokens]

    tokenizer = Tokenizer(eos_token_id=1, unk_token_id=3)
    assert target_end_id(tokenizer, resolve_config(GEMMA_CONFIG_PATH)) == 106
    assert target_end_id(tokenizer, resolve_config(CONFIG_PATH)) == 1
    missing = Tokenizer(eos_token_id=1, unk_token_id=106)
    with pytest.raises(ValueError, match="turn-end"):
        target_end_id(missing, resolve_config(GEMMA_CONFIG_PATH))


def test_unknown_base_model_and_gemma_qlora_are_refused(tmp_path):
    recipe = yaml.safe_load(GEMMA_CONFIG_PATH.read_text(encoding="utf-8"))
    path = tmp_path / "recipe.yaml"
    path.write_text(yaml.safe_dump({**recipe, "model_key": "llama"}), encoding="utf-8")
    with pytest.raises(ValueError, match="must be one of"):
        resolve_config(path)
    nf4 = {
        "load_in_4bit": True,
        "bnb_4bit_quant_type": "nf4",
        "bnb_4bit_use_double_quant": True,
        "bnb_4bit_compute_dtype": "bfloat16",
    }
    path.write_text(yaml.safe_dump({**recipe, "quantization": nf4}), encoding="utf-8")
    with pytest.raises(ValueError, match="QLoRA"):
        resolve_config(path)


def test_gemma_text_attention_follows_the_recipe():
    from vitext2sql.training.config import SFT_MODELS

    gemma = SFT_MODELS["gemma-4-e4b"]["attention"]
    recipe = resolve_config(GEMMA_CONFIG_PATH)["training"]["attn_implementation"]
    assert gemma[""] == gemma["text_config"] == recipe
    assert gemma["audio_config"] == "eager"  # no SDPA in the (unused) audio tower
