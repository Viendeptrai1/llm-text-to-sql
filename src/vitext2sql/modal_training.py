"""Strict, provider-independent entry points for the Modal SFT worker.

Only the caller owns Modal handles. Importing this module needs the standard
library alone and does not install source, fetch data, or initialize CUDA.
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib
import io
import json
import re
import stat
import sys
import tarfile
import types
from argparse import Namespace
from collections.abc import Callable
from pathlib import Path, PurePosixPath

SHARED_ROOT = Path("/opt/vits")
BACKUP_ROOT = Path("/vits-backups")
# One deployed app per base model (scripts/modal_train_job.py --model). Each names its
# SFT recipe, the uv dependency group its image installs, the suffix of its token audit
# files in the package, and its app-name suffix. Qwen keeps the original names and paths.
DEFAULT_MODEL = "qwen2.5-coder-7b"
MODELS = {
    DEFAULT_MODEL: {
        "recipe": "notebooks/sft/configs/shared_sft_lora_bf16.yaml",
        "group": "train",
        "tokens": "qwen",
        "app_suffix": "",
    },
    "gemma-4-e4b": {
        "recipe": "notebooks/sft/configs/shared_sft_lora_bf16.yaml",
        "group": "train-gemma",
        "tokens": "gemma",
        "app_suffix": "-gemma",
    },
}
RECIPE = MODELS[DEFAULT_MODEL]["recipe"]
BOOTSTRAP = "src/vitext2sql/modal_training.py"
PACKAGE = "processed/vibird_sft_vi"


def token_files(tokens: str) -> tuple[str, str, str]:
    """A tokenizer's audit files in the package (preparation/token_audit_vi.py)."""
    return (
        f"train_token_lengths_{tokens}.jsonl",
        f"tune_token_lengths_{tokens}.jsonl",
        f"token_audit_{tokens}.json",
    )


# Required in every snapshot; other models' token files are optional, complete sets.
PACKAGE_FILES = (
    "train.jsonl",
    "train_index.jsonl",
    "tune.jsonl",
    "tune_index.jsonl",
    "metadata.jsonl",
    "review.jsonl",
    "manifest.json",
    "README.md",
    "fit_exclusions.jsonl",
    "fit_exclusions_summary.json",
    "clean_outside_fit.jsonl",
    *token_files(MODELS[DEFAULT_MODEL]["tokens"]),
)
OUTPUT_FILES = frozenset(PACKAGE_FILES[:6])
DATA_SOURCES = (
    "vibird/vibird_train.json",
    "vibird/vibird_dev.json",
    "processed/vibird_sft_en/report.json",
    "processed/vibird_sft_en/clean.jsonl",
    "processed/vibird_sft_en/column_descriptions.jsonl",
)
READY_VERIFICATION = "local-sha256-upload-completed; remote-bytes-not-attested"
MAX_SOURCE_BYTES = 64 * 1024 * 1024
MAX_SOURCE_EXPANDED_BYTES = 128 * 1024 * 1024


class ModalTrainingError(ValueError):
    """Source, data, or durable preflight evidence is not safe to train on."""


def model_spec(model: str) -> dict:
    if not isinstance(model, str) or model not in MODELS:
        raise ModalTrainingError(f"SFT model must be one of: {', '.join(MODELS)}")
    return MODELS[model]


def resolve_runtime_settings(settings: dict, model: str | None = None) -> dict:
    """Select account routing only; the training recipe/resources stay shared."""
    selected = json.loads(json.dumps(settings))
    overrides = selected.pop("model_workspaces", {})
    if model is not None:
        model_spec(model)
        override = overrides.get(model, {})
        if set(override) - {"profile", "workspace", "environment"}:
            raise ModalTrainingError("Model workspace overrides may only change account routing")
        selected.update(override)
    selected.setdefault("workspace", selected.get("profile"))
    if any(
        not isinstance(selected.get(key), str) or not selected[key].strip()
        for key in ("profile", "workspace", "environment")
    ):
        raise ModalTrainingError("Explicit profile/workspace/environment are required")
    return selected


