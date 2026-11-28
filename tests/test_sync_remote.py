"""Isolated Linux regressions for the public remote publisher and SSH protocol."""

import importlib.util
import io
import json
import os
import stat
import sys
import tarfile
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "sync_remote", Path(__file__).resolve().parents[1] / "scripts" / "sync_remote.py"
)
remote = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(remote)
pytestmark = pytest.mark.skipif(
    not sys.platform.startswith("linux"), reason="Requires Linux flock and symlink semantics"
)
A = "a" * 40
B = "b" * 40
C = "c" * 64


def archive(files=None, *, extras=()):
    """Construct deterministic tar bytes, including deliberately unsafe test members."""
    if files is None:
        files = {"src/project/main.py": b"print('committed')\n", "README.md": b"source\n"}
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w", format=tarfile.PAX_FORMAT) as bundle:
        for name, content in files.items():
            member = tarfile.TarInfo(name)
            member.size = len(content)
            member.mode = 0o644
            member.mtime = 0
            bundle.addfile(member, io.BytesIO(content))
        for member, content in extras:
            bundle.addfile(member, io.BytesIO(content) if content is not None else None)
    output.seek(0)
    return output


def snapshot(path):
    """Capture content/modes/file mtimes without traversing any symlink."""
    result = {}
    for parent, directories, files in os.walk(path, followlinks=False):
        for name in directories + files:
            target = Path(parent) / name
            info = target.lstat()
            if stat.S_ISLNK(info.st_mode):
                value = ("link", os.readlink(target))
            elif stat.S_ISREG(info.st_mode):
                value = ("file", target.read_bytes())
            else:
                value = ("directory",)
            result[target.relative_to(path).as_posix()] = (
                info.st_mode,
                None if stat.S_ISDIR(info.st_mode) else info.st_mtime_ns,
                value,
            )
    return result


@pytest.fixture
def root(tmp_path):
    root = tmp_path / "existing project"
    root.mkdir()
    for name in ("data", "outputs", ".venv", "scripts"):
        (root / name).mkdir()
        (root / name / "sentinel").write_bytes(f"existing {name}".encode())
    (root / ".env").write_bytes(b"PRIVATE=never-export\n")
    (root / "README.md").write_bytes(b"old cloud source\n")
    return root


@pytest.fixture
def mounted_shared(root, tmp_path):
    volumes = tmp_path / "provider-volumes"
    volumes.mkdir()
    mounts = {}
    for name in ("data", "outputs"):
        target = volumes / name
        (root / name).rename(target)
        (root / name).symlink_to(target, target_is_directory=True)
        mounts[name] = target
    return mounts


def current(root):
    return root / ".code-sync" / "current"


def protected(root):
    return {name: snapshot(root / name) for name in ("data", "outputs", ".venv", "scripts")} | {
        name: (root / name).read_bytes() for name in (".env", "README.md")
    }


def test_status_is_read_only_before_and_after_initialization(root):
    before = snapshot(root)
    assert remote.status(root) == {
        "status": "not_initialized",
        "current_commit": None,
        "dirty": False,
        "root": str(root),
    }
    assert snapshot(root) == before
    remote.deploy(root, A, archive())
    before = snapshot(root)
    assert remote.status(root)["current_commit"] == A
    assert snapshot(root) == before


def test_atomic_update_preserves_old_release_and_all_existing_assets(root, monkeypatch):
    assets = protected(root)
    first = remote.deploy(root, A, archive())
    first_release = Path(first["release"])
    first_snapshot = snapshot(first_release)
    replace = remote.os.replace
    observed = []

    def observe_switch(source, destination):
        if Path(destination) == current(root):
            observed.append(os.readlink(current(root)))
            assert remote.status(root)["current_commit"] == A
            assert Path(source).is_symlink()
            assert os.readlink(source) == f"releases/{B}"
        return replace(source, destination)

    monkeypatch.setattr(remote.os, "replace", observe_switch)
    result = remote.deploy(root, B, archive({"src/project/main.py": b"second\n"}))
    assert result["status"] == "deployed"
    assert observed == [f"releases/{A}"]
    assert os.readlink(current(root)) == f"releases/{B}"
    assert snapshot(first_release) == first_snapshot
    assert protected(root) == assets
    release = Path(result["release"])
    for name in ("data", "outputs"):
        assert os.readlink(release / name) == str(root / name)
    assert not (release / ".env").exists()
    assert not (release / ".venv").exists()


