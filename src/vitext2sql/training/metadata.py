"""CPU-only provenance, immutable run bindings and checkpoint inventories.

A prepared run is not a trained model. Checkpoint verification inventories bytes;
it never restores optimizer state or deserializes a pickle.
"""

from __future__ import annotations

import contextlib
import csv
import hashlib
import importlib.metadata
import importlib.util
import io
import json
import math
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import uuid
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from ..data import ROOT

_PACKAGES = (
    "torch",
    "transformers",
    "tokenizers",
    "trl",
    "peft",
    "bitsandbytes",
    "accelerate",
    "datasets",
    "psutil",
    "tensorboard",
    "jinja2",
)
_CHECKPOINT_MANIFEST = "checkpoint_manifest.json"
_REQUIRED_CHECKPOINT = frozenset(
    {
        "adapter_config.json",
        "adapter_model.safetensors",
        "optimizer.pt",
        "scheduler.pt",
        "trainer_state.json",
        "rng_state.pth",
        "tokenizer.json",
        "tokenizer_config.json",
    }
)
_ID = re.compile(r"[0-9]{8}T[0-9]{12}Z-[0-9a-f]{32}\Z")
_ADAPTER = re.compile(r"(?:^|\.)([^.]+)\.lora_([AB])\.([^.]+)\.weight\Z")


class MetadataError(ValueError):
    """An unsafe, incomplete or inconsistent metadata operation was refused."""


def _json_bytes(value) -> bytes:
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise MetadataError("Metadata must contain finite JSON-safe values") from exc


def canonical_digest(value) -> str:
    """SHA-256 of canonical, UTF-8, sorted JSON (no NaN or Infinity)."""
    return hashlib.sha256(_json_bytes(value)).hexdigest()


def _copy_json(value):
    return json.loads(_json_bytes(value))


def _safe_path(path: Path) -> Path:
    path = Path(path).absolute()
    if any(ord(char) < 32 for char in str(path)):
        raise MetadataError("Control characters in metadata path")
    for component in (path, *path.parents):
        if component.is_symlink() or getattr(component, "is_junction", lambda: False)():
            raise MetadataError("Symlink/junction metadata paths are forbidden")
    if path.resolve() != path:
        raise MetadataError("Metadata paths must not contain relative components")
    return path


def _directory(path: Path) -> None:
    try:
        info = path.lstat()
    except OSError as exc:
        raise MetadataError(f"Missing or inaccessible directory: {path}") from exc
    if not stat.S_ISDIR(info.st_mode):
        raise MetadataError(f"Expected a real directory: {path}")


def _file_info(path: Path):
    try:
        info = path.lstat()
    except OSError as exc:
        raise MetadataError(f"Missing or inaccessible file: {path}") from exc
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise MetadataError(f"Expected a regular, non-hardlinked file: {path}")
    return info