def preflight_directory(model: str) -> str:
    """Volume directory of a model's CPU preflight receipts (Qwen keeps the original)."""
    model_spec(model)
    return "modal-preflight" if model == DEFAULT_MODEL else f"modal-preflight-{model}"


def _canonical(value) -> bytes:
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def _digest(value) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _sha(value: str) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ModalTrainingError("Expected a lowercase SHA256 digest")
    return value


def _real_path(path: Path, *, directory=False) -> Path:
    path = Path(path)
    if not path.is_absolute() or ".." in path.parts:
        raise ModalTrainingError("Managed paths must be absolute")
    for ancestor in reversed((path, *path.parents)):
        info = ancestor.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise ModalTrainingError(f"Symlink is not allowed: {ancestor}")
    info = path.lstat()
    if directory:
        valid = stat.S_ISDIR(info.st_mode)
    else:
        valid = stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    if not valid:
        raise ModalTrainingError(f"Expected a real {'directory' if directory else 'file'}: {path}")
    return path


def _mount_directory(anchor: Path) -> Path:
    """Canonicalize only a fixed provider mount anchor, never its descendants."""
    return _real_path(Path(anchor).resolve(strict=True), directory=True)


def _shared_directories(shared_root: Path) -> dict[str, Path]:
    shared_root = _real_path(shared_root, directory=True)
    return {name: _mount_directory(shared_root / name) for name in ("data", "outputs")}


def _file_sha(path: Path) -> str:
    with _real_path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _json(path: Path) -> dict:
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ModalTrainingError("Duplicate JSON key")
            result[key] = value
        return result

    value = json.loads(_real_path(path).read_bytes(), object_pairs_hook=pairs)
    if not isinstance(value, dict):
        raise ModalTrainingError("Expected a JSON object")
    return value


def install_release(
    source_tar: bytes, commit: str, source_sha256: str, shared_root: Path = SHARED_ROOT
) -> Path:
    """Verify an authorized Git archive and reuse the existing Linux publisher."""
    if not isinstance(source_tar, bytes) or not 0 < len(source_tar) <= MAX_SOURCE_BYTES:
        raise ModalTrainingError("Source archive is empty or exceeds the safe size limit")
    if hashlib.sha256(source_tar).hexdigest() != _sha(source_sha256):
        raise ModalTrainingError("Source archive SHA256 mismatch")
    if (
        not isinstance(commit, str)
        or re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit) is None
    ):
        raise ModalTrainingError("Source commit must be a full lowercase Git SHA")
    shared_directories = _shared_directories(shared_root)
    try:
        with tarfile.open(fileobj=io.BytesIO(source_tar), mode="r:") as archive:
            members = archive.getmembers()
            if (
                len(members) > 20000
                or sum(member.size for member in members) > MAX_SOURCE_EXPANDED_BYTES
            ):
                raise ModalTrainingError("Source archive exceeds the expanded size limit")
            helpers = [member for member in members if member.name == "scripts/sync_remote.py"]
            if (
                len(helpers) != 1
                or not helpers[0].isreg()
                or not 0 < helpers[0].size <= 1024 * 1024
            ):
                raise ModalTrainingError("Archive must contain one regular sync_remote bootstrap")
            stream = archive.extractfile(helpers[0])
            if stream is None:
                raise ModalTrainingError("Cannot read the source publisher bootstrap")
            with stream:
                bootstrap = stream.read()
            if len(bootstrap) != helpers[0].size:
                raise ModalTrainingError("Truncated source publisher bootstrap")
    except (tarfile.TarError, EOFError) as exc:
        raise ModalTrainingError("Invalid uncompressed Git source archive") from exc
    helper = types.ModuleType("_vits_authorized_sync_remote")
    exec(compile(bootstrap, "scripts/sync_remote.py", "exec"), helper.__dict__)
    result = helper.deploy(
        shared_root,
        commit,
        io.BytesIO(source_tar),
        shared_directories=shared_directories,
    )
    release = shared_root / ".code-sync" / "releases" / commit
    if Path(result["release"]) != release:
        raise ModalTrainingError("Publisher returned an unexpected release path")
    return release


