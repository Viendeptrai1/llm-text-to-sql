"""Stdlib-only, one-way committed-source publisher for a Linux SSH host."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tarfile
import tempfile
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from typing import BinaryIO

ROOTS = frozenset(
    {
        "src",
        "scripts",
        "configs",
        "splits",
        "tests",
        "notebooks",
        "EDA",
        "docs",
        "report",
        "demo",
        "modal_apps",
    }
)
ROOT_FILES = frozenset(
    {
        ".gitattributes",
        ".gitignore",
        ".python-version",
        ".env.example",
        "CLAUDE.md",
        "README.md",
        "pyproject.toml",
        "uv.lock",
    }
)
FORBIDDEN_NAMES = frozenset(
    {
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".venv",
        "venv",
        ".git",
        "figures",
        "data",
        "outputs",
        "weights",
        "checkpoints",
        "node_modules",
        ".mypy_cache",
        ".cache",
        "env",
        "envs",
        "id_rsa",
        "id_ed25519",
        "id_dsa",
        "id_ecdsa",
        ".aws",
        ".ssh",
        "credentials",
        "credentials.json",
        "credentials.toml",
        "secrets.json",
        "secrets.toml",
        "service-account.json",
        ".netrc",
        ".pypirc",
    }
)
FORBIDDEN_SUFFIXES = (
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".safetensors",
    ".ckpt",
    ".pt",
    ".pth",
    ".bin",
)


class SyncError(ValueError):
    """A safety check refused publication; existing user assets remain untouched."""


def _commit(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(
        r"(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})", value
    ):
        raise SyncError("Commit must be a full 40- or 64-character hexadecimal SHA")
    return value


def _lstat(path: Path):
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def _directory(path: Path, *, optional: bool = False) -> bool:
    info = _lstat(path)
    if info is None and optional:
        return False
    if info is None or not stat.S_ISDIR(info.st_mode):
        raise SyncError(f"Expected a real, non-symlink directory: {path}")
    return True


def _regular(path: Path):
    info = _lstat(path)
    if info is None or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise SyncError(f"Expected a regular, unlinked managed file: {path}")
    return info


def _read_file(path: Path) -> bytes:
    _regular(path)
    with open(path, "rb") as handle:
        return handle.read()


def _root(
    value: str | Path, *, shared_directories: Mapping[str, Path] | None = None
) -> Path:
    """Recheck exact provider targets without relaxing any managed descendants."""
    path = Path(value)
    if not path.is_absolute() or any(ord(char) < 32 for char in str(path)):
        raise SyncError("Remote root must be an absolute path without control characters")
    _directory(path)
    if path.resolve() != path:
        raise SyncError("Remote root must not contain symlink or relative components")
    if shared_directories is None:
        for name in ("data", "outputs"):
            _directory(path / name)
    else:
        if not isinstance(shared_directories, Mapping) or set(shared_directories) != {
            "data",
            "outputs",
        }:
            raise SyncError("Shared directories must map exactly data and outputs")
        for name, target in shared_directories.items():
            if (
                not isinstance(target, Path)
                or not target.is_absolute()
                or ".." in target.parts
                or any(ord(char) < 32 for char in str(target))
            ):
                raise SyncError("Shared targets must be absolute canonical directory Paths")
            for ancestor in reversed((target, *target.parents)):
                _directory(ancestor)
            try:
                observed = (path / name).resolve(strict=True)
            except (OSError, RuntimeError) as exc:
                raise SyncError(f"Cannot resolve shared mount: {path / name}") from exc
            if observed != target:
                raise SyncError(f"Shared mount differs from its verified target: {path / name}")
    return path


def _quote(value: str) -> str:
    return "'" + value.replace("'", "'\"'\"'") + "'"


def env_contents(root: str | Path) -> str:
    """Return the exact managed shell environment, without reading or writing files."""
    root = Path(root)
    return (
        f"VITS_CODE_ROOT=$(readlink -f {_quote(str(root / '.code-sync/current'))}) || return\n"
        "export VITS_CODE_ROOT\n"
        f"export VITS_DATA_DIR={_quote(str(root / 'data'))}\n"
        'export PYTHONPATH="$VITS_CODE_ROOT/src:$VITS_CODE_ROOT"\n'
        'export VITS_GIT_COMMIT="${VITS_CODE_ROOT##*/}"\n'
        "export VITS_GIT_DIRTY=0\n"
        f"export UV_PROJECT_ENVIRONMENT={_quote(str(root / '.venv'))}\n"
        'cd "$VITS_CODE_ROOT" || return\n'
    )


def _source_path(name: str, *, directory: bool) -> str:
    if not isinstance(name, str):
        raise SyncError("Invalid archive path")
    name = name.rstrip("/") if directory else name
    parts = name.split("/")
    if (
        not name
        or "\\" in name
        or any(ord(char) < 32 for char in name)
        or any(part in ("", ".", "..") for part in parts)
        or PurePosixPath(name).is_absolute()
    ):
        raise SyncError(f"Unsafe source path: {name!r}")
    if parts[0] not in ROOTS:
        if len(parts) != 1 or parts[0] not in ROOT_FILES or directory:
            raise SyncError(f"Source path is outside the export allowlist: {name}")
    elif len(parts) == 1 and not directory:
        raise SyncError(f"Export root must be a directory: {name}")
    for part in parts:
        lower = part.lower()
        if (
            lower in FORBIDDEN_NAMES
            or (lower == ".env" or lower.startswith(".env."))
            and lower != ".env.example"
            or lower.endswith(FORBIDDEN_SUFFIXES)
        ):
            raise SyncError(f"Secret, cache or shared artifact cannot be published: {name}")
    return name


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    _regular(path)
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _links(root: Path) -> dict[str, str]:
    return {name: str(root / name) for name in ("data", "outputs")}


def _load_manifest(path: Path, commit: str, root: Path) -> dict:
    try:
        manifest = json.loads(_read_file(path))
        if (
            not isinstance(manifest, dict)
            or set(manifest) != {"commit", "files", "directories", "links"}
            or manifest["commit"] != commit
            or manifest["links"] != _links(root)
            or not isinstance(manifest["files"], dict)
            or not manifest["files"]
            or not isinstance(manifest["directories"], list)
        ):
            raise SyncError("Invalid release manifest")
        directories = manifest["directories"]
        if directories != sorted(set(directories)):
            raise SyncError("Invalid manifest directories")
        for name in directories:
            _source_path(name, directory=True)
        for name, metadata in manifest["files"].items():
            _source_path(name, directory=False)
            if (
                not isinstance(metadata, dict)
                or set(metadata) != {"sha256", "mode"}
                or not isinstance(metadata["sha256"], str)
                or not re.fullmatch(r"[0-9a-f]{64}", metadata["sha256"])
                or metadata["mode"] not in (0o644, 0o755)
            ):
                raise SyncError("Invalid file metadata in release manifest")
        return manifest
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise SyncError(f"Cannot validate release manifest {path}: {exc}") from exc


def _runtime_cache(parts: tuple[str, ...], *, directory: bool) -> bool:
    if ".pytest_cache" in parts or ".ruff_cache" in parts:
        return True
    if "__pycache__" in parts:
        index = parts.index("__pycache__")
        return (
            index == len(parts) - 1
            if directory
            else (index == len(parts) - 2 and parts[-1].endswith(".pyc"))
        )
    return False


def _walk_error(error: OSError) -> None:
    raise SyncError(f"Cannot inspect release directory: {error}") from error


def _verify_release(release: Path, manifest: dict) -> None:
    _directory(release)
    seen_files = set()
    seen_directories = set()
    seen_links = set()
    for parent, directories, files in os.walk(release, followlinks=False, onerror=_walk_error):
        parent_path = Path(parent)
        for name in directories + files:
            path = parent_path / name
            relative = path.relative_to(release).as_posix()
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode):
                if (
                    relative not in manifest["links"]
                    or os.readlink(path) != manifest["links"][relative]
                ):
                    raise SyncError(f"Unexpected or changed symlink in release: {relative}")
                seen_links.add(relative)
                continue
            if relative in manifest["links"]:
                raise SyncError(f"Shared link was replaced: {relative}")
            is_directory = stat.S_ISDIR(info.st_mode)
            if not is_directory and not stat.S_ISREG(info.st_mode):
                raise SyncError(f"Special file in release: {relative}")
            if _runtime_cache(path.relative_to(release).parts, directory=is_directory):
                if not is_directory and info.st_nlink != 1:
                    raise SyncError(f"Hardlinked runtime cache: {relative}")
                continue
            if is_directory:
                if relative not in manifest["directories"] or stat.S_IMODE(info.st_mode) != 0o755:
                    raise SyncError(f"Unexpected or modified release directory: {relative}")
                seen_directories.add(relative)
            else:
                expected = manifest["files"].get(relative)
                if expected is None or stat.S_IMODE(info.st_mode) != expected["mode"]:
                    raise SyncError(f"Unexpected or modified source file: {relative}")
                if _sha256(path) != expected["sha256"]:
                    raise SyncError(f"Modified source content: {relative}")
                seen_files.add(relative)
    if (
        seen_files != set(manifest["files"])
        or seen_directories != set(manifest["directories"])
        or seen_links != set(manifest["links"])
    ):
        raise SyncError(f"Release has missing files, directories or shared links: {release}")


def _inspect(root: Path) -> tuple[Path, str | None]:
    managed = root / ".code-sync"
    if not _directory(managed, optional=True):
        return managed, None
    for name in ("releases", "manifests"):
        _directory(managed / name, optional=True)
    lock = managed / ".lock"
    if _lstat(lock) is not None and _regular(lock).st_size:
        raise SyncError("Managed publication lock has unexpected contents")
    environment = managed / "env.sh"
    if _lstat(environment) is not None:
        if (
            stat.S_IMODE(_regular(environment).st_mode) != 0o644
            or _read_file(environment) != env_contents(root).encode()
        ):
            raise SyncError("Managed env.sh was modified; refusing to overwrite it")
    current = managed / "current"
    info = _lstat(current)
    if info is None:
        return managed, None
    if not stat.S_ISLNK(info.st_mode):
        raise SyncError("Managed current must be a relative release symlink")
    target = os.readlink(current)
    parts = target.split("/")
    if len(parts) != 2 or parts[0] != "releases":
        raise SyncError("Managed current has an unexpected symlink target")
    commit = _commit(parts[1])
    _directory(managed / "releases")
    _directory(managed / "manifests")
    manifest = _load_manifest(managed / "manifests" / f"{commit}.json", commit, root)
    _verify_release(managed / "releases" / commit, manifest)
    return managed, commit


def status(root: str | Path) -> dict:
    """Inspect without creating files; unsafe or dirty managed state raises SyncError."""
    root = _root(root)
    _, current = _inspect(root)
    return {
        "status": "ready" if current else "not_initialized",
        "current_commit": current,
        "dirty": False,
        "root": str(root),
    }


def _extract(archive: BinaryIO, stage: Path, root: Path, commit: str) -> dict:
    files = {}
    directories = set()
    explicit = set()
    try:
        with tarfile.open(fileobj=archive, mode="r|") as bundle:
            for member in bundle:
                if not member.isdir() and not member.isreg():
                    raise SyncError(f"Archive contains a link or special file: {member.name!r}")
                name = _source_path(member.name, directory=member.isdir())
                if name in explicit:
                    raise SyncError(f"Duplicate archive member: {name}")
                explicit.add(name)
                destination = stage / name
                parents = list(PurePosixPath(name).parents)[:-1]
                for parent in reversed(parents):
                    parent_name = str(parent)
                    if parent_name in files:
                        raise SyncError(f"Archive file is also a directory: {parent_name}")
                    (stage / parent_name).mkdir(mode=0o755, exist_ok=True)
                    os.chmod(stage / parent_name, 0o755)
                    directories.add(parent_name)
                if member.isdir():
                    if name in files:
                        raise SyncError(f"Archive file is also a directory: {name}")
                    destination.mkdir(mode=0o755, exist_ok=True)
                    os.chmod(destination, 0o755)
                    directories.add(name)
                    continue
                if name in directories:
                    raise SyncError(f"Archive directory is also a file: {name}")
                source = bundle.extractfile(member)
                if source is None:
                    raise SyncError(f"Cannot read archive member: {name}")
                digest = hashlib.sha256()
                size = 0
                with source, open(destination, "xb") as output:
                    while block := source.read(1024 * 1024):
                        output.write(block)
                        digest.update(block)
                        size += len(block)
                if size != member.size:
                    raise SyncError(f"Truncated archive member: {name}")
                mode = 0o755 if member.mode & 0o111 else 0o644
                os.chmod(destination, mode)
                files[name] = {"sha256": digest.hexdigest(), "mode": mode}
    except (tarfile.TarError, OSError, EOFError) as exc:
        raise SyncError(f"Invalid source archive: {exc}") from exc
    if not files:
        raise SyncError("Source archive must contain at least one regular file")
    for name, target in _links(root).items():
        (stage / name).symlink_to(target, target_is_directory=True)
    return {
        "commit": commit,
        "files": files,
        "directories": sorted(directories),
        "links": _links(root),
    }


def _publish_file(path: Path, content: bytes, mode: int) -> None:
    """Atomically create a file without replacing an existing directory entry."""
    descriptor, temporary = tempfile.mkstemp(prefix=".pending-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(content)
            output.flush()
            os.fchmod(output.fileno(), mode)
        os.link(temporary, path)
    finally:
        os.unlink(temporary)


@contextlib.contextmanager
def _publication_lock(managed: Path):
    # Import only on the server runtime path so Windows can import the helper.
    import fcntl

    descriptor = os.open(managed / ".lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size:
            raise SyncError("Unsafe managed publication lock")
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise SyncError("Another code publication is in progress") from exc
        yield
    finally:
        os.close(descriptor)


def deploy(
    root: str | Path,
    commit: str,
    archive: BinaryIO,
    *,
    shared_directories: Mapping[str, Path] | None = None,
) -> dict:
    """Validate and publish one archive without touching shared assets.

    Providers may opt in with captured canonical mount targets. Both root checks
    revalidate them; release links still point to the logical root/data and root/outputs.
    """
    if not sys.platform.startswith("linux"):
        raise SyncError("Remote deployment requires Linux")
    commit = _commit(commit)
    root = _root(root, shared_directories=shared_directories)
    managed, _ = _inspect(root)
    if _lstat(managed) is None:
        managed.mkdir(mode=0o755)
    with _publication_lock(managed):
        managed, current = _inspect(root)
        for name in ("releases", "manifests"):
            if not _directory(managed / name, optional=True):
                (managed / name).mkdir(mode=0o755)
        release = managed / "releases" / commit
        manifest_path = managed / "manifests" / f"{commit}.json"
        existing = None
        if _lstat(release) is not None:
            existing = _load_manifest(manifest_path, commit, root)
            _verify_release(release, existing)
        elif _lstat(manifest_path) is not None:
            raise SyncError("Target manifest exists without a release; refusing to overwrite it")
        stage = Path(tempfile.mkdtemp(prefix=".staging-", dir=managed / "releases"))
        try:
            source = stage / "source"
            source.mkdir(mode=0o755)
            os.chmod(source, 0o755)
            manifest = _extract(archive, source, root, commit)
            _root(root, shared_directories=shared_directories)
            _, observed_current = _inspect(root)
            if observed_current != current:
                raise SyncError("Active release changed during archive validation")
            if existing is not None:
                _verify_release(release, existing)
            if existing is not None:
                if manifest != existing:
                    raise SyncError("Archive differs from the immutable existing commit release")
            else:
                # Publication is serialized by flock; no existing target is replaced.
                os.rename(source, release)
                _publish_file(
                    manifest_path,
                    (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode(),
                    0o644,
                )
            environment = managed / "env.sh"
            if _lstat(environment) is None:
                _publish_file(environment, env_contents(root).encode(), 0o644)
            if current != commit:
                # This temporary link lives only in our uniquely owned staging directory.
                temporary_link = stage / "current"
                temporary_link.symlink_to(f"releases/{commit}")
                os.replace(temporary_link, managed / "current")
            return {
                "status": "unchanged" if current == commit else "deployed",
                "commit": commit,
                "release": str(release),
                "root": str(root),
            }
        finally:
            if stage.exists():
                shutil.rmtree(stage)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    try:
        if len(argv) == 2 and argv[0] == "status":
            result = status(argv[1])
        elif len(argv) == 3 and argv[0] == "deploy":
            result = deploy(argv[1], argv[2], sys.stdin.buffer)
        else:
            raise SyncError("Usage: sync_remote.py status ROOT | deploy ROOT COMMIT")
        print(json.dumps(result, sort_keys=True))
        return 0
    except (SyncError, OSError) as exc:
        print(
            json.dumps(
                {
                    "status": "refused",
                    "root": argv[1] if len(argv) > 1 else None,
                    "reason": str(exc),
                },
                sort_keys=True,
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