def test_hash_and_executable_modes_are_recorded_and_normalized(root):
    executable = tarfile.TarInfo("scripts/run.sh")
    executable.mode = 0o4777
    executable.size = 4
    result = remote.deploy(root, A, archive(extras=[(executable, b"run\n")]))
    release = Path(result["release"])
    manifest = json.loads((root / f".code-sync/manifests/{A}.json").read_text())
    import hashlib

    assert manifest["files"]["scripts/run.sh"] == {
        "sha256": hashlib.sha256(b"run\n").hexdigest(),
        "mode": 0o755,
    }
    assert stat.S_IMODE((release / "scripts/run.sh").stat().st_mode) == 0o755
    assert stat.S_IMODE((release / "README.md").stat().st_mode) == 0o644
    assert manifest["links"] == {name: str(root / name) for name in ("data", "outputs")}
    assert manifest["commit"] == A


@pytest.mark.parametrize("change", ["content", "mode", "unexpected", "missing", "directory"])
def test_modified_active_source_blocks_status_and_deployment(root, change):
    remote.deploy(root, A, archive())
    source = current(root) / "src/project/main.py"
    if change == "content":
        source.write_bytes(b"user modification\n")
    elif change == "mode":
        source.chmod(0o755)
    elif change == "unexpected":
        (current(root) / "user-notes.txt").write_bytes(b"keep me")
    elif change == "missing":
        source.unlink()
    else:
        (current(root) / "new-empty-dir").mkdir()
    before = snapshot(root)
    with pytest.raises(remote.SyncError):
        remote.status(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, B, archive())
    assert snapshot(root) == before
    assert os.readlink(current(root)) == f"releases/{A}"


def test_reproducible_caches_are_ignored_but_not_arbitrary_cache_content(root):
    remote.deploy(root, A, archive())
    cached = current(root) / "src/project/__pycache__"
    cached.mkdir()
    (cached / "main.cpython-310.pyc").write_bytes(b"runtime cache")
    for name in (".pytest_cache", ".ruff_cache"):
        directory = current(root) / name / "nested"
        directory.mkdir(parents=True)
        (directory / "state").write_bytes(b"runtime cache")
    assert remote.status(root)["dirty"] is False
    assert remote.deploy(root, A, archive())["status"] == "unchanged"
    (cached / "user.txt").write_bytes(b"not a Python cache")
    with pytest.raises(remote.SyncError):
        remote.deploy(root, B, archive())
    assert os.readlink(current(root)) == f"releases/{A}"


@pytest.mark.parametrize("name", [".pytest_cache", ".ruff_cache", "src/project/__pycache__"])
def test_cache_named_symlinks_are_never_ignored(root, tmp_path, name):
    remote.deploy(root, A, archive())
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep").write_bytes(b"untouched")
    (current(root) / name).symlink_to(outside, target_is_directory=True)
    before = snapshot(outside)
    with pytest.raises(remote.SyncError):
        remote.status(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, B, archive())
    assert snapshot(outside) == before