def _relative(value: str) -> str:
    if (
        not isinstance(value, str)
        or not value
        or "\\" in value
        or any(ord(char) < 32 for char in value)
        or PurePosixPath(value).is_absolute()
        or any(part in {"", ".", ".."} for part in value.split("/"))
    ):
        raise ModalTrainingError("Unsafe snapshot file path")
    return value


def validate_snapshot(data_mount: Path, snapshot_id: str, model: str = DEFAULT_MODEL) -> Path:
    """Hash actual snapshot bytes and require the exact Vietnamese SFT inventory.

    The model's token audit files are required; another model's are allowed only
    as a complete set.
    """
    snapshot_id = _sha(snapshot_id)
    required_tokens = model_spec(model)["tokens"]
    snapshot = _real_path(Path(data_mount) / "snapshots" / snapshot_id, directory=True)
    ready = _json(snapshot / "READY.json")
    upload = _json(snapshot / "upload_manifest.json")
    if (
        set(ready)
        != {"version", "dataset_manifest_sha256", "upload_manifest_sha256", "verification"}
        or type(ready["version"]) is not int
        or ready["version"] != 1
        or ready["dataset_manifest_sha256"] != snapshot_id
        or ready["verification"] != READY_VERIFICATION
        or _file_sha(snapshot / "upload_manifest.json") != _sha(ready["upload_manifest_sha256"])
        or _canonical(upload) != (snapshot / "upload_manifest.json").read_bytes()
    ):
        raise ModalTrainingError("Invalid snapshot READY attestation")
    if (
        set(upload) != {"version", "dataset_manifest_sha256", "files"}
        or type(upload["version"]) is not int
        or upload["version"] != 1
        or upload["dataset_manifest_sha256"] != snapshot_id
        or not isinstance(upload["files"], list)
    ):
        raise ModalTrainingError("Invalid upload inventory schema")
    entries = {}
    paths = []
    for entry in upload["files"]:
        if not isinstance(entry, dict) or set(entry) != {"label", "remote_path", "sha256", "size"}:
            raise ModalTrainingError("Invalid snapshot file metadata")
        relative = _relative(entry["remote_path"])
        if not relative.startswith("data/") or relative in entries:
            raise ModalTrainingError("Duplicate or non-data snapshot member")
        if (
            not isinstance(entry["label"], str)
            or type(entry["size"]) is not int
            or entry["size"] < 0
        ):
            raise ModalTrainingError("Invalid snapshot file label or size")
        path = _real_path(snapshot / relative)
        if path.stat().st_size != entry["size"] or _file_sha(path) != _sha(entry["sha256"]):
            raise ModalTrainingError(f"Snapshot file bytes differ: {relative}")
        entries[relative] = entry
        paths.append(relative)
    if paths != sorted(paths):
        raise ModalTrainingError("Snapshot inventory must be sorted by remote_path")
    data_dir = _real_path(snapshot / "data", directory=True)
    manifest_path = data_dir / PACKAGE / "manifest.json"
    if _file_sha(manifest_path) != snapshot_id:
        raise ModalTrainingError("Snapshot ID differs from the actual dataset manifest bytes")
    manifest = _json(manifest_path)
    if (
        manifest.get("version") != 3
        or manifest.get("policy") != "bird-vietnamese-sft-verified-v3"
        or manifest.get("dataset") != "vibird"
        or manifest.get("language") != "vi"
        or manifest.get("manifest_sha256")
        != _digest({key: value for key, value in manifest.items() if key != "manifest_sha256"})
    ):
        raise ModalTrainingError("Invalid Vietnamese v3 package manifest")
    expected = {f"data/{PACKAGE}/{name}": f"package/{name}" for name in PACKAGE_FILES}
    for spec in MODELS.values():
        names = [f"data/{PACKAGE}/{name}" for name in token_files(spec["tokens"])]
        present = sum(name in entries for name in names)
        if spec["tokens"] == required_tokens and present != len(names):
            raise ModalTrainingError(
                f"Snapshot lacks the {spec['tokens']} token audit; upload a snapshot with it"
            )
        if present not in (0, len(names)):
            raise ModalTrainingError(f"Incomplete {spec['tokens']} token audit in snapshot")
        if present:
            expected.update({name: f"package/{name.rsplit('/', 1)[1]}" for name in names})
    expected.update({f"data/{name}": f"data/{name}" for name in DATA_SOURCES})
    databases = manifest.get("database_sha256")
    if not isinstance(databases, dict) or not databases:
        raise ModalTrainingError("Missing snapshot database inventory")
    for database, digest in databases.items():
        if not isinstance(database, str) or re.fullmatch(r"[A-Za-z0-9_-]+", database) is None:
            raise ModalTrainingError("Unsafe database identifier")
        relative = f"data/bird/train_databases/{database}/{database}.sqlite"
        expected[relative] = f"sqlite/{database}"
        if relative not in entries or entries[relative]["sha256"] != _sha(digest):
            raise ModalTrainingError("Snapshot database differs from package declaration")
    if set(entries) != set(expected) or any(
        entries[path]["label"] != label for path, label in expected.items()
    ):
        raise ModalTrainingError("Snapshot does not contain the exact required inventory")
    outputs, sources = manifest.get("output_sha256"), manifest.get("source_sha256")
    if (
        not isinstance(outputs, dict)
        or set(outputs) != OUTPUT_FILES
        or not isinstance(sources, dict)
    ):
        raise ModalTrainingError("Invalid package output/source inventory")
    for name, digest in outputs.items():
        if entries[f"data/{PACKAGE}/{name}"]["sha256"] != _sha(digest):
            raise ModalTrainingError("Snapshot output differs from package declaration")
    for name in DATA_SOURCES:
        if entries[f"data/{name}"]["sha256"] != _sha(sources.get(f"data/{name}")):
            raise ModalTrainingError("Snapshot source differs from package declaration")
    actual = set()
    for path in snapshot.rglob("*"):
        relative = path.relative_to(snapshot).as_posix()
        if path.is_symlink():
            raise ModalTrainingError("Symlink in snapshot")
        if path.is_dir():
            _real_path(path, directory=True)
        else:
            _real_path(path)
            actual.add(relative)
    if actual != set(entries) | {"READY.json", "upload_manifest.json"}:
        raise ModalTrainingError("Snapshot contains unlisted files")
    return data_dir


