"""Shared notebook orchestration. Commands are previews until execute=True is passed."""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

UV = ["uv", "run", "--locked", "--group", "modal"]


def settings(repo, model=None):
    from vitext2sql.modal_training import resolve_runtime_settings

    value = json.loads(
        (repo / "notebooks/sft/configs/modal_training_runtime.json").read_text(encoding="utf-8")
    )
    return resolve_runtime_settings(value, model or os.environ.get("VITS_SFT_MODEL"))


def command_environment(repo, extra=None):
    config = settings(repo, (extra or {}).get("VITS_SFT_MODEL"))
    env = os.environ.copy()
    for key in (
        "MODAL_TOKEN_ID",
        "MODAL_TOKEN_SECRET",
        "MODAL_OAUTH_REFRESH_TOKEN",
        "MODAL_OAUTH_CLIENT_ID",
        "MODAL_OAUTH_CLIENT_SECRET",
        "MODAL_OAUTH_JWT_KEY",
    ):
        env.pop(key, None)
    env.update(MODAL_PROFILE=config["profile"], MODAL_ENVIRONMENT=config["environment"])
    env.update(extra or {})
    return env


def verify_workspace(repo):
    """Read account/environment metadata before any remote notebook operation."""
    config = settings(repo)
    env = command_environment(repo)
    profiles = subprocess.run(
        [*UV, "modal", "profile", "list", "--json"],
        cwd=repo,
        env=env,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    rows = json.loads(profiles.stdout)
    selected = next((row for row in rows if row["name"] == config["profile"]), None)
    if selected is None or selected["workspace"] != config["workspace"]:
        raise ValueError(
            f"Profile must connect to workspace {config['workspace']}. Check modal profile list."
        )
    environments = subprocess.run(
        [*UV, "modal", "environment", "list", "--json", "--profile", config["profile"]],
        cwd=repo,
        env=env,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if not any(row["name"] == config["environment"] for row in json.loads(environments.stdout)):
        raise ValueError("Configured Modal environment does not exist in the selected workspace")
    return {
        "profile": config["profile"],
        "workspace": selected["workspace"],
        "environment": config["environment"],
    }


def run_command(repo, arguments, *, execute=False, remote=False, extra_env=None, json_output=False):
    """Preview argv in Windows CMD format, or explicitly execute one operation."""
    arguments = [str(item) for item in arguments]
    print(subprocess.list2cmdline(arguments))
    if extra_env:
        print("Environment variable names:", ", ".join(sorted(extra_env)))
    if not execute:
        return None
    if remote:
        print(verify_workspace(repo))
    result = subprocess.run(
        arguments,
        cwd=repo,
        env=command_environment(repo, extra_env),
        check=True,
        text=True,
        encoding="utf-8",
        capture_output=json_output,
    )
    if json_output:
        value = json.loads(result.stdout)
        print(json.dumps(value, ensure_ascii=False, indent=2))
        return value
    return None


def save_session(path, session, *, execute=False):
    """Persist job identifiers outside tracked notebooks, with an explicit write action."""
    print("Session file:", path)
    if execute:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(session, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(path)


def prepare_adapters(repo, model, run_id, steps, *, execute=False):
    """Copy adapter files using explicit profile/environment and platform-native local paths."""
    if not run_id:
        print("Fill SESSION['run_id'] after training finishes.")
        return
    if not re.fullmatch(r"[0-9]{8}T[0-9]{12}Z-[0-9a-f]{32}", run_id):
        raise ValueError("Use the complete run ID from the training result")
    config = settings(repo, model)
    scope = ["--profile", config["profile"], "--env", config["environment"]]
    observations = {}
    for step in steps:
        local = repo / "outputs/training/notebook_sessions" / model / run_id / f"checkpoint-{step}"
        if execute:
            local.mkdir(parents=True, exist_ok=True)
        for name in ("adapter_config.json", "adapter_model.safetensors"):
            run_command(
                repo,
                [
                    *UV,
                    "modal",
                    "volume",
                    "get",
                    config["volumes"]["backups"],
                    f"/{run_id}/checkpoints/checkpoint-{step}/{name}",
                    local / name,
                    "--force",
                    *scope,
                ],
                execute=execute,
                remote=True,
            )
        if execute:
            from vitext2sql.training.config import (
                CONFIG_PATH,
                file_digest,
                lora_targets,
                resolve_config,
            )

            expected = resolve_config(CONFIG_PATH, root=repo, model_key=model)
            adapter = json.loads((local / "adapter_config.json").read_text(encoding="utf-8"))
            fields = {
                "base_model_name_or_path": expected["model"]["hf_id"],
                "revision": expected["model"]["revision"],
                "r": expected["lora"]["r"],
                "lora_alpha": expected["lora"]["lora_alpha"],
                "lora_dropout": expected["lora"]["lora_dropout"],
                "bias": "none",
                "task_type": "CAUSAL_LM",
            }
            if any(adapter.get(key) != value for key, value in fields.items()):
                raise ValueError("Downloaded adapter differs from the selected model/LoRA recipe")
            targets = adapter.get("target_modules")
            expected_targets = lora_targets(expected)
            if isinstance(expected_targets, list):
                matches = isinstance(targets, list) and sorted(targets) == sorted(expected_targets)
            else:
                matches = targets == expected_targets
            if not matches or adapter.get("use_dora", False) or adapter.get("use_rslora", False):
                raise ValueError(
                    "Downloaded adapter target modules or scaling do not match the recipe"
                )
            observations[str(step)] = {
                "adapter_config_sha256": file_digest(local / "adapter_config.json"),
                "adapter_sha256": file_digest(local / "adapter_model.safetensors"),
                "remote_path": f"/adapters/{model}/{run_id}/checkpoint-{step}",
            }
        run_command(
            repo,
            [
                *UV,
                "modal",
                "volume",
                "put",
                "vits-adapters",
                local,
                f"/{model}/{run_id}/checkpoint-{step}",
                "--force",
                *scope,
            ],
            execute=execute,
            remote=True,
        )
    return observations


def verify_inference_endpoint(endpoint, model, hf_id, adapters, api_key):
    """Inspect vLLM's model cards before spending requests on the tune split."""
    request = Request(
        endpoint.rstrip("/") + "/models", headers={"Authorization": f"Bearer {api_key}"}
    )
    # A deployed Modal Server can return 503 while vLLM is still importing or
    # loading weights. Wait within its startup budget rather than stopping it.
    deadline = time.monotonic() + 1200
    while True:
        try:
            with urlopen(request, timeout=min(60, max(1, deadline - time.monotonic()))) as response:
                data = json.load(response)["data"]
            break
        except (HTTPError, URLError, TimeoutError) as error:
            if isinstance(error, HTTPError) and error.code not in {502, 503, 504}:
                raise
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise
            print("Inference endpoint warming up; waiting for /v1/models.", flush=True)
            time.sleep(min(5, remaining))
    cards = {card["id"]: card for card in data}
    base = cards.get(model, {})
    if base.get("root") != hf_id or base.get("max_model_len") != 16384:
        raise ValueError("Endpoint base model or context differs from the SFT comparison setup")
    for step, adapter in adapters.items():
        card = cards.get(f"{model}-sft-{step}", {})
        if card.get("parent") != model or card.get("root") != adapter["remote_path"]:
            raise ValueError("Endpoint is serving a different checkpoint or base model")
    return data


def evaluation_arguments(repo, model, run_id, step, split, data_dir):
    """Use the existing evaluation runner and checkpoint selection output convention."""
    from scripts.select_sft_checkpoint import served_name, tag

    subset = ["--split", "train", "--subset", "tune"] if split == "tune" else ["--split", "dev"]
    return [
        *UV,
        "vits-run",
        "--dataset",
        "vibird",
        *subset,
        "--lang",
        "vi",
        "--model",
        model,
        "--served-model",
        served_name(model, step),
        "--method",
        "zero_shot",
        "--workers",
        "16",
        "--eval-workers",
        "1",
        "--timeout",
        "none",
        "--sample-rows",
        "0",
        "--column-descriptions",
        data_dir / "processed/vibird_sft_vi/metadata.jsonl",
        "--tag",
        tag(run_id, step),
    ]


def show_dev_results(repo, model, run_id):
    from scripts.select_sft_checkpoint import run_dir

    selection = json.loads(
        (repo / "outputs/training/notebook_sessions" / model / "selection.json").read_text(
            encoding="utf-8"
        )
    )
    if selection["model"] != model or selection["run_id"] != run_id:
        raise ValueError("Selection belongs to another model or training run")
    step = selection["selected_step"]
    metrics = []
    for checkpoint in (0, step):
        value = json.loads(
            (run_dir(model, run_id, checkpoint, "dev") / "metrics.json").read_text(encoding="utf-8")
        )
        if value["n"] != 1534 or value.get("missing_predictions") != 0:
            raise ValueError("Dev evaluation requires complete coverage of all 1534 records")
        metrics.append(value)
    return {
        "model": model,
        "selected_step": step,
        "n": 1534,
        "base_ex": metrics[0]["ex"],
        "sft_ex": metrics[1]["ex"],
        "gain_percentage_points": metrics[1]["ex"] - metrics[0]["ex"],
    }
