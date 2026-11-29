"""Recipe boundaries and remainder accounting, without downloads or model loading."""

import copy

import pytest
import yaml

from vitext2sql.training.config import (
    CONFIG_PATH,
    MODEL_ID,
    QLORA_CONFIG_PATH,
    resolve_config,
    resolve_schedule,
)


@pytest.fixture
def recipe(tmp_path):
    config = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    models = tmp_path / "configs/models.yaml"
    models.parent.mkdir()
    models.write_text(
        yaml.safe_dump(
            {
                "defaults": {"max_model_len": 16384},
                "models": {"qwen2.5-coder-7b": {"hf_id": MODEL_ID, "revision": "a" * 40}},
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "uv.lock").write_text("isolated lock contents\n", encoding="utf-8")
    path = tmp_path / "recipe.yaml"
    return tmp_path, path, config


@pytest.mark.parametrize(
    "mutation",
    [
        {"language": "en"},
        {"schema_version": True},
        {"training": {"packing": True}},
        {"training": {"dataloader_drop_last": True}},
        {"training": {"flush_accumulation_at_epoch_end": False}},
        {"training": {"world_size": 2}},
        {"training": {"max_length": 32768}},
        {"training": {"learning_rate": float("nan")}},
        {"training": {"gradient_accumulation_steps": 0}},
        {"evaluation": {"sql_timeout_s": 30}},
        {"evaluation": {"do_sample": True}},
        {"logging": {"save_only_model": True}},
        {"logging": {"logging_nan_inf_filter": True}},
        {"quantization": {"load_in_4bit": 1}},
        {"quantization": {"load_in_4bit": True}},  # incomplete NF4 section
    ],
)
def test_recipe_rejects_unsupported_or_silently_changed_contract(recipe, mutation):
    root, path, config = recipe
    for key, value in mutation.items():
        if isinstance(value, dict):
            config[key] = {**(config[key] or {}), **value}
        else:
            config[key] = value
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    with pytest.raises(ValueError):
        resolve_config(path, root=root)


def test_recipe_rejects_secret_fields_without_echoing_their_value(recipe):
    root, path, config = recipe
    secret = "private-value-not-for-logs"
    config["lora"]["api_key"] = secret
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    with pytest.raises(ValueError) as error:
        resolve_config(path, root=root)
    assert secret not in str(error.value)


def test_recipe_does_not_accept_floating_model_revision(recipe):
    root, path, config = recipe
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    models = root / "configs/models.yaml"
    registry = yaml.safe_load(models.read_text(encoding="utf-8"))
    registry["models"]["qwen2.5-coder-7b"]["revision"] = "main"
    models.write_text(yaml.safe_dump(registry), encoding="utf-8")
    with pytest.raises(ValueError):
        resolve_config(path, root=root)


@pytest.mark.parametrize(
    "samples,batch,accumulation,epochs,updates,total,last,warmup",
    [
        (8162, 1, 16, 2, 511, 1022, 2, 31),
        (16, 2, 4, 2, 2, 4, 8, 1),
        (17, 2, 4, 2, 3, 6, 1, 1),
        (1, 1, 16, 1, 1, 1, 1, 1),
    ],
)
def test_schedule_keeps_the_remainder_and_counts_only_optimizer_updates(
    samples, batch, accumulation, epochs, updates, total, last, warmup
):
    config = {
        "training": {
            "per_device_train_batch_size": batch,
            "gradient_accumulation_steps": accumulation,
            "num_train_epochs": epochs,
            "world_size": 1,
            "warmup_ratio": 0.03,
        }
    }
    original = copy.deepcopy(config)
    schedule = resolve_schedule(config, samples)
    assert schedule["optimizer_updates_per_epoch"] == updates
    assert schedule["total_optimizer_updates"] == total
    assert schedule["last_update_samples"] == last
    assert schedule["warmup_steps"] == warmup
    assert (updates - 1) * schedule["effective_batch_size"] + last == samples
    assert config == original


@pytest.mark.parametrize("source", [CONFIG_PATH, QLORA_CONFIG_PATH])
def test_bf16_lora_and_first_run_qlora_recipes_both_resolve(recipe, source):
    root, path, _ = recipe
    config = yaml.safe_load(source.read_text(encoding="utf-8"))
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    resolved = resolve_config(path, root=root)
    assert (resolved["quantization"] is None) == (source == CONFIG_PATH)


def test_bf16_recipe_differs_from_the_first_run_only_in_quantization():
    bf16 = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    qlora = yaml.safe_load(QLORA_CONFIG_PATH.read_text(encoding="utf-8"))
    assert bf16["quantization"] is None and qlora["quantization"]["load_in_4bit"] is True
    assert {k: v for k, v in bf16.items() if k != "quantization"} == {
        k: v for k, v in qlora.items() if k != "quantization"
    }
