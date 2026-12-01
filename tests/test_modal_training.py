"""Real archive, snapshot, and receipt checks without compute or network calls."""

import contextlib
import hashlib
import importlib
import io
import json
import shutil
import sys
import tarfile
from pathlib import Path

import pytest
import test_sft_audit as audit_fixtures

from vitext2sql import modal_training as runtime
from vitext2sql.training import metadata as metadata

audited_package = audit_fixtures.package

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "a" * 40
LINUX = pytest.mark.skipif(
    not sys.platform.startswith("linux"), reason="existing publisher requires Linux"
)


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def put(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def json_put(path, value):
    put(path, runtime._canonical(value))


@pytest.fixture
def shared(tmp_path):
    root = tmp_path / "shared"
    (root / "data").mkdir(parents=True)
    (root / "outputs").mkdir()
    return root


def alias_shared_mounts(shared):
    volumes = shared.parent / "provider-volumes"
    volumes.mkdir()
    mounts = {}
    for name in ("data", "outputs"):
        target = volumes / name
        (shared / name).rename(target)
        try:
            (shared / name).symlink_to(target, target_is_directory=True)
        except OSError:
            pytest.skip("symlink creation is unavailable")
        mounts[name] = target
    return mounts


@pytest.fixture
def source():
    files = [ROOT / "scripts/sync_remote.py", ROOT / "pyproject.toml", ROOT / "uv.lock"]
    files += sorted((ROOT / "src/vitext2sql").rglob("*.py"))
    files += [ROOT / "notebooks/sft/configs/model_registry.yaml", ROOT / runtime.RECIPE]
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w") as archive:
        for path in files:
            archive.add(path, arcname=path.relative_to(ROOT).as_posix(), recursive=False)
    payload = stream.getvalue()
    return payload, sha(payload)


@pytest.fixture
def snapshot(shared):
    staging = shared / "staging"
    for name in runtime.PACKAGE_FILES:
        put(staging / runtime.PACKAGE / name, (name + "\n").encode())
    for name in runtime.DATA_SOURCES:
        put(staging / name, b"[]\n")
    database = "fixture_db"
    db_path = f"bird/train_databases/{database}/{database}.sqlite"
    put(staging / db_path, b"hash-only fixture; no SQL should run")
    manifest = {
        "version": 3,
        "policy": "bird-vietnamese-sft-verified-v3",
        "dataset": "vibird",
        "language": "vi",
        "output_sha256": {
            name: sha((staging / runtime.PACKAGE / name).read_bytes())
            for name in runtime.OUTPUT_FILES
        },
        "source_sha256": {
            f"data/{name}": sha((staging / name).read_bytes()) for name in runtime.DATA_SOURCES
        },
        "database_sha256": {database: sha((staging / db_path).read_bytes())},
    }
    manifest["manifest_sha256"] = runtime._digest(manifest)
    json_put(staging / runtime.PACKAGE / "manifest.json", manifest)
    snapshot_id = sha((staging / runtime.PACKAGE / "manifest.json").read_bytes())
    folder = shared / "data/snapshots" / snapshot_id
    folder.mkdir(parents=True)
    shutil.move(str(staging), folder / "data")
    labels = {f"{runtime.PACKAGE}/{name}": f"package/{name}" for name in runtime.PACKAGE_FILES}
    labels.update({name: f"data/{name}" for name in runtime.DATA_SOURCES})
    labels[db_path] = f"sqlite/{database}"
    upload = {
        "version": 1,
        "dataset_manifest_sha256": snapshot_id,
        "files": [
            {
                "remote_path": f"data/{name}",
                "label": label,
                "sha256": sha((folder / "data" / name).read_bytes()),
                "size": (folder / "data" / name).stat().st_size,
            }
            for name, label in sorted(labels.items())
        ],
    }
    json_put(folder / "upload_manifest.json", upload)
    ready = {
        "version": 1,
        "dataset_manifest_sha256": snapshot_id,
        "upload_manifest_sha256": sha((folder / "upload_manifest.json").read_bytes()),
        "verification": runtime.READY_VERIFICATION,
    }
    json_put(folder / "READY.json", ready)
    return folder, snapshot_id


def reseal_upload(folder):
    ready = json.loads((folder / "READY.json").read_bytes())
    ready["upload_manifest_sha256"] = sha((folder / "upload_manifest.json").read_bytes())
    json_put(folder / "READY.json", ready)


def test_snapshot_validates_actual_bytes_not_provider_upload_claim(shared, snapshot):
    folder, snapshot_id = snapshot
    assert runtime.validate_snapshot(shared / "data", snapshot_id) == folder / "data"
    path = folder / "data" / runtime.PACKAGE / "train.jsonl"
    payload = path.read_bytes()
    path.write_bytes(b"X" * len(payload))
    with pytest.raises(runtime.ModalTrainingError, match="bytes differ"):
        runtime.validate_snapshot(shared / "data", snapshot_id)


@pytest.mark.parametrize(
    "damage",
    [
        "missing_ready",
        "ready_digest",
        "missing",
        "extra",
        "inventory",
        "size",
        "label",
        "duplicate",
        "traversal",
        "source_digest",
        "database_digest",
    ],
)
def test_snapshot_rejects_incomplete_or_changed_inventory(shared, snapshot, damage):
    folder, snapshot_id = snapshot
    upload = json.loads((folder / "upload_manifest.json").read_bytes())
    if damage == "missing_ready":
        (folder / "READY.json").unlink()
    elif damage == "ready_digest":
        ready = json.loads((folder / "READY.json").read_bytes())
        ready["upload_manifest_sha256"] = "0" * 64
        json_put(folder / "READY.json", ready)
    elif damage == "missing":
        (folder / upload["files"][0]["remote_path"]).unlink()
    elif damage == "extra":
        put(folder / "data/unlisted.txt", b"not in inventory")
    else:
        if damage == "inventory":
            upload["files"].pop()
        elif damage == "size":
            upload["files"][0]["size"] += 1
        elif damage == "label":
            upload["files"][0]["label"] = "wrong"
        elif damage == "duplicate":
            upload["files"].append(upload["files"][0])
        elif damage == "traversal":
            upload["files"][0]["remote_path"] = "data/../../outside"
        else:
            label = (
                "data/vibird/vibird_train.json"
                if damage == "source_digest"
                else "sqlite/fixture_db"
            )
            entry = next(row for row in upload["files"] if row["label"] == label)
            path = folder / entry["remote_path"]
            path.write_bytes(b"altered, with the upload inventory resealed")
            entry.update(sha256=sha(path.read_bytes()), size=path.stat().st_size)
        json_put(folder / "upload_manifest.json", upload)
        reseal_upload(folder)
    with pytest.raises((ValueError, OSError)):
        runtime.validate_snapshot(shared / "data", snapshot_id)


def test_snapshot_rejects_symlink_even_when_target_hash_matches(shared, snapshot):
    folder, snapshot_id = snapshot
    path = folder / "data" / runtime.PACKAGE / "train.jsonl"
    target = shared / "elsewhere"
    target.write_bytes(path.read_bytes())
    path.unlink()
    try:
        path.symlink_to(target)
    except OSError:
        pytest.skip("symlink creation is unavailable")
    with pytest.raises(runtime.ModalTrainingError, match="Symlink"):
        runtime.validate_snapshot(shared / "data", snapshot_id)


@LINUX
def test_install_uses_existing_release_format_and_refuses_changed_commit(shared, source):
    payload, digest = source
    release = runtime.install_release(payload, COMMIT, digest, shared)
    assert release == shared / ".code-sync/releases" / COMMIT
    manifest = json.loads((shared / ".code-sync/manifests" / f"{COMMIT}.json").read_bytes())
    assert manifest["commit"] == COMMIT
    assert set(manifest) == {"commit", "files", "directories", "links"}
    assert (release / "data").resolve() == shared / "data"
    assert runtime.install_release(payload, COMMIT, digest, shared) == release
    (release / "uv.lock").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Modified source"):
        runtime.install_release(payload, COMMIT, digest, shared)


@LINUX
def test_install_accepts_only_fixed_provider_mount_aliases(shared, source):
    mounts = alias_shared_mounts(shared)
    payload, digest = source
    release = runtime.install_release(payload, COMMIT, digest, shared)
    assert runtime._shared_directories(shared) == mounts
    for name, target in mounts.items():
        assert (release / name).readlink() == shared / name
        assert (release / name).resolve(strict=True) == target
        assert metadata._safe_path(target) == target


def test_shared_root_itself_cannot_be_a_provider_alias(shared):
    alias = shared.parent / "shared-alias"
    try:
        alias.symlink_to(shared, target_is_directory=True)
    except OSError:
        pytest.skip("symlink creation is unavailable")
    with pytest.raises(runtime.ModalTrainingError, match="Symlink"):
        runtime._shared_directories(alias)


@pytest.mark.parametrize("link", ["symlink", "hardlink"])
def test_canonical_mounts_do_not_hide_snapshot_descendant_links(shared, snapshot, link):
    _, snapshot_id = snapshot
    mounts = alias_shared_mounts(shared)
    path = mounts["data"] / "snapshots" / snapshot_id / "data" / runtime.PACKAGE / "train.jsonl"
    target = shared.parent / "outside-train.jsonl"
    if link == "symlink":
        path.rename(target)
        path.symlink_to(target)
    else:
        target.hardlink_to(path)
    with pytest.raises(runtime.ModalTrainingError, match="Symlink|Expected a real file"):
        runtime.validate_snapshot(mounts["data"], snapshot_id)


def test_bad_archive_hash_is_rejected_before_bootstrap_execution(shared, source):
    payload, digest = source
    with pytest.raises(runtime.ModalTrainingError, match="SHA256 mismatch"):
        runtime.install_release(payload + b"changed", COMMIT, digest, shared)
    assert not (shared / ".code-sync").exists()


@pytest.mark.parametrize("kind", ["missing", "duplicate", "symlink", "truncated"])
def test_archive_requires_single_regular_complete_publisher(shared, source, kind):
    payload, _ = source
    helper = (ROOT / "scripts/sync_remote.py").read_bytes()
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w") as archive:
        if kind != "missing":
            for _ in range(2 if kind == "duplicate" else 1):
                info = tarfile.TarInfo("scripts/sync_remote.py")
                info.size = len(helper)
                if kind == "symlink":
                    info.type, info.linkname, info.size = tarfile.SYMTYPE, "/outside", 0
                archive.addfile(info, io.BytesIO(helper))
    data = payload[: len(payload) // 2] if kind == "truncated" else stream.getvalue()
    with pytest.raises(ValueError):
        runtime.install_release(data, COMMIT, sha(data), shared)


@pytest.fixture
def bound_receipt(shared, source, snapshot, request):
    if not sys.platform.startswith("linux"):
        pytest.skip("existing release publisher requires Linux")
    payload, digest = source
    _, snapshot_id = snapshot
    if getattr(request, "param", False):
        alias_shared_mounts(shared)
    mounts = runtime._shared_directories(shared)
    folder = mounts["data"] / "snapshots" / snapshot_id
    release = runtime.install_release(payload, COMMIT, digest, shared)
    binding = runtime._binding(
        release,
        COMMIT,
        digest,
        snapshot_id,
        folder / "data",
        sha((ROOT / "uv.lock").read_bytes()),
        sha((ROOT / "pyproject.toml").read_bytes()),
    )
    path = runtime._receipt_path(mounts["outputs"], COMMIT, snapshot_id)
    from vitext2sql.training.config import resolve_config, resolve_schedule

    config = resolve_config(release / runtime.RECIPE, root=release)
    config["schedule"] = resolve_schedule(config, 2)
    declared = json.loads((folder / "data" / runtime.PACKAGE / "manifest.json").read_bytes())[
        "database_sha256"
    ]
    inputs = {
        "config": config,
        "code": metadata.code_snapshot(release),
        "data": {
            "manifest_sha256": snapshot_id,
            "counts": {"train": 2, "tune": 1},
            "sqlite_verification": {
                "status": "verified",
                "declared_sha256": declared,
                "verified_sha256": declared,
            },
        },
        "environment": {"device": "cpu"},
    }
    attempt = metadata.create_attempt(path.parent / "audits", inputs, [])
    run_dir = Path(attempt["run_dir"])
    receipt = {
        "version": 2,
        "status": "completed",
        "binding": binding,
        "audited_run": run_dir.relative_to(mounts["outputs"]).as_posix(),
        "audited_run_sha256": sha((run_dir / "run.json").read_bytes()),
        "fingerprint": attempt["fingerprint"],
    }
    json_put(path, receipt)
    return path, binding, receipt


def test_receipt_binds_real_immutable_audit_run(bound_receipt):
    path, binding, receipt = bound_receipt
    output_mount = path.parents[3]
    assert runtime._verify_receipt(path, binding, metadata, output_mount) == receipt
    (output_mount / receipt["audited_run"] / "mask_examples.json").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Mask audit"):
        runtime._verify_receipt(path, binding, metadata, output_mount)


@pytest.mark.parametrize(
    "field",
    [
        "commit",
        "source_sha256",
        "lock_sha256",
        "pyproject_sha256",
        "recipe_sha256",
        "models_sha256",
        "dataset_manifest_sha256",
        "upload_manifest_sha256",
    ],
)
def test_receipt_cannot_cross_source_dependency_recipe_or_data_binding(bound_receipt, field):
    path, binding, _ = bound_receipt
    changed = {**binding, field: "b" * len(binding[field])}
    with pytest.raises(runtime.ModalTrainingError, match="matching successful"):
        runtime._verify_receipt(path, changed, metadata, path.parents[3])


@pytest.mark.parametrize(
    "damage",
    [
        "absolute",
        "leading_dot",
        "traversal",
        "extra",
        "empty_component",
        "dot_component",
        "wrong_commit",
        "wrong_snapshot",
        "wrong_prefix",
        "backslash",
        "invalid_id",
        "not_string",
    ],
)
def test_receipt_rejects_nonexact_volume_relative_audit_paths(bound_receipt, damage):
    path, binding, receipt = bound_receipt
    output_mount = path.parents[3]
    relative = receipt["audited_run"]
    invalid = {
        "absolute": str(output_mount / relative),
        "leading_dot": f"./{relative}",
        "traversal": f"../{relative}",
        "extra": f"{relative}/run.json",
        "empty_component": relative.replace("/audits/", "//audits/"),
        "dot_component": relative.replace("/audits/", "/./audits/"),
        "wrong_commit": relative.replace(binding["commit"], "b" * 40, 1),
        "wrong_snapshot": relative.replace(binding["dataset_manifest_sha256"], "b" * 64, 1),
        "wrong_prefix": relative.replace("modal-preflight/", "training/", 1),
        "backslash": relative.replace("/", "\\"),
        "invalid_id": relative.rsplit("/", 1)[0] + "/not-a-run",
        "not_string": None,
    }
    json_put(path, {**receipt, "audited_run": invalid[damage]})
    with pytest.raises(runtime.ModalTrainingError, match="volume-relative"):
        runtime._verify_receipt(path, binding, metadata, output_mount)


def test_receipt_v1_has_no_absolute_path_fallback(bound_receipt):
    path, binding, receipt = bound_receipt
    output_mount = path.parents[3]
    json_put(
        path,
        {**receipt, "version": 1, "audited_run": str(output_mount / receipt["audited_run"])},
    )
    with pytest.raises(runtime.ModalTrainingError, match="matching successful"):
        runtime._verify_receipt(path, binding, metadata, output_mount)


def test_receipt_requires_its_exact_canonical_output_root(bound_receipt, tmp_path):
    path, binding, _ = bound_receipt
    with pytest.raises(runtime.ModalTrainingError, match="canonical output mount"):
        runtime._verify_receipt(path, binding, metadata, tmp_path)


@pytest.mark.parametrize("bound_receipt", [True], indirect=True)
@pytest.mark.parametrize("link", ["symlink", "hardlink"])
def test_receipt_canonical_mount_keeps_audit_descendant_link_protections(
    bound_receipt, shared, link
):
    path, binding, receipt = bound_receipt
    output_mount = path.parents[3]
    run_dir = output_mount / receipt["audited_run"]
    if link == "symlink":
        target = shared.parent / "outside-audit"
        run_dir.rename(target)
        run_dir.symlink_to(target, target_is_directory=True)
    else:
        (shared.parent / "outside-run.json").hardlink_to(run_dir / "run.json")
    with pytest.raises(runtime.ModalTrainingError, match="Symlink|Expected a real file"):
        runtime._verify_receipt(path, binding, metadata, output_mount)


@LINUX
def test_missing_receipt_blocks_training_before_model_import(shared, source, snapshot):
    payload, digest = source
    _, snapshot_id = snapshot
    commits = []
    with pytest.raises(FileNotFoundError):
        runtime.run_training(
            payload,
            COMMIT,
            digest,
            snapshot_id,
            mode="full",
            output_commit=lambda: commits.append("outputs"),
            backup_commit=lambda: commits.append("backups"),
            cache_commit=lambda: commits.append("cache"),
            expected_lock_sha256=sha((ROOT / "uv.lock").read_bytes()),
            expected_pyproject_sha256=sha((ROOT / "pyproject.toml").read_bytes()),
            shared_root=shared,
        )
    assert commits == ["backups", "outputs", "cache"]
    assert not (shared / "outputs/training").exists()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"run_id": "missing-step"},
        {"checkpoint_step": 1},
        {"mode": "evaluate"},
        {"checkpoint_step": True, "run_id": "bad"},
        {"mode": "full", "smoke": True},
    ],
)
def test_invalid_resume_arguments_fail_before_release_install(shared, kwargs):
    commits = []
    with pytest.raises(runtime.ModalTrainingError):
        runtime.run_training(
            b"not a source archive",
            COMMIT,
            "0" * 64,
            "0" * 64,
            output_commit=lambda: commits.append("outputs"),
            backup_commit=lambda: commits.append("backups"),
            cache_commit=lambda: commits.append("cache"),
            expected_lock_sha256="0" * 64,
            expected_pyproject_sha256="0" * 64,
            shared_root=shared,
            **kwargs,
        )
    assert commits == ["backups", "outputs", "cache"]
    assert not (shared / ".code-sync").exists()