@pytest.mark.parametrize(
    "name",
    [
        "../escape",
        "/tmp/escape",
        "src/../../escape",
        "src/./file",
        "src//file",
        "src\\escape",
        "data/leak",
        "outputs/result",
        "src/.env",
        "configs/.env.local",
        "src/__pycache__/cached.pyc",
        "EDA/figures/plot.png",
        "src/model.safetensors",
        "configs/private.key",
        "configs/.ssh/config",
        "configs/credentials.json",
    ],
)
def test_unsafe_archive_paths_preserve_current_and_shared_assets(root, name):
    remote.deploy(root, A, archive())
    assets = protected(root)
    before = snapshot(current(root).resolve())
    with pytest.raises(remote.SyncError):
        remote.deploy(root, B, archive({name: b"unsafe"}))
    assert os.readlink(current(root)) == f"releases/{A}"
    assert snapshot(current(root).resolve()) == before
    assert protected(root) == assets
    assert not (root / ".code-sync/releases" / B).exists()
    assert not list((root / ".code-sync/releases").glob(".staging-*"))


@pytest.mark.parametrize(
    "kind", [tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.FIFOTYPE, tarfile.CHRTYPE]
)
def test_tar_links_and_special_files_are_refused(root, kind):
    remote.deploy(root, A, archive())
    member = tarfile.TarInfo("src/unsafe")
    member.type = kind
    member.linkname = str(root / "data/sentinel")
    assets = protected(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, B, archive(extras=[(member, None)]))
    assert os.readlink(current(root)) == f"releases/{A}"
    assert protected(root) == assets


@pytest.mark.parametrize("invalid", ["header", "truncated", "empty", "duplicate", "file-parent"])
def test_invalid_tar_is_not_activated(root, invalid):
    remote.deploy(root, A, archive())
    if invalid == "header":
        payload = io.BytesIO(b"not a tar archive")
    elif invalid == "truncated":
        payload = io.BytesIO(archive({"src/main.py": b"x" * 2048}).getvalue()[:600])
    elif invalid == "empty":
        payload = archive({})
    elif invalid == "duplicate":
        member = tarfile.TarInfo("README.md")
        member.size = 1
        payload = archive(extras=[(member, b"x")])
    else:
        payload = archive({"src/main.py": b"file", "src/main.py/child": b"child"})
    assets = protected(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, B, payload)
    assert os.readlink(current(root)) == f"releases/{A}"
    assert protected(root) == assets


def test_idempotence_and_reactivation_of_an_existing_immutable_release(root):
    first = remote.deploy(root, A, archive())
    before = snapshot(root)
    assert remote.deploy(root, A, archive())["status"] == "unchanged"
    assert snapshot(root) == before
    remote.deploy(root, C, archive({"README.md": b"another release"}))
    assert remote.deploy(root, A, archive())["status"] == "deployed"
    assert str(current(root).resolve()) == first["release"]
    with pytest.raises(remote.SyncError, match="differs"):
        remote.deploy(root, A, archive({"README.md": b"different commit content"}))
    assert remote.status(root)["current_commit"] == A


def test_modified_inactive_target_is_not_overwritten_or_activated(root):
    first = remote.deploy(root, A, archive())
    remote.deploy(root, B, archive())
    changed = Path(first["release"]) / "README.md"
    changed.write_bytes(b"old release user changes")
    before = snapshot(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, A, archive())
    assert snapshot(root) == before
    assert remote.status(root)["current_commit"] == B


@pytest.mark.parametrize("target", [".code-sync", ".code-sync/releases", ".code-sync/manifests"])
def test_managed_directory_symlinks_are_refused_without_touching_target(root, tmp_path, target):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep").write_bytes(b"user")
    destination = root / target
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.symlink_to(outside, target_is_directory=True)
    before = snapshot(root)
    external = snapshot(outside)
    with pytest.raises(remote.SyncError):
        remote.status(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, A, archive())
    assert snapshot(root) == before
    assert snapshot(outside) == external


@pytest.mark.parametrize("target", ["data", "outputs"])
def test_changed_shared_links_are_refused(root, tmp_path, target):
    remote.deploy(root, A, archive())
    link = current(root) / target
    link.unlink()
    link.symlink_to(tmp_path, target_is_directory=True)
    assets = protected(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, B, archive())
    assert protected(root) == assets
    assert os.readlink(current(root)) == f"releases/{A}"


