"""Committed-only publishing tests; all repositories and SSH transports are isolated."""

import base64
import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import tarfile
from pathlib import Path
from types import SimpleNamespace

import pytest

SPEC = importlib.util.spec_from_file_location(
    "sync_code", Path(__file__).resolve().parents[1] / "scripts" / "sync_code.py"
)
sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync)


def git(repo, *args, input=None):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        input=input,
        check=True,
        capture_output=True,
    ).stdout


def commit(repo):
    git(repo, "add", "--all")
    git(
        repo,
        "-c",
        "user.name=Sync Test",
        "-c",
        "user.email=sync@example.invalid",
        "commit",
        "-m",
        "fixture",
    )
    return git(repo, "rev-parse", "HEAD").decode().strip()


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init")
    git(tmp_path, "config", "core.autocrlf", "false")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("print('committed')\n", encoding="utf-8")
    commit(tmp_path)
    return tmp_path


def test_snapshot_uses_commit_and_excludes_shared_assets(repo):
    for name in ("data/db.sqlite", "outputs/result.json", ".env", "third_party/key.pem"):
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("never export", encoding="utf-8")
    expected = commit(repo)
    committed_source = git(repo, "show", f"{expected}:src/app.py")
    (repo / "src" / "app.py").write_text("uncommitted edit", encoding="utf-8")
    with sync.snapshot(repo, require_clean=False) as (revision, stream):
        assert revision == expected
        with tarfile.open(fileobj=stream, mode="r:") as archive:
            assert archive.getnames() == ["src", "src/app.py"]
            assert archive.extractfile("src/app.py").read() == committed_source
    assert (repo / "src" / "app.py").read_text() == "uncommitted edit"
    assert sync.head_commit(repo) == expected


@pytest.mark.parametrize("name", ["src/app.py", "untracked.txt"])
def test_dirty_push_refuses_before_transport_or_configuration(repo, monkeypatch, name):
    (repo / name).write_text("local change", encoding="utf-8")
    before = git(repo, "status", "--porcelain=v1", "--untracked-files=all")
    revision = sync.head_commit(repo)

    def forbidden(*args, **kwargs):
        pytest.fail("Dirty push must not read credentials or open SSH")

    monkeypatch.setattr(sync, "remote_call", forbidden)
    monkeypatch.setattr(sync, "load_settings", forbidden)
    with pytest.raises(sync.SyncError, match="local tracked or untracked"):
        sync.run("push", repo, repo / "missing-config", repo / "missing-env")
    assert git(repo, "status", "--porcelain=v1", "--untracked-files=all") == before
    assert sync.head_commit(repo) == revision


@pytest.mark.parametrize(
    "name",
    [
        "configs/.env",
        "scripts/.env.production",
        "src/private.pem",
        "src/id_ed25519",
        "docs/figures/plot.png",
        "src/__pycache__/app.pyc",
        "configs/model.safetensors",
        "scripts/model.bin",
        "tests/data/password.txt",
        "src/.venv/activate",
        "configs/credentials.json",
        "configs/.aws/credentials",
        "configs/secrets.toml",
    ],
)
def test_unsafe_tracked_exports_are_rejected(repo, name):
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("unsafe", encoding="utf-8")
    commit(repo)
    with pytest.raises(sync.SyncError, match="Refusing secret, cache, or generated artifact"):
        with sync.snapshot(repo):
            pytest.fail("Unsafe export was accepted")


def test_tracked_symlink_is_rejected_without_following_it(repo):
    blob = git(repo, "hash-object", "-w", "--stdin", input=b"../../outside-secret").decode().strip()
    git(repo, "update-index", "--add", "--cacheinfo", f"120000,{blob},src/link")
    git(
        repo,
        "-c",
        "user.name=Sync Test",
        "-c",
        "user.email=sync@example.invalid",
        "commit",
        "-m",
        "symlink",
    )
    with pytest.raises(sync.SyncError, match="non-regular Git entry"):
        with sync.snapshot(repo, require_clean=False):
            pytest.fail("Tracked symlink was accepted")


def test_concurrent_workspace_change_refuses_snapshot(repo, monkeypatch):
    original = sync.validate_archive

    def change_after_archive(stream):
        original(stream)
        (repo / "src" / "app.py").write_text("edited during packaging", encoding="utf-8")

    monkeypatch.setattr(sync, "validate_archive", change_after_archive)
    with pytest.raises(sync.SyncError, match="changed while preparing"):
        with sync.snapshot(repo):
            pytest.fail("Concurrent edit was accepted")


@pytest.mark.parametrize(
    "name,kind",
    [
        ("../outside", tarfile.REGTYPE),
        ("src/../../outside", tarfile.REGTYPE),
        ("src/link", tarfile.SYMTYPE),
        ("src/link", tarfile.LNKTYPE),
        ("src/fifo", tarfile.FIFOTYPE),
        ("src/.env", tarfile.REGTYPE),
    ],
)
def test_archive_validation_rejects_unsafe_entries(name, kind):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w") as archive:
        member = tarfile.TarInfo(name)
        member.type = kind
        archive.addfile(member)
    with pytest.raises(sync.SyncError):
        sync.validate_archive(stream)