def test_final_commit_failure_cannot_report_success_and_other_volumes_still_commit(shared):
    commits = []

    def failed_commit():
        commits.append("backups")
        raise OSError("provider commit failed")

    with pytest.raises(OSError, match="provider commit failed"):
        runtime.run_training(
            b"invalid",
            COMMIT,
            "0" * 64,
            "0" * 64,
            mode="invalid",
            output_commit=lambda: commits.append("outputs"),
            backup_commit=failed_commit,
            cache_commit=lambda: commits.append("cache"),
            expected_lock_sha256="0" * 64,
            expected_pyproject_sha256="0" * 64,
            shared_root=shared,
        )
    assert commits == ["backups", "outputs", "cache"]


@LINUX
@pytest.mark.parametrize("dependency", ["uv.lock", "pyproject.toml"])
def test_preflight_rejects_image_dependency_mismatch_without_receipt_or_tokenizer(
    shared, source, snapshot, dependency
):
    payload, digest = source
    _, snapshot_id = snapshot
    expected = {
        "expected_lock_sha256": sha((ROOT / "uv.lock").read_bytes()),
        "expected_pyproject_sha256": sha((ROOT / "pyproject.toml").read_bytes()),
    }
    expected["expected_lock_sha256" if dependency == "uv.lock" else "expected_pyproject_sha256"] = (
        "0" * 64
    )
    commits = []
    with pytest.raises(runtime.ModalTrainingError, match="Image dependency hash"):
        runtime.run_preflight(
            payload,
            COMMIT,
            digest,
            snapshot_id,
            output_commit=lambda: commits.append("outputs"),
            shared_root=shared,
            **expected,
        )
    assert commits == ["outputs"]
    assert not runtime._receipt_path(shared / "outputs", COMMIT, snapshot_id).exists()