@contextlib.contextmanager
def _release_imports(release: Path):
    """Never reuse modules whose ROOT belongs to the editable image checkout."""
    prefixes = ("vitext2sql",)

    def managed(name):
        return any(name == prefix or name.startswith(prefix + ".") for prefix in prefixes)

    previous = {name: module for name, module in sys.modules.copy().items() if managed(name)}
    old_path = sys.path[:]
    try:
        for name in previous:
            del sys.modules[name]
        sys.path[:0] = [str(release / "src"), str(release)]
        importlib.invalidate_caches()
        module = importlib.import_module("vitext2sql.data")
        if Path(module.ROOT) != release:
            raise ModalTrainingError("Installed project ROOT differs from the immutable release")
        yield
    finally:
        for name in list(sys.modules):
            if managed(name):
                del sys.modules[name]
        sys.modules.update(previous)
        sys.path[:] = old_path
        importlib.invalidate_caches()


def _binding(
    release,
    commit,
    source_sha256,
    snapshot_id,
    data_dir,
    expected_lock_sha256,
    expected_pyproject_sha256,
    model=DEFAULT_MODEL,
):
    recipe = model_spec(model)["recipe"]
    for name, expected in (
        ("uv.lock", expected_lock_sha256),
        ("pyproject.toml", expected_pyproject_sha256),
    ):
        if _file_sha(release / name) != _sha(expected):
            raise ModalTrainingError(f"Image dependency hash differs from bundled {name}")
    if _file_sha(release / BOOTSTRAP) != _file_sha(Path(__file__).absolute()):
        raise ModalTrainingError("Image runtime bootstrap differs from the committed source")
    return {
        "commit": commit,
        "source_sha256": _sha(source_sha256),
        "lock_sha256": expected_lock_sha256,
        "pyproject_sha256": expected_pyproject_sha256,
        "model": model,
        "recipe_sha256": _file_sha(release / recipe),
        "models_sha256": _file_sha(release / "notebooks/sft/configs/model_registry.yaml"),
        "dataset_manifest_sha256": snapshot_id,
        "upload_manifest_sha256": _file_sha(data_dir.parent / "upload_manifest.json"),
        "source_root": str(release),
        "data_dir": str(data_dir),
    }