@pytest.mark.parametrize("change", ["contents", "symlink", "mode"])
def test_modified_env_is_never_overwritten(root, change):
    remote.deploy(root, A, archive())
    environment = root / ".code-sync/env.sh"
    if change == "contents":
        environment.write_bytes(b"user shell customization\n")
    elif change == "symlink":
        environment.unlink()
        environment.symlink_to(root / ".env")
    else:
        environment.chmod(0o755)
    before = snapshot(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, B, archive())
    assert snapshot(root) == before


@pytest.mark.parametrize("target", ["env", "source"])
def test_user_edits_during_upload_are_checked_before_activation(root, monkeypatch, target):
    remote.deploy(root, A, archive())
    assets = protected(root)
    extract = remote._extract
    edited = (
        root / ".code-sync/env.sh" if target == "env" else current(root) / "src/project/main.py"
    )

    def edit_after_extraction(*args):
        manifest = extract(*args)
        edited.write_bytes(b"concurrent user edit")
        return manifest

    monkeypatch.setattr(remote, "_extract", edit_after_extraction)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, B, archive())
    assert edited.read_bytes() == b"concurrent user edit"
    assert os.readlink(current(root)) == f"releases/{A}"
    assert not (root / ".code-sync/releases" / B).exists()
    assert protected(root) == assets


def test_unknown_existing_target_release_is_not_removed_or_overwritten(root):
    remote.deploy(root, A, archive())
    target = root / ".code-sync/releases" / B
    target.mkdir()
    (target / "user-file").write_bytes(b"preserve")
    before = snapshot(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, B, archive())
    assert snapshot(root) == before
    assert os.readlink(current(root)) == f"releases/{A}"


def test_publication_lock_is_nonblocking_and_never_unlinked(root):
    import fcntl

    remote.deploy(root, A, archive())
    lock = root / ".code-sync/.lock"
    inode = lock.stat().st_ino
    with lock.open("rb") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(remote.SyncError, match="in progress"):
            remote.deploy(root, B, archive())
    assert lock.stat().st_ino == inode
    assert remote.status(root)["current_commit"] == A


@pytest.mark.parametrize("target", ["current", "env.sh", ".lock"])
def test_unknown_managed_files_are_not_overwritten(root, target):
    managed = root / ".code-sync"
    managed.mkdir()
    (managed / target).write_bytes(b"unknown user file")
    before = snapshot(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, A, archive())
    assert snapshot(root) == before


@pytest.mark.parametrize("commit", ["HEAD", "a" * 39, "g" * 40, "../" + "a" * 40])
def test_invalid_commit_refused_before_remote_writes(root, commit):
    before = snapshot(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, commit, archive())
    assert snapshot(root) == before


def test_root_and_shared_directories_must_be_real_existing_directories(root, tmp_path):
    alias = tmp_path / "alias"
    alias.symlink_to(root, target_is_directory=True)
    with pytest.raises(remote.SyncError):
        remote.deploy(alias, A, archive())
    data = root / "data"
    data.rename(root / "original-data")
    data.symlink_to(root / "original-data", target_is_directory=True)
    before = snapshot(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, A, archive())
    assert snapshot(root) == before


def test_provider_mount_aliases_require_explicit_verified_targets(root, mounted_shared):
    before = snapshot(root)
    shared_before = {name: snapshot(target) for name, target in mounted_shared.items()}
    with pytest.raises(remote.SyncError):
        remote.status(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, A, archive())
    assert snapshot(root) == before
    result = remote.deploy(root, A, archive(), shared_directories=mounted_shared)
    release = Path(result["release"])
    manifest = json.loads((root / f".code-sync/manifests/{A}.json").read_bytes())
    assert manifest["links"] == {name: str(root / name) for name in ("data", "outputs")}
    for name, target in mounted_shared.items():
        assert (release / name).readlink() == root / name
        assert (release / name).resolve(strict=True) == target
        assert snapshot(target) == shared_before[name]
    assert (
        remote.deploy(root, A, archive(), shared_directories=mounted_shared)["status"]
        == "unchanged"
    )
    with pytest.raises(remote.SyncError):
        remote.deploy(root, B, archive())