@LINUX
def test_committed_runtime_must_match_image_bootstrap_bytes(shared, source, snapshot, monkeypatch):
    payload, digest = source
    folder, snapshot_id = snapshot
    release = runtime.install_release(payload, COMMIT, digest, shared)
    wrong_bootstrap = shared / "wrong_bootstrap.py"
    wrong_bootstrap.write_bytes(b"old runtime image")
    monkeypatch.setattr(runtime, "__file__", str(wrong_bootstrap))
    with pytest.raises(runtime.ModalTrainingError, match="runtime bootstrap differs"):
        runtime._binding(
            release,
            COMMIT,
            digest,
            snapshot_id,
            folder / "data",
            sha((ROOT / "uv.lock").read_bytes()),
            sha((ROOT / "pyproject.toml").read_bytes()),
        )


@LINUX
def test_release_imports_use_immutable_root_and_restore_existing_modules(shared, source):
    import importlib

    original = importlib.import_module("vitext2sql.data")
    payload, digest = source
    release = runtime.install_release(payload, COMMIT, digest, shared)
    with runtime._release_imports(release):
        installed = importlib.import_module("vitext2sql.data")
        assert installed is not original
        assert installed.ROOT == release
    assert importlib.import_module("vitext2sql.data") is original


@pytest.fixture
def audited_source_snapshot(shared, source, audited_package):
    package_root, data, package, tokenizer, _ = audited_package
    audit_path = package / "token_audit_qwen.json"
    audit = json.loads(audit_path.read_bytes())
    from vitext2sql.training.config import resolve_config

    config = resolve_config(ROOT / runtime.RECIPE)
    audit.update(model=config["model"]["hf_id"], revision=config["model"]["revision"])
    json_put(audit_path, audit)
    for name in runtime.PACKAGE_FILES:
        if not (package / name).exists():
            put(package / name, b"ancillary fixture\n")
    stream = io.BytesIO()
    with tarfile.open(fileobj=io.BytesIO(source[0]), mode="r:") as original:
        with tarfile.open(fileobj=stream, mode="w") as archive:
            for member in original:
                archive.addfile(member, original.extractfile(member))
            for path in sorted(package_root.rglob("*")):
                if path.is_file():
                    archive.add(path, arcname=path.relative_to(package_root).as_posix())
    payload = stream.getvalue()
    snapshot_id = sha((package / "manifest.json").read_bytes())
    folder = shared / "data/snapshots" / snapshot_id
    folder.mkdir(parents=True)
    shutil.move(str(data), folder / "data")
    manifest = json.loads((folder / "data" / runtime.PACKAGE / "manifest.json").read_bytes())
    labels = {f"{runtime.PACKAGE}/{name}": f"package/{name}" for name in runtime.PACKAGE_FILES}
    labels.update({name: f"data/{name}" for name in runtime.DATA_SOURCES})
    labels.update(
        {
            f"bird/train_databases/{database}/{database}.sqlite": f"sqlite/{database}"
            for database in manifest["database_sha256"]
        }
    )
    upload = {
        "version": 1,
        "dataset_manifest_sha256": snapshot_id,
        "files": [
            {
                "label": label,
                "remote_path": f"data/{name}",
                "size": (folder / "data" / name).stat().st_size,
                "sha256": sha((folder / "data" / name).read_bytes()),
            }
            for name, label in sorted(labels.items())
        ],
    }
    json_put(folder / "upload_manifest.json", upload)
    json_put(
        folder / "READY.json",
        {
            "version": 1,
            "dataset_manifest_sha256": snapshot_id,
            "upload_manifest_sha256": sha((folder / "upload_manifest.json").read_bytes()),
            "verification": runtime.READY_VERIFICATION,
        },
    )
    return payload, sha(payload), snapshot_id, tokenizer