def _receipt_path(output_mount, commit, snapshot_id, model=DEFAULT_MODEL):
    return output_mount / preflight_directory(model) / commit / snapshot_id / "receipt.json"


def _verify_receipt(path, binding, metadata, output_mount):
    receipt = _json(path)
    if (
        set(receipt)
        != {"version", "status", "binding", "audited_run", "audited_run_sha256", "fingerprint"}
        or type(receipt["version"]) is not int
        or receipt["version"] != 2
        or receipt["status"] != "completed"
        or receipt["binding"] != binding
    ):
        raise ModalTrainingError("A matching successful CPU preflight receipt is required")
    output_mount = _real_path(output_mount, directory=True)
    model = binding["model"]
    if path != _receipt_path(
        output_mount, binding["commit"], binding["dataset_manifest_sha256"], model
    ):
        raise ModalTrainingError("Preflight receipt is outside the canonical output mount")
    relative = receipt["audited_run"]
    parts = relative.split("/") if isinstance(relative, str) else []
    if (
        len(parts) != 5
        or parts[:4]
        != [
            preflight_directory(model),
            binding["commit"],
            binding["dataset_manifest_sha256"],
            "audits",
        ]
        or metadata._ID.fullmatch(parts[4]) is None
    ):
        raise ModalTrainingError("Invalid volume-relative preflight audited run")
    run_dir = output_mount / relative
    _real_path(run_dir, directory=True)
    if _file_sha(run_dir / "run.json") != _sha(receipt["audited_run_sha256"]):
        raise ModalTrainingError("CPU preflight run bytes changed")
    run = metadata._load_run(run_dir)
    if (
        run["mode"] != "prepared"
        or run["fingerprint"] != receipt["fingerprint"]
        or run["data"].get("manifest_sha256") != binding["dataset_manifest_sha256"]
        or run["data"].get("sqlite_verification", {}).get("status") != "verified"
        or run["code"].get("git_commit") != binding["commit"]
        or run["code"].get("dirty") is not False
    ):
        raise ModalTrainingError("CPU preflight receipt does not bind a strict audited run")
    sources = run["config"].get("sources", {})
    if any(
        sources.get(key) != binding[expected]
        for key, expected in (
            ("config_sha256", "recipe_sha256"),
            ("models_sha256", "models_sha256"),
            ("lock_sha256", "lock_sha256"),
        )
    ):
        raise ModalTrainingError("CPU preflight resolved recipe does not match its receipt")
    prepare = importlib.import_module("vitext2sql.training.config")
    expected_config = prepare.resolve_config(
        Path(binding["source_root"]) / model_spec(model)["recipe"],
        root=Path(binding["source_root"]),
        model_key=model,
    )
    expected_config["schedule"] = prepare.resolve_schedule(
        expected_config, run["data"]["counts"]["train"]
    )
    if run["config"] != expected_config:
        raise ModalTrainingError("CPU preflight resolved recipe changed")
    manifest = _json(Path(binding["data_dir"]) / PACKAGE / "manifest.json")
    sqlite = run["data"]["sqlite_verification"]
    if (
        sqlite.get("declared_sha256") != manifest["database_sha256"]
        or sqlite.get("verified_sha256") != manifest["database_sha256"]
    ):
        raise ModalTrainingError("CPU preflight did not verify every declared database")
    if run["code"] != metadata.code_snapshot(Path(binding["source_root"])):
        raise ModalTrainingError("CPU preflight source binding differs from the installed release")
    return receipt


