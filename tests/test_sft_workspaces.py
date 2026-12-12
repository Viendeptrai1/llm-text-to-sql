"""Account separation must hold without changing the shared training resources."""

import json
from types import SimpleNamespace

import pytest

from notebooks.sft.shared import notebook_workflow as workflow
from scripts.modal_train_job import _settings
from vitext2sql.data import ROOT
from vitext2sql.modal_training import ModalTrainingError, resolve_runtime_settings


@pytest.mark.parametrize(
    "model,account",
    [
        ("gemma-4-e4b", "ayaka-cursor4"),
        ("qwen2.5-coder-7b", "huynghiem"),
    ],
)
def test_job_notebook_and_child_process_agree_on_account(model, account, monkeypatch):
    monkeypatch.setenv("VITS_SFT_MODEL", model)
    monkeypatch.setenv("MODAL_PROFILE", "unrelated-account")
    monkeypatch.setenv("MODAL_TOKEN_ID", "unrelated-token")
    monkeypatch.setenv("MODAL_TOKEN_SECRET", "unrelated-secret")
    resolved = workflow.settings(ROOT)
    assert resolved == _settings(model=model)
    assert resolved["profile"] == resolved["workspace"] == account
    env = workflow.command_environment(ROOT)
    assert env["MODAL_PROFILE"] == account
    assert env["MODAL_ENVIRONMENT"] == "main"
    assert "MODAL_TOKEN_ID" not in env and "MODAL_TOKEN_SECRET" not in env


def test_switching_accounts_preserves_shared_resources_and_original_config():
    raw = json.loads((ROOT / "notebooks/sft/configs/modal_training_runtime.json").read_text())
    untouched = json.dumps(raw, sort_keys=True)
    gemma = resolve_runtime_settings(raw, "gemma-4-e4b")
    qwen = resolve_runtime_settings(raw, "qwen2.5-coder-7b")
    for key in ("profile", "workspace", "environment"):
        gemma.pop(key)
        qwen.pop(key)
    assert gemma == qwen
    assert json.dumps(raw, sort_keys=True) == untouched
    raw["model_workspaces"]["qwen2.5-coder-7b"]["gpu"] = "L4"
    with pytest.raises(ModalTrainingError, match="only change account routing"):
        resolve_runtime_settings(raw, "qwen2.5-coder-7b")


@pytest.mark.parametrize("actual,valid", [("huynghiem", True), ("ayaka-cursor4", False)])
def test_workspace_verification_uses_actual_profile_owner(monkeypatch, actual, valid):
    monkeypatch.setenv("VITS_SFT_MODEL", "qwen2.5-coder-7b")
    calls = []

    def result(argv, **kwargs):
        calls.append(argv)
        data = (
            [{"name": "huynghiem", "workspace": actual}]
            if "profile" in argv
            else [{"name": "main"}]
        )
        return SimpleNamespace(stdout=json.dumps(data))

    monkeypatch.setattr(workflow.subprocess, "run", result)
    if valid:
        assert workflow.verify_workspace(ROOT)["workspace"] == "huynghiem"
        assert calls[-1][-2:] == ["--profile", "huynghiem"]
    else:
        with pytest.raises(ValueError, match="workspace huynghiem"):
            workflow.verify_workspace(ROOT)
        assert len(calls) == 1


@pytest.mark.parametrize(
    "model,account",
    [
        ("gemma-4-e4b", "ayaka-cursor4"),
        ("qwen2.5-coder-7b", "huynghiem"),
    ],
)
def test_waiting_for_call_result_uses_the_models_account(monkeypatch, model, account):
    from scripts import modal_train_job as job

    monkeypatch.setenv("VITS_SFT_MODEL", model)
    selected = []

    def client(config):
        selected.append(config["profile"])
        return SimpleNamespace(
            FunctionCall=SimpleNamespace(
                from_id=lambda call_id: SimpleNamespace(get=lambda: {"status": "test"})
            )
        )

    monkeypatch.setattr(job, "_client", client)
    assert job.main(["result", "--call-id", "fc-test"]) == 0
    assert selected == [account]