@LINUX
@pytest.mark.parametrize("commit_fails", [False, True])
@pytest.mark.parametrize("provider_aliases", [False, True])
def test_real_cpu_audit_publishes_receipt_only_after_provider_commit(
    shared, audited_source_snapshot, monkeypatch, commit_fails, provider_aliases
):
    payload, digest, snapshot_id, tokenizer = audited_source_snapshot
    mounts = (
        alias_shared_mounts(shared) if provider_aliases else runtime._shared_directories(shared)
    )
    actual_imports = runtime._release_imports
    observed = []

    @contextlib.contextmanager
    def tokenizer_fixture(release):
        with actual_imports(release):
            prepare = importlib.import_module("vitext2sql.training.config")

            def local_tokenizer(config, data_dir, local_files_only):
                audit = json.loads(
                    (data_dir / runtime.PACKAGE / "token_audit_qwen.json").read_bytes()
                )
                assert audit["model"] == config["model"]["hf_id"]
                assert audit["revision"] == config["model"]["revision"]
                observed.append("pinned-tokenizer")
                return tokenizer

            monkeypatch.setattr(prepare, "_tokenizer", local_tokenizer)
            yield

    monkeypatch.setattr(runtime, "_release_imports", tokenizer_fixture)

    def commit():
        observed.append("outputs-commit")
        if commit_fails:
            raise OSError("provider commit failed")

    kwargs = {
        "output_commit": commit,
        "shared_root": shared,
        "expected_lock_sha256": sha((ROOT / "uv.lock").read_bytes()),
        "expected_pyproject_sha256": sha((ROOT / "pyproject.toml").read_bytes()),
    }
    path = runtime._receipt_path(mounts["outputs"], COMMIT, snapshot_id)
    if commit_fails:
        with pytest.raises(OSError, match="provider commit failed"):
            runtime.run_preflight(payload, COMMIT, digest, snapshot_id, **kwargs)
        assert not path.exists()
    else:
        receipt = runtime.run_preflight(payload, COMMIT, digest, snapshot_id, **kwargs)
        assert receipt == json.loads(path.read_bytes())
        assert receipt["version"] == 2
        assert receipt["binding"]["data_dir"] == str(
            mounts["data"] / "snapshots" / snapshot_id / "data"
        )
        run_dir = mounts["outputs"] / receipt["audited_run"]
        assert metadata._safe_path(run_dir) == run_dir
        run = metadata._load_run(run_dir)
        assert run["data"]["sqlite_verification"]["status"] == "verified"
        assert run["data"]["verification_scope"]["sql_executed"] is False
        assert run["data"]["counts"] == {"train": 2, "tune": 1}
        assert run["mode"] == "prepared"
    assert observed == ["pinned-tokenizer", "outputs-commit"]