@pytest.fixture
def fake_ssh(monkeypatch):
    key_bytes = b"fixture host key"
    settings = {
        "root": "/srv/project",
        "hostname": "host.invalid",
        "username": "user",
        "port": 2222,
        "password": "do-not-print-this",
        "pin": "SHA256:"
        + base64.b64encode(hashlib.sha256(key_bytes).digest()).decode().rstrip("="),
    }
    state = SimpleNamespace(
        sent=bytearray(),
        eof=False,
        closed=False,
        connected=False,
        exit_code=0,
        send_error=False,
        output=json.dumps(
            {
                "status": "ready",
                "current_commit": "a" * 40,
                "dirty": False,
                "root": settings["root"],
            }
        ).encode(),
        error=b"",
        client_closed=False,
        streams=[],
    )

    class Channel:
        def sendall(self, data):
            if state.send_error:
                raise OSError("do-not-print-this")
            state.sent.extend(data)

        def shutdown_write(self):
            state.eof = True

        def recv_exit_status(self):
            assert state.eof
            return state.exit_code

        def close(self):
            state.closed = True

    channel = Channel()

    class Stream(io.BytesIO):
        def __init__(self, data):
            super().__init__(data)
            self.channel = channel
            state.streams.append(self)

    class Client:
        def set_missing_host_key_policy(self, policy):
            self.policy = policy

        def connect(self, **kwargs):
            self.policy.missing_host_key(
                self, "host.invalid", SimpleNamespace(asbytes=lambda: key_bytes)
            )
            state.connected = True

        def exec_command(self, command, **kwargs):
            assert "python3 -c " in command
            return Stream(b""), Stream(state.output), Stream(state.error)

        def close(self):
            state.client_closed = True

    monkeypatch.setitem(
        sys.modules,
        "paramiko",
        SimpleNamespace(
            MissingHostKeyPolicy=object,
            SSHClient=Client,
        ),
    )
    return settings, state


@pytest.mark.parametrize("failure", ["json", "exit", "stderr", "send"])
def test_transport_failures_are_clean_and_close_resources(fake_ssh, failure):
    settings, state = fake_ssh
    if failure == "json":
        state.output = b"not JSON do-not-print-this"
    elif failure == "exit":
        state.exit_code = 1
        state.error = b"do-not-print-this"
    elif failure == "stderr":
        state.error = b"do-not-print-this"
    else:
        state.send_error = True
    with pytest.raises(sync.SyncError) as error:
        sync.remote_call(settings, "status", archive=io.BytesIO(b"test"))
    assert "do-not-print-this" not in str(error.value)
    assert state.closed and state.client_closed
    assert all(stream.closed for stream in state.streams)


def test_structured_remote_refusal_never_exposes_password(fake_ssh):
    settings, state = fake_ssh
    state.exit_code = 1
    state.output = json.dumps(
        {
            "status": "refused",
            "root": settings["root"],
            "reason": "Modified source at " + settings["password"],
        }
    ).encode()
    with pytest.raises(sync.SyncError) as error:
        sync.remote_call(settings, "status")
    assert settings["password"] not in str(error.value)


def test_pinned_host_key_mismatch_refuses_authentication(fake_ssh):
    settings, state = fake_ssh
    settings["pin"] = "SHA256:" + "A" * 43
    with pytest.raises(sync.SyncError, match="host key does not match"):
        sync.remote_call(settings, "status")
    assert not state.connected
    assert not state.streams
    assert state.client_closed


def test_check_reports_dirty_and_uninitialized_without_deploy(repo, monkeypatch):
    (repo / "untracked.txt").write_text("dirty", encoding="utf-8")
    calls = []
    monkeypatch.setattr(sync, "load_settings", lambda *args: {})

    def remote(settings, action):
        calls.append(action)
        return {
            "status": "not_initialized",
            "current_commit": None,
            "dirty": False,
            "root": "/srv/project",
        }

    monkeypatch.setattr(sync, "remote_call", remote)
    result, code = sync.run("check", repo, repo / "config", repo / ".env")
    assert code == 1
    assert result["local_dirty"] is True
    assert calls == ["status"]


@pytest.mark.parametrize("matching", [True, False])
def test_check_distinguishes_matching_release_from_stale_commit(repo, monkeypatch, matching):
    local = sync.head_commit(repo)
    monkeypatch.setattr(sync, "load_settings", lambda *args: {})
    monkeypatch.setattr(
        sync,
        "remote_call",
        lambda *args: {
            "status": "ready",
            "current_commit": local if matching else "0" * 40,
            "dirty": False,
            "root": "/srv/project",
        },
    )
    result, code = sync.run("check", repo, repo / "config", repo / ".env")
    assert result["in_sync"] is matching
    assert code == (0 if matching else 1)


def test_file_cannot_replace_allowlisted_root_directory(repo):
    (repo / "scripts").write_text("not a directory", encoding="utf-8")
    commit(repo)
    with pytest.raises(sync.SyncError, match="root must be a directory"):
        with sync.snapshot(repo):
            pytest.fail("Regular file was accepted as an export root")
