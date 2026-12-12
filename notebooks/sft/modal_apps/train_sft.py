"""Deployable CPU preflight + serialized A100 training functions; import starts no job.

Use scripts/modal_train_job.py for clean-source deploy and explicit dispatch. One app per
base model: VITS_SFT_MODEL (set by `modal_train_job.py --model`) picks the dependency
group, app name and recipe from modal_training.MODELS; Qwen is the default.
This app never serves vLLM and never runs dev evaluation.
"""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import modal


def _digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _models(path):
    """modal_training.MODELS from the committed file (stdlib-only module)."""
    spec = importlib.util.spec_from_file_location("_vits_modal_models", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if modal.is_local():
    root = Path(__file__).resolve().parents[3]
    for name, expected in json.loads(os.environ.get("VITS_MODAL_DEPLOY_INPUTS", "{}")).items():
        if _digest(root / name) != expected:
            raise ValueError("Deploy input changed after the clean committed snapshot")
    settings = json.loads(
        (root / "notebooks/sft/configs/modal_training_runtime.json").read_text(encoding="utf-8")
    )
    runtime_models = _models(root / "src/vitext2sql/modal_training.py")
    model = os.environ.get("VITS_SFT_MODEL", runtime_models.DEFAULT_MODEL)
    settings = runtime_models.resolve_runtime_settings(settings, model)
    spec = runtime_models.model_spec(model)
    exported = subprocess.run(
        [
            "uv",
            "export",
            "--frozen",
            "--no-default-groups",
            "--group",
            spec["group"],
            "--group",
            "modal",
            "--no-emit-project",
            "--no-hashes",
            "--no-header",
            "--format",
            "requirements.txt",
        ],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    requirements = [
        line.strip()
        for line in exported.stdout.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    environment = {
        "VITS_MODAL_SETTINGS": json.dumps(settings, sort_keys=True),
        "VITS_SFT_MODEL": model,
        "VITS_APP": settings["app"] + spec["app_suffix"],
        "VITS_MODAL_REQUIREMENTS": base64.b64encode(json.dumps(requirements).encode()).decode(),
        "VITS_IMAGE_LOCK_SHA256": _digest(root / "uv.lock"),
        "VITS_IMAGE_PYPROJECT_SHA256": _digest(root / "pyproject.toml"),
        "HF_HOME": "/hf-cache",
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "TOKENIZERS_PARALLELISM": "false",
        "PYTHONUNBUFFERED": "1",
    }
else:
    settings = json.loads(os.environ["VITS_MODAL_SETTINGS"])
    requirements = json.loads(base64.b64decode(os.environ["VITS_MODAL_REQUIREMENTS"]))
    environment = {
        key: os.environ[key]
        for key in (
            "VITS_MODAL_SETTINGS",
            "VITS_SFT_MODEL",
            "VITS_APP",
            "VITS_MODAL_REQUIREMENTS",
            "VITS_IMAGE_LOCK_SHA256",
            "VITS_IMAGE_PYPROJECT_SHA256",
            "HF_HOME",
            "HF_HUB_DISABLE_TELEMETRY",
            "TOKENIZERS_PARALLELISM",
            "PYTHONUNBUFFERED",
        )
    }

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libgomp1")
    .uv_pip_install(requirements)
    .env(environment)
)
if modal.is_local():
    image = image.add_local_file(
        root / "src/vitext2sql/modal_training.py",
        "/bootstrap/modal_training.py",
        copy=True,
    )

app = modal.App(environment["VITS_APP"])
data_volume = modal.Volume.from_name(
    settings["volumes"]["data"], environment_name=settings["environment"], version=2
)
output_volume = modal.Volume.from_name(
    settings["volumes"]["outputs"], environment_name=settings["environment"], version=2
)
backup_volume = modal.Volume.from_name(
    settings["volumes"]["backups"], environment_name=settings["environment"], version=2
)
cache_volume = modal.Volume.from_name(
    settings["volumes"]["hf_cache"], environment_name=settings["environment"], version=2
)
volumes = {
    "/opt/vits/data": data_volume.with_mount_options(read_only=True),
    "/opt/vits/outputs": output_volume,
    "/vits-backups": backup_volume,
    "/hf-cache": cache_volume,
}


def _runtime():
    """Bootstrap is stdlib-only; project imports come from the verified release."""
    name = "_vits_modal_bootstrap"
    spec = importlib.util.spec_from_file_location(name, "/bootstrap/modal_training.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("Modal runtime bootstrap is unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _image_binding():
    return {
        "expected_lock_sha256": os.environ["VITS_IMAGE_LOCK_SHA256"],
        "expected_pyproject_sha256": os.environ["VITS_IMAGE_PYPROJECT_SHA256"],
    }


@app.function(
    image=image,
    volumes=volumes,
    cpu=settings["cpu"],
    memory=settings["preflight_memory_mb"],
    timeout=settings["timeout_s"],
    max_containers=1,
    single_use_containers=True,
    retries=0,
)
def preflight(source_tar: bytes, commit: str, source_sha256: str, snapshot_id: str):
    try:
        return _runtime().run_preflight(
            source_tar,
            commit,
            source_sha256,
            snapshot_id,
            output_commit=output_volume.commit,
            model=os.environ["VITS_SFT_MODEL"],
            **_image_binding(),
        )
    finally:
        cache_volume.commit()


@app.function(
    image=image,
    volumes=volumes,
    gpu=settings["gpu"],
    cpu=settings["cpu"],
    memory=settings["train_memory_mb"],
    timeout=settings["timeout_s"],
    max_containers=1,
    single_use_containers=True,
    retries=0,
)
def train_job(
    source_tar: bytes,
    commit: str,
    source_sha256: str,
    snapshot_id: str,
    mode: str = "smoke",
    run_id: str | None = None,
    checkpoint_step: int | None = None,
    smoke: bool = False,
):
    return _runtime().run_training(
        source_tar,
        commit,
        source_sha256,
        snapshot_id,
        mode=mode,
        run_id=run_id,
        checkpoint_step=checkpoint_step,
        smoke=smoke,
        output_commit=output_volume.commit,
        backup_commit=backup_volume.commit,
        cache_commit=cache_volume.commit,
        model=os.environ["VITS_SFT_MODEL"],
        **_image_binding(),
    )