def _add_snapshot_files(folder, names):
    upload = json.loads((folder / "upload_manifest.json").read_bytes())
    for name in names:
        path = folder / "data" / runtime.PACKAGE / name
        put(path, (name + "\n").encode())
        upload["files"].append(
            {
                "remote_path": f"data/{runtime.PACKAGE}/{name}",
                "label": f"package/{name}",
                "sha256": sha(path.read_bytes()),
                "size": path.stat().st_size,
            }
        )
    upload["files"].sort(key=lambda entry: entry["remote_path"])
    json_put(folder / "upload_manifest.json", upload)
    reseal_upload(folder)


def test_each_model_requires_its_own_complete_token_audit(shared, snapshot):
    folder, snapshot_id = snapshot
    gemma = "gemma-4-e4b"
    with pytest.raises(runtime.ModalTrainingError, match="lacks the gemma token audit"):
        runtime.validate_snapshot(shared / "data", snapshot_id, gemma)
    _add_snapshot_files(folder, runtime.token_files("gemma")[:1])
    with pytest.raises(runtime.ModalTrainingError, match="gemma token audit"):
        runtime.validate_snapshot(shared / "data", snapshot_id)  # partial set, even for Qwen
    _add_snapshot_files(folder, runtime.token_files("gemma")[1:])
    for model in (runtime.DEFAULT_MODEL, gemma):
        assert runtime.validate_snapshot(shared / "data", snapshot_id, model) == folder / "data"


def test_models_keep_separate_recipes_receipts_and_apps():
    assert runtime.RECIPE == runtime.MODELS[runtime.DEFAULT_MODEL]["recipe"]
    assert runtime.preflight_directory(runtime.DEFAULT_MODEL) == "modal-preflight"
    assert runtime.preflight_directory("gemma-4-e4b") == "modal-preflight-gemma-4-e4b"
    for spec in runtime.MODELS.values():
        assert (ROOT / spec["recipe"]).is_file()
    assert runtime.MODELS["gemma-4-e4b"]["group"] == "train-gemma"
    with pytest.raises(runtime.ModalTrainingError, match="must be one of"):
        runtime.model_spec("llama")
