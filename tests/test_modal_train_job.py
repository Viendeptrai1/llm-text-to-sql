"""Refuse mismatched source/data/preflight before a billable GPU dispatch."""

import copy
import hashlib
import io
import json
import shutil
import tarfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.modal_train_job import _canonical, validate_request, verify_preflight_receipt


def test_deploy_uses_archive_bytes_instead_of_crlf_checkout(tmp_path, monkeypatch):
    import scripts.modal_train_job as job

    helper = tmp_path / "scripts/sync_code.py"
    helper.parent.mkdir()
    shutil.copyfile(job.ROOT / "scripts/sync_code.py", helper)
    settings = job._settings()
    contents = {
        "pyproject.toml": b"project = 'fixture'\n",
        "uv.lock": b"locked = true\n",
        "notebooks/sft/configs/modal_training_runtime.json": json.dumps(settings).encode(),
        "src/vitext2sql/modal_training.py": b"worker = True\n",
        "notebooks/sft/modal_apps/train_sft.py": b"app = True\n",
    }
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for name, data in contents.items():
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            archive.addfile(entry, io.BytesIO(data))
    checkout_lock = tmp_path / "uv.lock"
    checkout_lock.write_bytes(b"locked = true\r\n")
    observed = []

    def deploy(arguments, *, cwd, env, check):
        cwd = Path(cwd)
        assert cwd != tmp_path
        assert (cwd / "uv.lock").read_bytes() == b"locked = true\n"
        assert str(cwd / "notebooks/sft/modal_apps/train_sft.py") in arguments
        expected = json.loads(env["VITS_MODAL_DEPLOY_INPUTS"])
        assert expected["uv.lock"] == hashlib.sha256(contents["uv.lock"]).hexdigest()
        assert env["VITS_SFT_MODEL"] == "gemma-4-e4b"
        observed.append(cwd)

    monkeypatch.setattr(job, "_client", lambda value: None)
    monkeypatch.setattr(job.subprocess, "run", deploy)
    result = job.deploy(
        settings,
        {"source_tar": buffer.getvalue(), "commit": "a" * 40},
        root=tmp_path,
        model="gemma-4-e4b",
    )
    assert result["app"] == "vits-sft-vi-gemma"
    assert len(observed) == 1 and not observed[0].exists()
    assert checkout_lock.read_bytes() == b"locked = true\r\n"


@pytest.fixture
def completed_receipt():
    expected = {
        "commit": "a" * 40,
        "source_sha256": "b" * 64,
        "dataset_manifest_sha256": "c" * 64,
        "recipe_sha256": "d" * 64,
        "models_sha256": "e" * 64,
        "lock_sha256": "f" * 64,
        "pyproject_sha256": "1" * 64,
        "source_root": "/opt/vits/.code-sync/releases/" + "a" * 40,
    }
    run = {
        "config": {
            "sources": {
                "config_sha256": expected["recipe_sha256"],
                "models_sha256": expected["models_sha256"],
                "lock_sha256": expected["lock_sha256"],
            }
        },
        "code": {"dirty": False, "git_commit": expected["commit"]},
        "data": {
            "manifest_sha256": expected["dataset_manifest_sha256"],
            "sqlite_verification": {"status": "verified"},
        },
        "mode": "prepared",
    }
    run["fingerprint"] = _canonical(run)
    blob = json.dumps(run).encode()
    receipt = {
        "version": 2,
        "status": "completed",
        "binding": copy.deepcopy(expected),
        "audited_run": (
            f"modal-preflight/{expected['commit']}/"
            f"{expected['dataset_manifest_sha256']}/audits/"
            "20261124T000000000000Z-" + "a" * 32
        ),
        "audited_run_sha256": hashlib.sha256(blob).hexdigest(),
        "fingerprint": run["fingerprint"],
    }
    return expected, run, blob, receipt