def _signature(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _hash_file(path: Path) -> str:
    before = _file_info(path)
    digest = hashlib.sha256()
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    descriptor = os.open(path, flags)
    with os.fdopen(descriptor, "rb") as handle:
        if _signature(os.fstat(handle.fileno())) != _signature(before):
            raise MetadataError("File changed while opening metadata input")
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
        if _signature(os.fstat(handle.fileno())) != _signature(before):
            raise MetadataError("File changed while hashing metadata input")
    if _signature(_file_info(path)) != _signature(before):
        raise MetadataError("File changed while hashing metadata input")
    return digest.hexdigest()


def _read_json(path: Path) -> dict:
    before = _file_info(path)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    try:
        with os.fdopen(os.open(path, flags), "rb") as handle:
            if _signature(os.fstat(handle.fileno())) != _signature(before):
                raise MetadataError("JSON input changed while opening")
            value = json.loads(handle.read())
            if _signature(os.fstat(handle.fileno())) != _signature(before):
                raise MetadataError("JSON input changed while reading")
        if _signature(_file_info(path)) != _signature(before):
            raise MetadataError("JSON input changed while reading")
        _json_bytes(value)
    except (OSError, ValueError) as exc:
        raise MetadataError(f"Invalid JSON metadata: {path.name}") from exc
    if not isinstance(value, dict):
        raise MetadataError(f"Metadata must be a JSON object: {path.name}")
    return value


def _write_exclusive(path: Path, value) -> None:
    payload = _json_bytes(value) + b"\n"
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def _atomic_exclusive(path: Path, value) -> None:
    """Publish a fully written file without replacing any existing name."""
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        _write_exclusive(temporary, value)
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


@contextlib.contextmanager
def _lock(directory: Path):
    path = directory / ".metadata.lock"
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise MetadataError("Metadata operation already active (or stale lock present)") from exc
    try:
        os.close(descriptor)
        yield
    finally:
        path.unlink()


def _sync_helper():
    path = ROOT / "scripts" / "sync_remote.py"
    specification = importlib.util.spec_from_file_location("_vits_metadata_sync", path)
    if specification is None or specification.loader is None:
        raise MetadataError("Existing sync release verifier is unavailable")
    helper = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(helper)
    return helper


def _git(root: Path, *arguments: str) -> bytes:
    # Inherited Git overrides must not select an unrelated repository/index.
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    result = subprocess.run(
        ["git", "--no-optional-locks", "-C", str(root), *arguments],
        env=environment,
        capture_output=True,
        timeout=30,
        check=False,
    )
    if result.returncode:
        raise MetadataError("Cannot obtain code provenance from Git")
    return result.stdout


def code_snapshot(root: Path, *, inspection: bool = False) -> dict:
    """Observe actual Git state, or verify an existing immutable sync release."""
    root = _safe_path(root)
    _directory(root)
    helper = _sync_helper()
    manifest_sha = None
    if root.parent.name == "releases" and root.parent.parent.name == ".code-sync":
        commit = helper._commit(root.name)
        shared = root.parent.parent.parent
        manifest_path = shared / ".code-sync" / "manifests" / f"{commit}.json"
        _safe_path(manifest_path)
        manifest = helper._load_manifest(manifest_path, commit, shared)
        helper._verify_release(root, manifest)
        files = {name: item["sha256"] for name, item in manifest["files"].items()}
        manifest_sha = _hash_file(manifest_path)
        kind, dirty = "release", False
    else:
        top = Path(os.fsdecode(_git(root, "rev-parse", "--show-toplevel")).strip())
        if top.resolve() != root:
            raise MetadataError("Code root must be the actual Git repository root")
        commit = os.fsdecode(_git(root, "rev-parse", "--verify", "HEAD")).strip()
        helper._commit(commit)
        dirty = bool(_git(root, "status", "--porcelain=v1", "--untracked-files=all", "-z"))
        if dirty and not inspection:
            raise MetadataError("Dirty Git code requires explicit inspection mode")
        paths = _git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
        files = {}
        for raw in sorted(set(paths.split(b"\0")) - {b""}):
            name = os.fsdecode(raw)
            try:
                helper._source_path(name, directory=False)
            except helper.SyncError:
                continue
            path = root / name
            if not path.exists() and not path.is_symlink():
                continue  # A tracked deletion is already captured by dirty + the file map.
            _safe_path(path)
            files[name] = _hash_file(path)
        kind = "git"
        if bool(_git(root, "status", "--porcelain=v1", "--untracked-files=all", "-z")) != dirty:
            raise MetadataError("Git state changed during snapshot")
    if not files:
        raise MetadataError("No allowed source files in code snapshot")
    result = {
        "git_commit": commit,
        "dirty": dirty,
        "kind": kind,
        "source_sha256": files,
        "lock_sha256": files.get("uv.lock"),
        "lock_reason": None if "uv.lock" in files else "uv.lock_not_present",
        "release_manifest_sha256": manifest_sha,
        "release_manifest_reason": None if manifest_sha else "git_checkout_not_release",
        "status": "inspection" if inspection else "verified",
    }
    result["fingerprint"] = canonical_digest(result)
    return result


def environment_snapshot(output_root: Path) -> dict:
    """Observe CPU/disk and optional driver inventory without importing Torch."""
    versions, version_reasons = {}, {}
    for name in _PACKAGES:
        try:
            versions[name] = importlib.metadata.version(name)
            version_reasons[name] = None
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
            version_reasons[name] = "not_installed"
    resources = {
        "cpu_rss_bytes": None,
        "ram_total_bytes": None,
        "ram_available_bytes": None,
        "reason": None,
    }
    try:
        import psutil
    except ImportError:
        resources["reason"] = "psutil_not_installed"
    else:
        try:
            memory = psutil.virtual_memory()
            resources.update(
                cpu_rss_bytes=psutil.Process().memory_info().rss,
                ram_total_bytes=memory.total,
                ram_available_bytes=memory.available,
            )
        except (psutil.Error, OSError, RuntimeError) as exc:
            resources["reason"] = type(exc).__name__
    ancestor = _safe_path(output_root)
    while not ancestor.exists():
        ancestor = ancestor.parent
    disk = {"total_bytes": None, "used_bytes": None, "free_bytes": None, "reason": None}
    try:
        usage = shutil.disk_usage(ancestor)
        disk.update(total_bytes=usage.total, used_bytes=usage.used, free_bytes=usage.free)
    except OSError as exc:
        disk["reason"] = type(exc).__name__
    gpus, gpu_reason = None, "nvidia_smi_not_available"
    executable = shutil.which("nvidia-smi")
    if executable:
        try:
            result = subprocess.run(
                [
                    executable,
                    "--query-gpu=name,uuid,memory.total,driver_version",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            if result.returncode:
                gpu_reason = "nvidia_smi_failed"
            else:
                parsed = []
                for row in csv.reader(io.StringIO(result.stdout)):
                    if len(row) != 4:
                        raise ValueError("Invalid GPU inventory")
                    name, identifier, memory, driver = (value.strip() for value in row)
                    vram = float(memory)
                    if not all((name, identifier, driver)) or not math.isfinite(vram) or vram <= 0:
                        raise ValueError("Invalid GPU inventory")
                    parsed.append(
                        {
                            "name": name,
                            "uuid": identifier,
                            "vram_bytes": int(vram * 1024**2),
                            "driver": driver,
                        }
                    )
                gpus, gpu_reason = (parsed, None) if parsed else (None, "no_gpu_reported")
        except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
            gpu_reason = type(exc).__name__
    runtime = {
        "torch_cuda_build": None,
        "cuda_initialized": None,
        "bf16_supported": None,
        "loaded_torch_version": None,
        "reason": "torch_not_loaded",
    }
    loaded_torch = sys.modules.get("torch")
    if loaded_torch is not None:
        runtime["loaded_torch_version"] = getattr(loaded_torch, "__version__", None)
        runtime["torch_cuda_build"] = getattr(getattr(loaded_torch, "version", None), "cuda", None)
        cuda = getattr(loaded_torch, "cuda", None)
        if cuda is not None:
            runtime["cuda_initialized"] = bool(cuda.is_initialized())
            runtime["reason"] = "cuda_not_initialized"
            if runtime["cuda_initialized"]:
                runtime["bf16_supported"] = bool(cuda.is_bf16_supported())
                runtime["reason"] = None
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "packages": versions,
        "package_reasons": version_reasons,
        "cpu_memory": resources,
        "disk": disk,
        "gpus": gpus,
        "gpu_reason": gpu_reason,
        "training_runtime": runtime,
        "gpu_smoke": {"status": "not_run", "reason": "not_exercised_by_metadata_collection"},
    }


def _identifier() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ-") + uuid.uuid4().hex


def _timestamp() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _binding(metadata: dict, inspection: bool) -> dict:
    if not isinstance(metadata, dict) or set(metadata) != {"config", "data", "code", "environment"}:
        raise MetadataError("Expected exactly config/data/code/environment metadata")
    metadata = _copy_json(metadata)
    if any(not isinstance(metadata[key], dict) or not metadata[key] for key in metadata):
        raise MetadataError("Metadata sections must be nonempty JSON objects")
    if not inspection and (
        metadata["code"].get("dirty") is not False or metadata["code"].get("status") != "verified"
    ):
        raise MetadataError("Strict runs require verified clean code")
    binding = {key: metadata[key] for key in ("config", "data", "code")}
    binding["mode"] = "inspection" if inspection else "prepared"
    return binding


def _load_run(run_dir: Path) -> dict:
    _directory(run_dir)
    run = _read_json(run_dir / "run.json")
    if (
        not isinstance(run.get("run_id"), str)
        or not _ID.fullmatch(run["run_id"])
        or run_dir.name != run["run_id"]
    ):
        raise MetadataError("Invalid run directory identity")
    try:
        binding = {key: run[key] for key in ("config", "data", "code", "mode")}
        expected = {key: canonical_digest(binding[key]) for key in ("config", "data", "code")}
        if run["fingerprint"] != canonical_digest(binding) or run["binding_sha256"] != expected:
            raise MetadataError("Run binding integrity mismatch")
        if run["mode"] not in ("inspection", "prepared") or run["status"] != run["mode"]:
            raise MetadataError("Invalid run mode/status")
        _directory(run_dir / "attempts")
        if _hash_file(run_dir / "mask_examples.json") != run["mask_examples_sha256"]:
            raise MetadataError("Mask audit examples changed")
    except KeyError as exc:
        raise MetadataError("Incomplete immutable run metadata") from exc
    return run


def _inside(path: Path, root: Path) -> None:
    if not path.is_relative_to(root) or path == root:
        raise MetadataError("Metadata path must be inside its owning directory")


def _publish_directory(staging: Path, destination: Path) -> None:
    # All writers in this lifecycle hold the parent's exclusive operation lock.
    if destination.exists() or destination.is_symlink():
        raise MetadataError("Refusing to overwrite an existing metadata directory")
    os.rename(staging, destination)


def create_attempt(
    output_root: Path,
    metadata: dict,
    mask_examples: list[dict],
    *,
    inspection=False,
    run_dir: Path | None = None,
    resume_from: Path | None = None,
) -> dict:
    """Create a prepared/inspection run, or append an inventory-only resume attempt."""
    binding = _binding(metadata, inspection)
    metadata = _copy_json(metadata)
    if not isinstance(mask_examples, list) or any(
        not isinstance(row, dict) for row in mask_examples
    ):
        raise MetadataError("Mask examples must be JSON objects in a list")
    examples = _copy_json(mask_examples)
    if (run_dir is None) != (resume_from is None):
        raise MetadataError("Resume requires both run_dir and resume_from")
    output_root = _safe_path(output_root)
    attempt_id = _identifier()
    checkpoint = None
    if run_dir is not None:
        run_dir = _safe_path(run_dir)
        _inside(run_dir, output_root)
        run = _load_run(run_dir)
        if canonical_digest(binding) != run["fingerprint"]:
            raise MetadataError("Resume config/data/code/mode binding changed")
        if hashlib.sha256(_json_bytes(examples) + b"\n").hexdigest() != run["mask_examples_sha256"]:
            raise MetadataError("Resume mask audit examples changed")
        checkpoint = _verify_checkpoint(run_dir, _safe_path(resume_from), run)
    else:
        run_id = _identifier()
        run_dir = output_root / run_id
        run = {
            "schema_version": 1,
            "run_id": run_id,
            "created_at": _timestamp(),
            **binding,
            "status": binding["mode"],
            "fingerprint": canonical_digest(binding),
            "binding_sha256": {
                key: canonical_digest(binding[key]) for key in ("config", "data", "code")
            },
            "mask_examples_sha256": hashlib.sha256(_json_bytes(examples) + b"\n").hexdigest(),
        }
    attempt = {
        "schema_version": 1,
        "run_id": run["run_id"],
        "attempt_id": attempt_id,
        "created_at": _timestamp(),
        "status": binding["mode"],
        "fingerprint": run["fingerprint"],
        "environment": metadata["environment"],
        "resume_from": str(_safe_path(resume_from)) if resume_from is not None else None,
        "resume": checkpoint,
        "runtime_model": {
            "status": "not_observed",
            "trainable_parameters": None,
            "total_parameters": None,
            "trainable_ratio": None,
            "base_frozen": None,
            "reason": "model_not_loaded",
        },
    }
    staging = None
    if checkpoint is None:
        output_root.mkdir(parents=True, exist_ok=True)
        _directory(output_root)
        with _lock(output_root):
            try:
                staging = Path(tempfile.mkdtemp(prefix=".run-", dir=output_root))
                _write_exclusive(staging / "run.json", run)
                _write_exclusive(staging / "mask_examples.json", examples)
                attempt_staging = staging / "attempts" / attempt_id
                attempt_staging.mkdir(parents=True)
                _write_exclusive(attempt_staging / "attempt.json", attempt)
                _publish_directory(staging, run_dir)
            finally:
                if staging is not None and staging.exists():
                    shutil.rmtree(staging)
    else:
        attempts = run_dir / "attempts"
        with _lock(run_dir):
            # Recheck all bindings after acquiring the operation lock.
            if _load_run(run_dir) != run:
                raise MetadataError("Run metadata changed before resume publication")
            _verify_checkpoint(run_dir, _safe_path(resume_from), run)
            try:
                staging = Path(tempfile.mkdtemp(prefix=".attempt-", dir=attempts))
                _write_exclusive(staging / "attempt.json", attempt)
                _publish_directory(staging, attempts / attempt_id)
            finally:
                if staging is not None and staging.exists():
                    shutil.rmtree(staging)
    return {
        "run_id": run["run_id"],
        "attempt_id": attempt_id,
        "run_dir": str(run_dir),
        "attempt_dir": str(run_dir / "attempts" / attempt_id),
        "status": binding["mode"],
        "fingerprint": run["fingerprint"],
        "resume": checkpoint,
        "runtime_model": attempt["runtime_model"],
    }


def _parameter_count(parameter) -> int:
    count = parameter.numel()
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        raise MetadataError("Invalid parameter element count")
    if count == 0 and hasattr(parameter, "ds_numel"):
        count = parameter.ds_numel
    # Match PEFT's logical parameter accounting for packed bitsandbytes weights.
    if parameter.__class__.__name__ == "Params4bit":
        byte_size = (
            parameter.element_size()
            if hasattr(parameter, "element_size")
            else getattr(getattr(parameter, "quant_storage", None), "itemsize", 1)
        )
        count *= 2 * byte_size
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        raise MetadataError("Invalid logical parameter element count")
    return count


def record_model_metadata(attempt_dir: Path, model) -> dict:
    """Observe a loaded PEFT-like model; never load weights or import Torch."""
    attempt_dir = _safe_path(attempt_dir)
    _directory(attempt_dir)
    if attempt_dir.parent.name != "attempts":
        raise MetadataError("Attempt directory must belong to a run")
    run_dir = attempt_dir.parent.parent
    with _lock(run_dir):
        run = _load_run(run_dir)
        attempt_path = attempt_dir / "attempt.json"
        attempt = _read_json(attempt_path)
        if (
            attempt.get("run_id") != run["run_id"]
            or attempt.get("fingerprint") != run["fingerprint"]
            or attempt.get("attempt_id") != attempt_dir.name
            or not _ID.fullmatch(attempt_dir.name)
            or attempt.get("runtime_model", {}).get("status") != "not_observed"
        ):
            raise MetadataError("Invalid or already observed attempt")
        if not callable(getattr(model, "named_parameters", None)) or not callable(
            getattr(model, "get_nb_trainable_parameters", None)
        ):
            raise MetadataError("Loaded model must expose the PEFT parameter observation protocol")
        targets = run["config"].get("lora", {}).get("target_modules")
        if (
            not isinstance(targets, list)
            or not targets
            or any(not isinstance(name, str) or not name or "." in name for name in targets)
        ):
            raise MetadataError("Baseline requires explicit LoRA target module leaf names")
        total = trainable = 0
        names, seen, matrices, observed_targets = [], set(), {}, set()
        for name, parameter in model.named_parameters():
            if not isinstance(name, str) or name in seen:
                raise MetadataError("Duplicate or invalid parameter name")
            seen.add(name)
            count = _parameter_count(parameter)
            total += count
            if parameter.requires_grad:
                match = _ADAPTER.search(name)
                if match is None or match.group(1) not in targets or count == 0:
                    raise MetadataError("Trainable parameter is not a configured LoRA A/B matrix")
                trainable += count
                observed_targets.add(match.group(1))
                names.append(name)
                prefix = name[: match.start()] + "." + match.group(1) + "." + match.group(3)
                matrices.setdefault(prefix, set()).add(match.group(2))
        if (
            not 0 < trainable < total
            or observed_targets != set(targets)
            or any(pair != {"A", "B"} for pair in matrices.values())
        ):
            raise MetadataError("Expected configured paired LoRA matrices and a frozen base")
        reported = model.get_nb_trainable_parameters()
        if (
            not isinstance(reported, (tuple, list))
            or len(reported) != 2
            or any(not isinstance(value, int) or isinstance(value, bool) for value in reported)
            or tuple(reported) != (trainable, total)
        ):
            raise MetadataError("PEFT parameter counts disagree with actual named parameters")
        observation = {
            "status": "observed",
            "observed_at": _timestamp(),
            "trainable_parameters": trainable,
            "total_parameters": total,
            "trainable_ratio": trainable / total,
            "trainable_names": sorted(names),
            "base_frozen": True,
            "reason": None,
            "gpu_smoke": {
                "status": "not_verified",
                "reason": "parameter_observation_is_not_training",
            },
        }
        updated = {**attempt, "runtime_model": observation}
        temporary = attempt_path.with_name(f".attempt.{uuid.uuid4().hex}.tmp")
        try:
            _write_exclusive(temporary, updated)
            if _read_json(attempt_path) != attempt:
                raise MetadataError("Attempt changed during model observation")
            os.replace(temporary, attempt_path)
        finally:
            temporary.unlink(missing_ok=True)
        return observation


def _inventory_error(error: OSError) -> None:
    raise MetadataError("Checkpoint directory cannot be completely inspected") from error


def _inventory(checkpoint_dir: Path) -> dict:
    _directory(checkpoint_dir)
    inventory = {}
    for parent, directories, files in os.walk(
        checkpoint_dir,
        followlinks=False,
        onerror=_inventory_error,
    ):
        for name in directories:
            _directory(_safe_path(Path(parent) / name))
        for name in files:
            path = _safe_path(Path(parent) / name)
            relative = path.relative_to(checkpoint_dir).as_posix()
            if relative == _CHECKPOINT_MANIFEST:
                continue
            if any(part.startswith(".") for part in PurePosixPath(relative).parts):
                raise MetadataError("Hidden/partial checkpoint files are forbidden")
            info = _file_info(path)
            if info.st_size == 0:
                raise MetadataError("Empty checkpoint file")
            inventory[relative] = {"sha256": _hash_file(path), "size_bytes": info.st_size}
    return dict(sorted(inventory.items()))


def _checkpoint_content(checkpoint_dir: Path, inventory: dict, run: dict) -> dict:
    if not _REQUIRED_CHECKPOINT.issubset(inventory):
        missing = sorted(_REQUIRED_CHECKPOINT.difference(inventory))
        raise MetadataError(
            "Incomplete adapter/optimizer/scheduler/RNG/tokenizer checkpoint: " + ", ".join(missing)
        )
    tokenizer = _read_json(checkpoint_dir / "tokenizer_config.json")
    # Transformers 5 stores special tokens directly in tokenizer_config.json.
    # The separate special_tokens_map.json is emitted by older tokenizer stacks.
    if "special_tokens_map.json" in inventory:
        _read_json(checkpoint_dir / "special_tokens_map.json")
    elif any(not tokenizer.get(key) for key in ("eos_token", "pad_token")):
        raise MetadataError("Checkpoint tokenizer special token configuration is missing")
    template = tokenizer.get("chat_template")
    if "chat_template.jinja" not in inventory and not (
        isinstance(template, (str, list, dict)) and template
    ):
        raise MetadataError("Checkpoint tokenizer chat template is missing")
    expected_template = run["data"].get("tokenizer", {}).get("chat_template_sha256")
    templates = [template] if template else []
    if "chat_template.jinja" in inventory:
        templates.append((checkpoint_dir / "chat_template.jinja").read_text(encoding="utf-8"))
    if expected_template is not None and any(
        hashlib.sha256(
            json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest()
        != expected_template
        for value in templates
    ):
        raise MetadataError("Checkpoint tokenizer template differs from the audited data")
    _read_json(checkpoint_dir / "tokenizer.json")
    adapter = _read_json(checkpoint_dir / "adapter_config.json")
    config = run["config"]
    targets = adapter.get("target_modules")
    from .config import SFT_MODELS, lora_targets

    expected_targets = (
        lora_targets(config)
        if config.get("model_key") in SFT_MODELS
        else config.get("lora", {}).get("target_modules", [])
    )
    targets_match = (
        targets == expected_targets
        if isinstance(expected_targets, str)
        else isinstance(targets, list)
        and all(isinstance(name, str) for name in targets)
        and set(targets) == set(expected_targets)
    )
    if adapter.get("peft_type") != "LORA" or not targets_match:
        raise MetadataError("Checkpoint LoRA configuration differs from the run")
    for key in ("r", "lora_alpha", "lora_dropout", "bias", "task_type"):
        if key in config.get("lora", {}) and adapter.get(key) != config["lora"][key]:
            raise MetadataError(f"Checkpoint LoRA {key} differs from the run")
    if any(
        adapter.get(key)
        for key in (
            "modules_to_save",
            "rank_pattern",
            "alpha_pattern",
            "use_dora",
            "use_rslora",
        )
    ):
        raise MetadataError("Checkpoint contains adapters outside the declared baseline")
    if adapter.get("base_model_name_or_path") != config.get("model", {}).get("hf_id"):
        raise MetadataError("Checkpoint base model differs from the run")
    if adapter.get("revision") is not None and adapter["revision"] != config.get("model", {}).get(
        "revision"
    ):
        raise MetadataError("Checkpoint base revision differs from the run")
    state = _read_json(checkpoint_dir / "trainer_state.json")
    step, epoch = state.get("global_step"), state.get("epoch")
    if (
        not isinstance(step, int)
        or isinstance(step, bool)
        or step < 0
        or not isinstance(epoch, (int, float))
        or isinstance(epoch, bool)
        or not math.isfinite(epoch)
        or epoch < 0
    ):
        raise MetadataError("Checkpoint trainer state requires actual global_step and epoch")
    return {"global_step": step, "epoch": epoch}


def write_checkpoint_manifest(run_dir: Path, checkpoint_dir: Path) -> Path:
    """Bind a complete existing checkpoint inventory; does not save model state."""
    run_dir, checkpoint_dir = _safe_path(run_dir), _safe_path(checkpoint_dir)
    _inside(checkpoint_dir, run_dir)
    _directory(checkpoint_dir)
    manifest_path = checkpoint_dir / _CHECKPOINT_MANIFEST
    if manifest_path.exists() or manifest_path.is_symlink():
        raise MetadataError("Checkpoint manifest already exists; refusing overwrite")
    with _lock(run_dir):
        run = _load_run(run_dir)
        inventory = _inventory(checkpoint_dir)
        state = _checkpoint_content(checkpoint_dir, inventory, run)
        if _inventory(checkpoint_dir) != inventory:
            raise MetadataError("Checkpoint changed during inventory")
        manifest = {
            "schema_version": 1,
            "status": "complete",
            "created_at": _timestamp(),
            "run_id": run["run_id"],
            "fingerprint": run["fingerprint"],
            "binding_sha256": run["binding_sha256"],
            "files": inventory,
            "inventory_sha256": canonical_digest(inventory),
            "trainer_state": state,
        }
        _atomic_exclusive(manifest_path, manifest)
    return manifest_path


def _verify_checkpoint(run_dir: Path, checkpoint_dir: Path, run: dict) -> dict:
    _inside(checkpoint_dir, run_dir)
    _directory(checkpoint_dir)
    manifest_path = checkpoint_dir / _CHECKPOINT_MANIFEST
    manifest = _read_json(manifest_path)
    if (
        manifest.get("schema_version") != 1
        or manifest.get("status") != "complete"
        or manifest.get("run_id") != run["run_id"]
        or manifest.get("fingerprint") != run["fingerprint"]
        or manifest.get("binding_sha256") != run["binding_sha256"]
        or not isinstance(manifest.get("files"), dict)
        or manifest.get("inventory_sha256") != canonical_digest(manifest["files"])
    ):
        raise MetadataError("Incomplete or foreign checkpoint binding")
    inventory = _inventory(checkpoint_dir)
    if inventory != manifest["files"]:
        raise MetadataError("Checkpoint inventory hash/size/file-set mismatch")
    state = _checkpoint_content(checkpoint_dir, inventory, run)
    if state != manifest.get("trainer_state") or _inventory(checkpoint_dir) != inventory:
        raise MetadataError("Checkpoint state changed during verification")
    return {
        "status": "inventory_verified_only",
        "restored": False,
        "checkpoint_manifest_sha256": _hash_file(manifest_path),
        "inventory_sha256": manifest["inventory_sha256"],
        "trainer_state": state,
    }
