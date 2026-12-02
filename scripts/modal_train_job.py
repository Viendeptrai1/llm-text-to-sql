"""Set up Modal storage and explicitly dispatch deployed Vietnamese SFT jobs.

Default `plan` is local/read-only. `setup` creates empty volumes, not compute.
Only deploy/preflight/smoke/full/evaluate explicitly submit billable work.
`--model` (default qwen2.5-coder-7b; or gemma-4-e4b) selects the base model: its own
app, image dependency group, recipe, preflight receipts and output directory, from
modal_training.MODELS. Deploy and dispatch with the same --model.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
RUN_ID = re.compile(r"[0-9]{8}T[0-9]{12}Z-[0-9a-f]{32}\Z")


def _settings(root=ROOT, model=None):
    from vitext2sql.modal_training import resolve_runtime_settings

    settings = json.loads(
        (root / "notebooks/sft/configs/modal_training_runtime.json").read_text(encoding="utf-8")
    )
    if settings.get("schema_version") != 1 or settings.get("gpu") != "A100-80GB":
        raise ValueError("Unsupported Modal recipe; do not silently change the experiment GPU")
    if len(set(settings["volumes"].values())) != 4:
        raise ValueError("Data, output, backup and cache must use separate volumes")
    return resolve_runtime_settings(settings, model or os.environ.get("VITS_SFT_MODEL"))


def _runtime_models(root=ROOT):
    """modal_training (stdlib-only) for its MODELS table, without importing the package."""
    spec = importlib.util.spec_from_file_location(
        "_vits_modal_models", root / "src/vitext2sql/modal_training.py"
    )
    if spec is None or spec.loader is None:
        raise ValueError("Modal runtime module is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def app_name(settings, model):
    return settings["app"] + _runtime_models().model_spec(model)["app_suffix"]


def _source_helper(root):
    spec = importlib.util.spec_from_file_location(
        "_vits_modal_source", root / "scripts/sync_code.py"
    )
    if spec is None or spec.loader is None:
        raise ValueError("Source publisher is unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def source_payload(root=ROOT):
    """Use the same committed-source allowlist and dirty guard as SSH publication."""
    helper = _source_helper(root)
    try:
        with helper.snapshot(root) as (commit, archive):
            contents = archive.read()
    except helper.SyncError as exc:
        raise ValueError(str(exc)) from exc
    return {
        "source_tar": contents,
        "commit": commit,
        "source_sha256": hashlib.sha256(contents).hexdigest(),
    }


def validate_request(action, snapshot_id, run_id=None, checkpoint_step=None, smoke=False):
    if action not in {"preflight", "smoke", "full", "evaluate"}:
        raise ValueError("Unknown Modal job action")
    if not isinstance(snapshot_id, str) or SHA256.fullmatch(snapshot_id) is None:
        raise ValueError("--snapshot must be the complete dataset manifest SHA-256")
    if (run_id is None) != (checkpoint_step is None):
        raise ValueError("Resume/evaluate requires both --run-id and --checkpoint-step")
    if run_id is not None and RUN_ID.fullmatch(run_id) is None:
        raise ValueError("Invalid run ID")
    if checkpoint_step is not None and (type(checkpoint_step) is not int or checkpoint_step < 0):
        raise ValueError("Checkpoint step must be a nonnegative integer")
    if action == "evaluate" and run_id is None:
        raise ValueError("evaluate requires a real completed checkpoint")
    if action == "preflight" and run_id is not None:
        raise ValueError("Preflight does not resume a training run")
    if smoke and action != "evaluate":
        raise ValueError("--smoke applies to evaluate; use the smoke action for training smoke")


def _client(settings):
    # Do not let unrelated exported credentials override the explicitly selected profile.
    for key in (
        "MODAL_TOKEN_ID",
        "MODAL_TOKEN_SECRET",
        "MODAL_OAUTH_REFRESH_TOKEN",
        "MODAL_OAUTH_CLIENT_ID",
        "MODAL_OAUTH_CLIENT_SECRET",
        "MODAL_OAUTH_JWT_KEY",
    ):
        os.environ.pop(key, None)
    os.environ["MODAL_PROFILE"] = settings["profile"]
    os.environ["MODAL_ENVIRONMENT"] = settings["environment"]
    import modal

    return modal


def setup(settings):
    modal = _client(settings)
    for name in settings["volumes"].values():
        modal.Volume.objects.create(
            name, version=2, allow_existing=True, environment_name=settings["environment"]
        )
    return {
        "profile": settings["profile"],
        "environment": settings["environment"],
        "volumes": settings["volumes"],
        "version": 2,
        "compute_started": False,
    }


def status(settings):
    _client(settings)
    result = {"profile": settings["profile"], "environment": settings["environment"]}
    for resource in ("volume", "app", "secret"):
        output = subprocess.run(
            [
                sys.executable,
                "-m",
                "modal",
                resource,
                "list",
                "--env",
                settings["environment"],
                "--profile",
                settings["profile"],
                "--json",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        result[resource] = json.loads(output.stdout)
    return result


def deploy(settings, payload, root=ROOT, model="qwen2.5-coder-7b"):
    _client(settings)
    expected = {}
    _source_helper(root).validate_archive(io.BytesIO(payload["source_tar"]))
    with tarfile.open(fileobj=io.BytesIO(payload["source_tar"]), mode="r:") as archive:
        for name in (
            "pyproject.toml",
            "uv.lock",
            "notebooks/sft/configs/modal_training_runtime.json",
            "src/vitext2sql/modal_training.py",
        ):
            member = archive.extractfile(name)
            if member is None:
                raise ValueError("Committed release lacks Modal training files")
            expected[name] = hashlib.sha256(member.read()).hexdigest()
    env = os.environ.copy()
    env["VITS_MODAL_DEPLOY_INPUTS"] = json.dumps(expected)
    env["VITS_SFT_MODEL"] = model
    # Modal builds the image from the exact archive bytes. A Windows checkout may
    # expose CRLF files even though the committed lock/recipe blobs contain LF.
    with tempfile.TemporaryDirectory(prefix="vits-modal-release-") as folder:
        release = Path(folder).resolve()
        with tarfile.open(fileobj=io.BytesIO(payload["source_tar"]), mode="r:") as archive:
            for member in archive.getmembers():
                target = (release / member.name).resolve()
                if not target.is_relative_to(release):
                    raise ValueError("Source archive entry escapes the deploy directory")
                if member.isfile():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with archive.extractfile(member) as stream:
                        target.write_bytes(stream.read())
        subprocess.run(
            [
                sys.executable,
                "-m",
                "modal",
                "deploy",
                str(release / "notebooks/sft/modal_apps/train_sft.py"),
                "--env",
                settings["environment"],
                "--profile",
                settings["profile"],
            ],
            cwd=release,
            env=env,
            check=True,
        )
    return {"status": "deployed", "app": app_name(settings, model), "commit": payload["commit"]}


def _canonical(value):
    return hashlib.sha256(
        json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()


def _expected_binding(payload, snapshot_id, model="qwen2.5-coder-7b"):
    files = {
        "lock_sha256": "uv.lock",
        "pyproject_sha256": "pyproject.toml",
        "recipe_sha256": _runtime_models().model_spec(model)["recipe"],
        "models_sha256": "notebooks/sft/configs/model_registry.yaml",
    }
    expected = {
        "model": model,
        "commit": payload["commit"],
        "source_sha256": payload["source_sha256"],
        "dataset_manifest_sha256": snapshot_id,
        "source_root": f"/opt/vits/.code-sync/releases/{payload['commit']}",
    }
    with tarfile.open(fileobj=io.BytesIO(payload["source_tar"]), mode="r:") as archive:
        for key, name in files.items():
            stream = archive.extractfile(name)
            if stream is None:
                raise ValueError("Committed source lacks preflight inputs")
            expected[key] = hashlib.sha256(stream.read()).hexdigest()
    return expected


def _audited_run_path(receipt, expected):
    """Validate the receipt before using its volume-relative audit location."""
    if (
        type(receipt.get("version")) is not int
        or receipt["version"] != 2
        or receipt.get("status") != "completed"
    ):
        raise ValueError("A completed CPU preflight receipt is required")
    if any(receipt.get("binding", {}).get(key) != value for key, value in expected.items()):
        raise ValueError("CPU preflight belongs to different source/data/image inputs")
    directory = _runtime_models().preflight_directory(expected.get("model", "qwen2.5-coder-7b"))
    prefix = f"{directory}/{expected['commit']}/{expected['dataset_manifest_sha256']}/audits/"
    audited = receipt.get("audited_run")
    if (
        not isinstance(audited, str)
        or not audited.startswith(prefix)
        or RUN_ID.fullmatch(audited[len(prefix) :]) is None
    ):
        raise ValueError("Invalid CPU audited run path")
    return audited


def verify_preflight_receipt(receipt, audited_run_bytes, expected):
    """Refuse stale/incomplete receipts locally before allocating a GPU."""
    _audited_run_path(receipt, expected)
    if hashlib.sha256(audited_run_bytes).hexdigest() != receipt.get("audited_run_sha256"):
        raise ValueError("CPU preflight run bytes changed")
    run = json.loads(audited_run_bytes)
    binding = {key: run[key] for key in ("config", "data", "code", "mode")}
    if (
        run.get("fingerprint") != _canonical(binding)
        or run["fingerprint"] != receipt.get("fingerprint")
        or run["mode"] != "prepared"
        or run["code"].get("dirty") is not False
        or run["code"].get("git_commit") != expected["commit"]
        or run["data"].get("manifest_sha256") != expected["dataset_manifest_sha256"]
        or run["data"].get("sqlite_verification", {}).get("status") != "verified"
    ):
        raise ValueError("CPU preflight is not a strict source/data/SQLite audit")
    sources = run["config"].get("sources", {})
    if any(
        sources.get(key) != expected[other]
        for key, other in (
            ("config_sha256", "recipe_sha256"),
            ("models_sha256", "models_sha256"),
            ("lock_sha256", "lock_sha256"),
        )
    ):
        raise ValueError("CPU preflight resolved config differs from image/source")


def dispatch(
    settings,
    payload,
    action,
    snapshot_id,
    *,
    run_id=None,
    checkpoint_step=None,
    smoke=False,
    wait=False,
    model="qwen2.5-coder-7b",
):
    validate_request(action, snapshot_id, run_id, checkpoint_step, smoke)
    app = app_name(settings, model)
    modal = _client(settings)
    if action != "preflight":
        volume = modal.Volume.from_name(
            settings["volumes"]["outputs"], environment_name=settings["environment"]
        )
        directory = _runtime_models().preflight_directory(model)
        path = f"/{directory}/{payload['commit']}/{snapshot_id}/receipt.json"
        receipt = json.loads(b"".join(volume.read_file(path)))
        if not isinstance(receipt, dict):
            raise ValueError("A completed CPU preflight receipt is required")
        expected = _expected_binding(payload, snapshot_id, model)
        audited = _audited_run_path(receipt, expected)
        run_bytes = b"".join(volume.read_file("/" + audited + "/run.json"))
        verify_preflight_receipt(receipt, run_bytes, expected)
    name = "preflight" if action == "preflight" else "train_job"
    function = modal.Function.from_name(app, name, environment_name=settings["environment"])
    arguments = {**payload, "snapshot_id": snapshot_id}
    if action != "preflight":
        arguments.update(mode=action, run_id=run_id, checkpoint_step=checkpoint_step, smoke=smoke)
    call = function.spawn(**arguments)
    result = {
        "app": app,
        "model": model,
        "function": name,
        "call_id": call.object_id,
        "commit": payload["commit"],
        "snapshot_id": snapshot_id,
        "gpu": settings["gpu"] if action != "preflight" else None,
        "submitted": True,
        "automatic_retries": 0,
    }
    if wait:
        result["result"] = call.get()
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        nargs="?",
        default="plan",
        choices=(
            "plan",
            "setup",
            "status",
            "deploy",
            "preflight",
            "smoke",
            "full",
            "evaluate",
            "result",
        ),
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("VITS_SFT_MODEL", "qwen2.5-coder-7b"),
        choices=tuple(_runtime_models().MODELS),
        help="base model; deploy and dispatch with the same value",
    )
    parser.add_argument("--snapshot")
    parser.add_argument("--run-id")
    parser.add_argument("--checkpoint-step", type=int)
    parser.add_argument("--smoke", action="store_true", help="evaluate a smoke run, not a full run")
    parser.add_argument("--wait", action="store_true")
    parser.add_argument("--call-id")
    args = parser.parse_args(argv)
    try:
        settings = _settings(model=args.model)
        if args.action == "plan":
            from vitext2sql.training.config import resolve_config, resolve_schedule

            helper = _source_helper(ROOT)
            dirty = helper.is_dirty(ROOT)
            recipe = ROOT / _runtime_models().model_spec(args.model)["recipe"]
            config = resolve_config(recipe, root=ROOT, model_key=args.model)
            result = {
                "settings": settings,
                "model": args.model,
                "app": app_name(settings, args.model),
                "recipe": str(recipe.relative_to(ROOT)),
                "resolved_config": config,
                "planned_schedule_for_8162_samples": resolve_schedule(config, 8162),
                "source_commit": helper.head_commit(ROOT),
                "source_dirty": dirty,
                "source_dispatch_ready": not dirty,
                "compute_started": False,
                "required_gates": [
                    "clean committed source",
                    "verified immutable dataset snapshot",
                    "CPU Modal preflight receipt",
                ],
            }
        elif args.action == "setup":
            result = setup(settings)
        elif args.action == "status":
            result = status(settings)
        elif args.action == "result":
            if not args.call_id:
                raise ValueError("result requires --call-id")
            result = _client(settings).FunctionCall.from_id(args.call_id).get()
        else:
            if args.action != "deploy":
                validate_request(
                    args.action, args.snapshot, args.run_id, args.checkpoint_step, args.smoke
                )
            payload = source_payload()
            result = (
                deploy(settings, payload, model=args.model)
                if args.action == "deploy"
                else dispatch(
                    settings,
                    payload,
                    args.action,
                    args.snapshot,
                    run_id=args.run_id,
                    checkpoint_step=args.checkpoint_step,
                    smoke=args.smoke,
                    wait=args.wait,
                    model=args.model,
                )
            )
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False, default=str))
        return 0
    except (Exception, KeyboardInterrupt) as exc:
        if isinstance(exc, ValueError):
            print(f"Modal setup refused: {exc}", file=sys.stderr)
        else:
            print(
                f"Modal operation failed: {type(exc).__name__}; no credentials printed",
                file=sys.stderr,
            )
        return 130 if isinstance(exc, KeyboardInterrupt) else 1


if __name__ == "__main__":
    raise SystemExit(main())
