"""Publish committed source to a pinned SSH host without changing either checkout."""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import re
import shlex
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

from dotenv import dotenv_values

ROOTS = (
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
)
ROOT_FILES = (
    ".gitattributes",
    ".gitignore",
    ".python-version",
    ".env.example",
    "CLAUDE.md",
    "README.md",
    "pyproject.toml",
    "uv.lock",
)
BLOCKED_NAMES = {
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
BLOCKED_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".safetensors", ".ckpt", ".pt", ".pth", ".bin"}
COMMIT_RE = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")


class SyncError(Exception):
    """A synchronization safety check or transport operation failed."""


def git(repo: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", "--no-optional-locks", "-C", str(repo), *args],
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise SyncError("Git could not inspect the repository or create the archive.")
    return result.stdout


def head_commit(repo: Path) -> str:
    commit = git(repo, "rev-parse", "--verify", "HEAD^{commit}").decode("ascii").strip()
    if not COMMIT_RE.fullmatch(commit):
        raise SyncError("HEAD is not a full Git commit ID.")
    return commit


def is_dirty(repo: Path) -> bool:
    return bool(
        git(repo, "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none")
    )


def validate_path(name: str) -> None:
    path = PurePosixPath(name)
    parts = path.parts
    if (
        not parts
        or path.is_absolute()
        or "\\" in name
        or "\x00" in name
        or any(part in {"", ".", ".."} for part in name.split("/"))
        or not (parts[0] in ROOTS or (len(parts) == 1 and name in ROOT_FILES))
    ):
        raise SyncError(f"Unsafe export path: {name!r}")
    for part in parts:
        lower = part.lower()
        if (
            lower in BLOCKED_NAMES
            or (lower == ".env" or lower.startswith(".env."))
            and lower != ".env.example"
            or lower in {"id_rsa", "id_ed25519", "id_dsa", "id_ecdsa"}
            or PurePosixPath(lower).suffix in BLOCKED_SUFFIXES
        ):
            raise SyncError(f"Refusing secret, cache, or generated artifact: {name!r}")


def export_paths(repo: Path, commit: str) -> list[str]:
    entries = git(repo, "ls-tree", "-r", "-z", commit).split(b"\0")
    selected = set()
    for entry in entries:
        if not entry:
            continue
        metadata, raw_name = entry.split(b"\t", 1)
        name = raw_name.decode("utf-8", errors="surrogateescape")
        top = name.split("/", 1)[0]
        if top not in ROOTS and name not in ROOT_FILES:
            continue
        validate_path(name)
        if name in ROOTS:
            raise SyncError(f"Export root must be a directory: {name!r}")
        mode, kind, _ = metadata.split(b" ")
        if mode not in {b"100644", b"100755"} or kind != b"blob":
            raise SyncError(f"Refusing non-regular Git entry: {name!r}")
        selected.add(top)
    if not selected:
        raise SyncError("The commit contains no publishable source files.")
    return sorted(selected)


def validate_archive(stream) -> None:
    stream.seek(0)
    seen = set()
    count = 0
    with tarfile.open(fileobj=stream, mode="r:") as archive:
        for member in archive:
            name = member.name.rstrip("/") if member.isdir() else member.name
            validate_path(name)
            if (name in ROOTS and not member.isdir()) or (
                name in ROOT_FILES and not member.isfile()
            ):
                raise SyncError(f"Invalid archive root entry type: {name!r}")
            if name in seen or not (member.isdir() or member.isfile()):
                raise SyncError(f"Refusing duplicate or non-regular archive entry: {name!r}")
            seen.add(name)
            count += member.isfile()
    if not count:
        raise SyncError("The source archive is empty.")
    stream.seek(0)


@contextmanager
def snapshot(repo: Path, *, require_clean: bool = True):
    """Yield (full commit ID, binary tar stream), using Git objects only."""
    if require_clean and is_dirty(repo):
        raise SyncError(
            "Push refused: local tracked or untracked files are dirty; commit intentionally first."
        )
    commit = head_commit(repo)
    paths = export_paths(repo, commit)
    with tempfile.TemporaryFile(mode="w+b") as stream:
        result = subprocess.run(
            [
                "git",
                "--no-optional-locks",
                "-c",
                "core.autocrlf=false",
                "-c",
                "core.eol=lf",
                "-C",
                str(repo),
                "archive",
                "--format=tar",
                commit,
                "--",
                *paths,
            ],
            stdout=stream,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode:
            raise SyncError("Git could not create the committed source archive.")
        validate_archive(stream)
        if require_clean and (is_dirty(repo) or head_commit(repo) != commit):
            raise SyncError(
                "Push refused: the local workspace changed while preparing the archive."
            )
        yield commit, stream


def load_settings(repo: Path, config: Path, env_file: Path) -> dict:
    try:
        settings = json.loads(config.read_text(encoding="utf-8"))
        values = dotenv_values(env_file)
    except (OSError, ValueError) as exc:
        raise SyncError("Could not read sync configuration or environment file.") from exc
    if not isinstance(settings, dict):
        raise SyncError("Sync configuration must be a JSON object.")
    root = settings.get("remote_root")
    pin = settings.get("host_key_sha256")
    if not isinstance(root, str) or not root.startswith("/") or "\x00" in root:
        raise SyncError("remote_root must be an absolute remote path.")
    if not isinstance(pin, str) or not re.fullmatch(r"SHA256:[A-Za-z0-9+/]{43}", pin):
        raise SyncError("host_key_sha256 must be a SHA256 OpenSSH fingerprint.")
    try:
        command = shlex.split(values.get("ACCOUNT_CLOUD") or "")
    except ValueError as exc:
        raise SyncError("Invalid ACCOUNT_CLOUD SSH command.") from exc
    if not command or command.pop(0) != "ssh":
        raise SyncError("ACCOUNT_CLOUD must contain 'ssh user@host [-p PORT]'.")
    port = 22
    target = None
    while command:
        value = command.pop(0)
        if value == "-p" and command:
            try:
                port = int(command.pop(0))
            except ValueError as exc:
                raise SyncError("Invalid SSH port.") from exc
        elif not value.startswith("-") and target is None:
            target = value
        else:
            raise SyncError("Unsupported ACCOUNT_CLOUD SSH arguments.")
    if not target or "@" not in target or not 1 <= port <= 65535:
        raise SyncError("ACCOUNT_CLOUD requires user@host and a valid port.")
    username, host = target.rsplit("@", 1)
    if not username or not host:
        raise SyncError("ACCOUNT_CLOUD requires a nonempty username and host.")
    return {
        "root": root,
        "pin": pin,
        "username": username,
        "hostname": host,
        "port": port,
        "password": values.get("PASS") or None,
    }


def remote_call(settings: dict, action: str, commit: str | None = None, archive=None) -> dict:
    try:
        import paramiko
    except ImportError as exc:
        raise SyncError(
            "SSH support is missing; install the project's sync dependency group."
        ) from exc

    class PinnedHostKey(paramiko.MissingHostKeyPolicy):
        def missing_host_key(self, client, hostname, key):
            fingerprint = "SHA256:" + base64.b64encode(
                hashlib.sha256(key.asbytes()).digest()
            ).decode().rstrip("=")
            if not hmac.compare_digest(fingerprint, settings["pin"]):
                raise SyncError("SSH host key does not match the configured SHA256 pin.")

    try:
        source = Path(__file__).with_name("sync_remote.py").read_text(encoding="utf-8")
    except OSError as exc:
        raise SyncError("The companion scripts/sync_remote.py is missing or unreadable.") from exc
    args = ["python3", "-c", source, action, settings["root"]]
    if commit is not None:
        args.append(commit)
    client = paramiko.SSHClient()
    streams = []
    channel = None
    try:
        client.set_missing_host_key_policy(PinnedHostKey())
        client.connect(
            hostname=settings["hostname"],
            port=settings["port"],
            username=settings["username"],
            password=settings["password"],
            allow_agent=True,
            look_for_keys=True,
            timeout=30,
            auth_timeout=30,
            banner_timeout=30,
        )
        stdin, stdout, stderr = client.exec_command(shlex.join(args), timeout=300)
        streams = [stdin, stdout, stderr]
        channel = stdin.channel
        with ThreadPoolExecutor(max_workers=2) as pool:
            output = pool.submit(stdout.read)
            errors = pool.submit(stderr.read)
            try:
                if archive is not None:
                    archive.seek(0)
                    while chunk := archive.read(1024 * 1024):
                        channel.sendall(chunk)
                channel.shutdown_write()
            except Exception:
                channel.close()
                raise
            raw_output = output.result()
            raw_errors = errors.result()
            exit_code = channel.recv_exit_status()
        if exit_code:
            try:
                refusal = json.loads(raw_output)
            except (ValueError, UnicodeError):
                refusal = None
            if (
                isinstance(refusal, dict)
                and refusal.get("status") == "refused"
                and refusal.get("root") == settings["root"]
                and isinstance(refusal.get("reason"), str)
            ):
                reason = refusal["reason"][:4096]
                if settings["password"]:
                    reason = reason.replace(settings["password"], "[REDACTED]")
                raise SyncError(f"Remote {action} refused: {reason}")
            raise SyncError(
                f"Remote {action} failed (exit {exit_code}); no deployment was confirmed."
            )
        if raw_errors.strip():
            raise SyncError(
                f"Remote {action} wrote unexpected stderr; no deployment was confirmed."
            )
        try:
            result = json.loads(raw_output)
        except (ValueError, UnicodeError) as exc:
            raise SyncError("Remote returned invalid JSON; no deployment was confirmed.") from exc
        if not isinstance(result, dict) or result.get("root") != settings["root"]:
            raise SyncError("Remote returned an invalid synchronization response.")
        if action == "status":
            current = result.get("current_commit")
            if (
                result.get("status") not in {"ready", "not_initialized"}
                or not isinstance(result.get("dirty"), bool)
                or (
                    current is not None
                    and (not isinstance(current, str) or not COMMIT_RE.fullmatch(current))
                )
                or (result["status"] == "ready" and current is None)
                or (result["status"] == "not_initialized" and current is not None)
            ):
                raise SyncError("Remote returned an invalid status response.")
        elif (
            result.get("status") not in {"deployed", "unchanged"}
            or result.get("commit") != commit
            or result.get("release")
            != f"{settings['root'].rstrip('/')}/.code-sync/releases/{commit}"
        ):
            raise SyncError("Remote returned an invalid deployment response.")
        return result
    except SyncError:
        raise
    except Exception as exc:
        raise SyncError(
            "SSH transport failed; no deployment was confirmed. "
            "Check credentials, connection, and host pin."
        ) from exc
    finally:
        for resource in [*streams, channel, client]:
            if resource is not None:
                try:
                    resource.close()
                except Exception:
                    pass


def run(command: str, repo: Path, config: Path, env_file: Path) -> tuple[dict, int]:
    if command == "push":
        with snapshot(repo) as (commit, archive):
            settings = load_settings(repo, config, env_file)
            state = remote_call(settings, "status")
            if state["dirty"]:
                raise SyncError("Push refused: remote active source was modified.")
            if is_dirty(repo) or head_commit(repo) != commit:
                raise SyncError("Push refused: the local workspace changed before upload.")
            return remote_call(settings, "deploy", commit, archive), 0
    blockers = []
    commit = head_commit(repo)
    dirty = is_dirty(repo)
    if dirty:
        blockers.append("Local tracked or untracked files are dirty.")
    try:
        with snapshot(repo, require_clean=False):
            pass
    except SyncError as exc:
        blockers.append(str(exc))
    settings = load_settings(repo, config, env_file)
    state = remote_call(settings, "status")
    if state["dirty"]:
        blockers.append("Remote active source was modified.")
    if state["status"] == "not_initialized":
        blockers.append(
            "Remote code synchronization is not initialized; the first push creates it."
        )
    elif state["current_commit"] != commit:
        blockers.append("Remote is on a different commit; push to publish local HEAD.")
    state.update(
        local_commit=commit,
        local_dirty=dirty,
        in_sync=not dirty and not state["dirty"] and state["current_commit"] == commit,
        blockers=blockers,
    )
    return state, int(bool(blockers))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "push"))
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument(
        "--config", type=Path, required=True, help="External SSH sync settings JSON"
    )
    parser.add_argument("--env-file", type=Path)
    args = parser.parse_args(argv)
    repo = args.repo.resolve()
    try:
        result, code = run(
            args.command,
            repo,
            args.config,
            args.env_file or repo / ".env",
        )
    except (SyncError, OSError, tarfile.TarError) as exc:
        print(f"Sync refused: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=True, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