def _commit_all(*callbacks):
    failures = []
    for callback in callbacks:
        try:
            callback()
        except BaseException as exc:
            failures.append(exc)
    if failures:
        raise failures[0]


def _callbacks(*callbacks):
    if any(not callable(callback) for callback in callbacks):
        raise TypeError("Provider volume commits must be callable")


def _receipt_directory(output_mount, commit, snapshot_id, model=DEFAULT_MODEL):
    directory = _real_path(output_mount, directory=True)
    for component in (preflight_directory(model), commit, snapshot_id):
        directory = directory / component
        if not directory.exists() and not directory.is_symlink():
            directory.mkdir()
        _real_path(directory, directory=True)
    return directory


def run_preflight(
    source_tar: bytes,
    commit: str,
    source_sha256: str,
    snapshot_id: str,
    *,
    output_commit: Callable[[], None],
    expected_lock_sha256: str,
    expected_pyproject_sha256: str,
    shared_root: Path = SHARED_ROOT,
    model: str = DEFAULT_MODEL,
) -> dict:
    """Run the real tokenizer/mask/SQLite-byte CPU audit; load no model weights."""
    _callbacks(output_commit)
    recipe = model_spec(model)["recipe"]
    receipt_path = None
    created_receipt = False
    try:
        release = install_release(source_tar, commit, source_sha256, shared_root)
        shared_directories = _shared_directories(shared_root)
        data_dir = validate_snapshot(shared_directories["data"], snapshot_id, model)
        output_mount = shared_directories["outputs"]
        binding = _binding(
            release,
            commit,
            source_sha256,
            snapshot_id,
            data_dir,
            expected_lock_sha256,
            expected_pyproject_sha256,
            model,
        )
        receipt_path = _receipt_path(output_mount, commit, snapshot_id, model)
        with _release_imports(release):
            metadata = importlib.import_module("vitext2sql.training.metadata")
            prepare = importlib.import_module("vitext2sql.training.config")
            if receipt_path.exists() or receipt_path.is_symlink():
                return _verify_receipt(receipt_path, binding, metadata, output_mount)
            _receipt_directory(output_mount, commit, snapshot_id, model)
            attempt = prepare.prepare(
                release / recipe,
                data_dir,
                receipt_path.parent / "audits",
                model_key=model,
                inspection=False,
                verify_sqlite=True,
                local_files_only=False,
            )
            run_dir = _real_path(Path(attempt["run_dir"]), directory=True)
            if (
                run_dir.parent != receipt_path.parent / "audits"
                or metadata._ID.fullmatch(run_dir.name) is None
            ):
                raise ModalTrainingError("CPU preflight returned an unexpected audit directory")
            receipt = {
                "version": 2,
                "status": "completed",
                "binding": binding,
                "audited_run": run_dir.relative_to(output_mount).as_posix(),
                "audited_run_sha256": _file_sha(run_dir / "run.json"),
                "fingerprint": attempt["fingerprint"],
            }
            metadata._write_exclusive(receipt_path, receipt)
            created_receipt = True
            return _verify_receipt(receipt_path, binding, metadata, output_mount)
    except BaseException:
        if created_receipt and receipt_path is not None:
            receipt_path.unlink(missing_ok=True)
            created_receipt = False
        raise
    finally:
        try:
            output_commit()
        except BaseException:
            if created_receipt and receipt_path is not None:
                receipt_path.unlink(missing_ok=True)
            raise