@pytest.mark.parametrize(
    "field",
    [
        "commit",
        "source_sha256",
        "dataset_manifest_sha256",
        "recipe_sha256",
        "lock_sha256",
        "pyproject_sha256",
    ],
)
def test_foreign_receipt_cannot_authorize_gpu_for_new_source_or_data(completed_receipt, field):
    expected, _, blob, receipt = completed_receipt
    receipt["binding"][field] = "wrong"
    with pytest.raises(ValueError, match="different"):
        verify_preflight_receipt(receipt, blob, expected)


@pytest.mark.parametrize("mutation", ["dirty", "inspection", "unverified_sqlite", "wrong_dataset"])
def test_rehashed_non_strict_audit_is_still_rejected(completed_receipt, mutation):
    expected, run, _, receipt = completed_receipt
    if mutation == "dirty":
        run["code"]["dirty"] = True
    elif mutation == "inspection":
        run["mode"] = "inspection"
    elif mutation == "unverified_sqlite":
        run["data"]["sqlite_verification"]["status"] = "not_requested"
    else:
        run["data"]["manifest_sha256"] = "0" * 64
    run["fingerprint"] = _canonical({key: run[key] for key in ("config", "data", "code", "mode")})
    blob = json.dumps(run).encode()
    receipt["audited_run_sha256"] = hashlib.sha256(blob).hexdigest()
    receipt["fingerprint"] = run["fingerprint"]
    with pytest.raises(ValueError, match="strict"):
        verify_preflight_receipt(receipt, blob, expected)


def test_tampered_audited_run_is_rejected_before_its_json_is_used(completed_receipt):
    expected, _, blob, receipt = completed_receipt
    verify_preflight_receipt(receipt, blob, expected)
    with pytest.raises(ValueError, match="bytes changed"):
        verify_preflight_receipt(receipt, blob + b" ", expected)


@pytest.mark.parametrize(
    "mutation",
    [
        "v1",
        "absolute",
        "physical",
        "traversal",
        "dot",
        "extra",
        "wrong_commit",
        "wrong_snapshot",
        "backslash",
        "malformed_id",
        "missing",
    ],
)
def test_invalid_receipt_cannot_read_audit_or_allocate_gpu(
    completed_receipt, monkeypatch, mutation
):
    from scripts import modal_train_job as job

    expected, _, blob, receipt = completed_receipt
    audited = receipt["audited_run"]
    invalid_paths = {
        "absolute": "/" + audited,
        "physical": "/__modal/volumes/vo-output/" + audited,
        "traversal": audited + "/../../receipt.json",
        "dot": "./" + audited,
        "extra": audited + "/extra",
        "wrong_commit": audited.replace(expected["commit"], "0" * 40),
        "wrong_snapshot": audited.replace(expected["dataset_manifest_sha256"], "0" * 64),
        "backslash": audited.replace("/", "\\"),
        "malformed_id": audited.rsplit("/", 1)[0] + "/bad-run",
    }
    if mutation == "v1":
        receipt["version"] = 1
    elif mutation == "missing":
        receipt.pop("audited_run")
    else:
        receipt["audited_run"] = invalid_paths[mutation]
    with pytest.raises(ValueError):
        verify_preflight_receipt(receipt, blob, expected)
    reads, spawns, settings = _mock_dispatch(monkeypatch, expected, blob, receipt)
    with pytest.raises(ValueError):
        job.dispatch(
            settings,
            {"commit": expected["commit"]},
            "smoke",
            expected["dataset_manifest_sha256"],
        )
    assert reads == [
        f"/modal-preflight/{expected['commit']}/{expected['dataset_manifest_sha256']}/receipt.json"
    ]
    assert spawns == []