@pytest.mark.parametrize(
    "keys", [(), ("data",), ("outputs",), ("data", "outputs", "backup")]
)
def test_provider_targets_require_exact_shared_names(root, mounted_shared, keys):
    supplied = {name: mounted_shared.get(name, root) for name in keys}
    before = snapshot(root)
    with pytest.raises(remote.SyncError, match="exactly data and outputs"):
        remote.deploy(root, A, archive(), shared_directories=supplied)
    assert snapshot(root) == before


@pytest.mark.parametrize(
    "damage",
    [
        "relative",
        "traversal",
        "symlink",
        "ancestor",
        "file",
        "missing",
        "mismatch",
        "escaped",
        "string",
    ],
)
def test_provider_targets_must_be_exact_canonical_real_directories(
    root, mounted_shared, tmp_path, damage
):
    target = mounted_shared["data"]
    if damage == "relative":
        invalid = Path("relative-data")
    elif damage == "traversal":
        invalid = target.parent / ".." / target.parent.name / target.name
    elif damage in {"symlink", "ancestor"}:
        alias = tmp_path / "alias"
        alias.symlink_to(
            target if damage == "symlink" else target.parent, target_is_directory=True
        )
        invalid = alias if damage == "symlink" else alias / target.name
    elif damage == "file":
        invalid = target / "sentinel"
    elif damage == "missing":
        invalid = tmp_path / "missing"
    elif damage == "mismatch":
        invalid = mounted_shared["outputs"]
    elif damage == "escaped":
        invalid = tmp_path / "unrelated"
        invalid.mkdir()
    else:
        invalid = str(target)
    before = snapshot(root)
    with pytest.raises(remote.SyncError):
        remote.deploy(
            root, A, archive(), shared_directories={**mounted_shared, "data": invalid}
        )
    assert snapshot(root) == before


def test_provider_opt_in_never_allows_an_aliased_project_root(root, mounted_shared, tmp_path):
    alias = tmp_path / "project-alias"
    alias.symlink_to(root, target_is_directory=True)
    with pytest.raises(remote.SyncError):
        remote.deploy(alias, A, archive(), shared_directories=mounted_shared)
    assert not (root / ".code-sync").exists()


@pytest.mark.parametrize("change", ["mount", "canonical_target"])
def test_provider_targets_are_revalidated_after_archive_extraction(
    root, mounted_shared, tmp_path, monkeypatch, change
):
    remote.deploy(root, A, archive(), shared_directories=mounted_shared)
    extract = remote._extract
    original = mounted_shared["data"]
    original_contents = snapshot(original)

    def change_after_extraction(*args):
        manifest = extract(*args)
        if change == "mount":
            other = tmp_path / "other-volume"
            other.mkdir()
            (root / "data").unlink()
            (root / "data").symlink_to(other, target_is_directory=True)
        else:
            moved = tmp_path / "moved-volume"
            original.rename(moved)
            original.symlink_to(moved, target_is_directory=True)
        return manifest

    monkeypatch.setattr(remote, "_extract", change_after_extraction)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, B, archive(), shared_directories=mounted_shared)
    assert os.readlink(current(root)) == f"releases/{A}"
    assert not (root / ".code-sync/releases" / B).exists()
    assert snapshot(original) == original_contents


def test_provider_opt_in_does_not_relax_managed_descendant_directories(
    root, mounted_shared, tmp_path
):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "sentinel").write_bytes(b"untouched")
    (root / ".code-sync").symlink_to(outside, target_is_directory=True)
    before = snapshot(outside)
    with pytest.raises(remote.SyncError):
        remote.deploy(root, A, archive(), shared_directories=mounted_shared)
    assert snapshot(outside) == before