def run_training(
    source_tar: bytes,
    commit: str,
    source_sha256: str,
    snapshot_id: str,
    *,
    mode: str = "smoke",
    run_id: str | None = None,
    checkpoint_step: int | None = None,
    smoke: bool = False,
    output_commit: Callable[[], None],
    backup_commit: Callable[[], None],
    cache_commit: Callable[[], None],
    expected_lock_sha256: str,
    expected_pyproject_sha256: str,
    shared_root: Path = SHARED_ROOT,
    model: str = DEFAULT_MODEL,
) -> dict:
    """Require bound CPU evidence, then call the unchanged strict trainer interface."""
    _callbacks(output_commit, backup_commit, cache_commit)
    recipe = model_spec(model)["recipe"]
    try:
        if mode not in {"smoke", "full", "evaluate"} or type(smoke) is not bool:
            raise ModalTrainingError("Training mode must be smoke, full, or evaluate")
        if mode != "evaluate" and smoke:
            raise ModalTrainingError("The smoke selector is only for checkpoint evaluation")
        if (run_id is None) != (checkpoint_step is None):
            raise ModalTrainingError("Resume requires both run_id and checkpoint_step")
        if mode == "evaluate" and run_id is None:
            raise ModalTrainingError("Checkpoint evaluation requires a run and step")
        if checkpoint_step is not None and (
            type(checkpoint_step) is not int or checkpoint_step < 0
        ):
            raise ModalTrainingError("Checkpoint step must be a nonnegative integer")
        release = install_release(source_tar, commit, source_sha256, shared_root)
        shared_directories = _shared_directories(shared_root)
        data_dir = validate_snapshot(shared_directories["data"], snapshot_id, model)
        output_mount = shared_directories["outputs"]
        binding = _binding(
            release,
            commit,
            source_sha256,
            snapshot_id,
            data_dir,
            expected_lock_sha256,
            expected_pyproject_sha256,
            model,
        )
        with _release_imports(release):
            metadata = importlib.import_module("vitext2sql.training.metadata")
            _verify_receipt(
                _receipt_path(output_mount, commit, snapshot_id, model),
                binding,
                metadata,
                output_mount,
            )
            output_root = output_mount / "training/vibird-vi" / model
            is_smoke = mode == "smoke" or mode == "evaluate" and smoke
            run_dir = checkpoint = None
            if run_id is not None:
                if not isinstance(run_id, str) or metadata._ID.fullmatch(run_id) is None:
                    raise ModalTrainingError("Invalid training run identifier")
                run_dir = _real_path(output_root / run_id, directory=True)
                run = metadata._load_run(run_dir)
                if run["config"].get("experiment", {}).get("mode") != (
                    "smoke" if is_smoke else "full"
                ):
                    raise ModalTrainingError(
                        "Smoke and full runs cannot resume or evaluate as one another"
                    )
                checkpoint = _real_path(
                    run_dir / "checkpoints" / f"checkpoint-{checkpoint_step}", directory=True
                )
                metadata._verify_checkpoint(run_dir, checkpoint, run)
            args = Namespace(
                command="evaluate" if mode == "evaluate" else "train",
                config=release / recipe,
                model=model,
                data_dir=data_dir,
                out=output_root,
                backup_dir=_mount_directory(BACKUP_ROOT),
                smoke=is_smoke,
                run_dir=run_dir,
                resume_from=checkpoint,
                local_files_only=False,
            )
            trainer = importlib.import_module("vitext2sql.training.cli")

            def sync_callback():
                backup_commit()
                output_commit()

            return trainer.execute(args, sync_callback=sync_callback)
    finally:
        _commit_all(backup_commit, output_commit, cache_commit)