def _mock_dispatch(monkeypatch, expected, blob, receipt):
    from scripts import modal_train_job as job

    reads = []
    spawns = []
    receipt_path = (
        f"/modal-preflight/{expected['commit']}/{expected['dataset_manifest_sha256']}/receipt.json"
    )

    def read_file(path):
        reads.append(path)
        if path == receipt_path:
            return [json.dumps(receipt).encode()]
        assert path == "/" + receipt["audited_run"] + "/run.json"
        return [blob]

    def from_volume(name, *, environment_name):
        assert (name, environment_name) == ("authenticated-outputs", "experiment")
        return SimpleNamespace(read_file=read_file)

    def spawn(**arguments):
        spawns.append(arguments)
        return SimpleNamespace(object_id="call-test")

    modal = SimpleNamespace(
        Volume=SimpleNamespace(from_name=from_volume),
        Function=SimpleNamespace(from_name=lambda *args, **kwargs: SimpleNamespace(spawn=spawn)),
    )
    monkeypatch.setattr(job, "_client", lambda settings: modal)
    monkeypatch.setattr(job, "_expected_binding", lambda payload, snapshot, model: expected)
    settings = {
        "volumes": {"outputs": "authenticated-outputs"},
        "environment": "experiment",
        "app": "training",
        "gpu": "A100-80GB",
    }
    return reads, spawns, settings


@pytest.mark.parametrize("snapshot", [None, "short", "../escape", "a" * 63, "G" * 64])
def test_dispatch_requires_full_safe_dataset_digest(snapshot):
    with pytest.raises(ValueError, match="snapshot"):
        validate_request("smoke", snapshot)


@pytest.mark.parametrize(
    "action,run,step,smoke",
    [
        ("smoke", "bad-run", 10, False),
        ("full", None, 10, False),
        ("full", "20261124T000000000000Z-" + "a" * 32, -1, False),
        ("evaluate", None, None, False),
        ("preflight", "20261124T000000000000Z-" + "a" * 32, 1, False),
        ("full", None, None, True),
    ],
)
def test_invalid_resume_and_mode_are_rejected_locally(action, run, step, smoke):
    with pytest.raises(ValueError):
        validate_request(action, "a" * 64, run, step, smoke)


@pytest.mark.parametrize("other_gpu", ["L4", "A100", "A100-40GB", ["A100-80GB", "L4"]])
def test_changing_gpu_or_adding_fallback_requires_an_explicit_recipe_change(tmp_path, other_gpu):
    from scripts.modal_train_job import _settings

    path = tmp_path / "notebooks/sft/configs/modal_training_runtime.json"
    path.parent.mkdir(parents=True)
    settings = {
        "schema_version": 1,
        "profile": "test-profile",
        "workspace": "test-workspace",
        "environment": "experiment",
        "gpu": "A100-80GB",
        "volumes": {"data": "data", "outputs": "runs", "backups": "backup", "hf_cache": "cache"},
    }
    path.write_text(json.dumps(settings), encoding="utf-8")
    _settings(tmp_path)
    settings["gpu"] = other_gpu
    path.write_text(json.dumps(settings), encoding="utf-8")
    with pytest.raises(ValueError, match="experiment GPU"):
        _settings(tmp_path)


def test_gemma_uses_its_own_app_recipe_and_receipts():
    import scripts.modal_train_job as job

    settings = {"app": "vits-sft-vi"}
    assert job.app_name(settings, "qwen2.5-coder-7b") == "vits-sft-vi"
    assert job.app_name(settings, "gemma-4-e4b") == "vits-sft-vi-gemma"
    expected = {"model": "gemma-4-e4b", "commit": "a" * 40, "dataset_manifest_sha256": "b" * 64}
    receipt = {
        "version": 2,
        "status": "completed",
        "binding": expected,
        "audited_run": f"modal-preflight/{'a' * 40}/{'b' * 64}/audits/"
        "20261130T000000000000Z-" + "c" * 32,
    }
    with pytest.raises(ValueError, match="audited run path"):
        job._audited_run_path(receipt, expected)  # Qwen's receipts never serve Gemma
    receipt["audited_run"] = receipt["audited_run"].replace(
        "modal-preflight/", "modal-preflight-gemma-4-e4b/", 1
    )
    assert job._audited_run_path(receipt, expected) == receipt["audited_run"]
