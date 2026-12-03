"""CPU-only guards for resumable dev inference and cross-account failover."""

import json
from urllib.error import HTTPError

import pytest

from notebooks.sft.shared.run_dev import Controller, bind_run, can_fallback, read_predictions


def test_resume_keeps_completed_ids_and_rejects_mixed_predictions(tmp_path):
    path = tmp_path / "predictions.jsonl"
    path.write_text('{"id":"a","sql":"SELECT 1"}\n', encoding="utf-8")
    assert read_predictions(path, {"a", "b"}) == {"a"}
    with pytest.raises(ValueError):
        read_predictions(path, {"b"})
    path.write_text('{"id":"a"}\n{"id":"a"}\n', encoding="utf-8")
    with pytest.raises(ValueError):
        read_predictions(path, {"a"})


@pytest.mark.parametrize("changed", ["revision", "adapter_sha256", "request", "dev_sha256"])
def test_resume_refuses_changed_experiment(tmp_path, changed):
    path = tmp_path / "run_config.json"
    expected = {
        "revision": "r1",
        "adapter_sha256": "a1",
        "request": {"temperature": 0},
        "dev_sha256": "d1",
    }
    path.write_text(json.dumps({**expected, "invocations": [{"profile": "ayaka-cursor4"}]}))
    assert bind_run(path, expected)["invocations"] == [{"profile": "ayaka-cursor4"}]
    with pytest.raises(ValueError):
        bind_run(path, {**expected, changed: "different"})


def test_cpu_scoring_override_preserves_generation_metadata(tmp_path):
    path = tmp_path / "run_config.json"
    old = {"method": "zero_shot", "sql_timeout_s": 30, "request": {"temperature": 0}}
    path.write_text(json.dumps(old))
    expected = {**old, "sql_timeout_s": None}
    with pytest.raises(ValueError):
        bind_run(path, expected)
    rebound = bind_run(path, expected, scoring_override=True)
    assert rebound["sql_timeout_s"] == 30
    assert json.loads(path.read_text()) == old
    with pytest.raises(ValueError):
        bind_run(path, {**expected, "request": {"temperature": 1}}, scoring_override=True)


@pytest.mark.parametrize("status", [402, 429, 503])
def test_quota_and_service_errors_allow_fallback(status):
    assert can_fallback(HTTPError("https://example.test", status, "unavailable", None, None))


@pytest.mark.parametrize("status", [400, 401, 403])
def test_auth_and_request_errors_do_not_trigger_migration(status):
    assert not can_fallback(HTTPError("https://example.test", status, "invalid", None, None))
    assert not can_fallback(ValueError("wrong adapter or prompt"))


def test_fallback_environment_is_explicit_and_does_not_change_training_routing(monkeypatch):
    controller = Controller.__new__(Controller)
    controller.model = "gemma-4-e4b"
    monkeypatch.setenv("MODAL_TOKEN_SECRET", "unrelated-export")
    primary = controller.env("ayaka-cursor4")
    fallback = controller.env("huynghiem")
    assert primary["MODAL_PROFILE"] == "ayaka-cursor4"
    assert fallback["MODAL_PROFILE"] == "huynghiem"
    assert fallback["MODAL_ENVIRONMENT"] == "main"
    assert "MODAL_TOKEN_SECRET" not in fallback


def test_complete_predictions_allow_cpu_only_resume_with_provenance(tmp_path, monkeypatch):
    controller = Controller.__new__(Controller)
    controller.model, controller.run_id, controller.step = "gemma-4-e4b", "run", 1022
    controller.ids = {"a", "b"}
    controller.experiment = lambda step: {"revision": "pinned", "step": step}
    monkeypatch.setattr(
        "notebooks.sft.shared.run_dev.run_dir", lambda model, run, step, split: tmp_path / str(step)
    )
    assert not controller.completed_predictions()
    for step in (0, 1022):
        directory = tmp_path / str(step)
        directory.mkdir()
        (directory / "run_config.json").write_text(json.dumps(controller.experiment(step)))
        (directory / "predictions.jsonl").write_text('{"id":"a"}\n{"id":"b"}\n')
    assert controller.completed_predictions()
    (tmp_path / "1022/run_config.json").write_text('{"revision":"wrong", "step":1022}')
    with pytest.raises(ValueError):
        controller.completed_predictions()


@pytest.mark.parametrize("reference_budget", ["prediction", None, 90])
def test_gold_recovery_does_not_change_prediction_timeout(monkeypatch, reference_budget):
    from pathlib import Path
    from types import SimpleNamespace

    from vitext2sql import evaluation
    from vitext2sql.executor import ExecResult

    budgets = []
    good = ExecResult(ok=True, rows=[(1,)])
    monkeypatch.setattr(
        evaluation, "_gold", lambda db, sql, timeout: budgets.append(("gold", timeout)) or good
    )
    monkeypatch.setattr(
        evaluation, "execute", lambda db, sql, timeout: budgets.append(("pred", timeout)) or good
    )
    ex = SimpleNamespace(id="example", db_path=Path("unused.sqlite"), gold_sql="SELECT 1")
    result = evaluation.score(ex, "SELECT 1", timeout=30, gold_timeout=reference_budget)
    assert result["correct"]
    assert budgets == [
        ("gold", 30 if reference_budget == "prediction" else reference_budget),
        ("pred", 30),
    ]
