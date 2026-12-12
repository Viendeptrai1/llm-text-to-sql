"""Exercise the CMD pipeline with simulated jobs only, without Modal/GPU requests."""

import hashlib
import json
import shutil
import subprocess
import tarfile

import pytest

from notebooks.sft.shared import run_sft as driver
from vitext2sql.data import ROOT
from vitext2sql.training.config import CONFIG_PATH, SFT_MODELS, STACKS, resolve_config

RUN_ID = "20261202T010203123456Z-" + "a" * 32


def test_prepared_source_hashes_match_git_archive_on_crlf_checkout(tmp_path):
    def git(*args):
        return subprocess.run(
            ["git", "-C", str(tmp_path), *args], check=True, capture_output=True
        ).stdout

    git("init", "-q")
    git("config", "core.autocrlf", "true")
    git("config", "user.name", "Local pipeline test")
    git("config", "user.email", "pipeline-test@example.invalid")
    files = {
        "config_sha256": "notebooks/sft/configs/shared_sft_lora_bf16.yaml",
        "models_sha256": "notebooks/sft/configs/model_registry.yaml",
        "lock_sha256": "uv.lock",
    }
    for name in files.values():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"canonical: value\r\n")
    shutil.copyfile(ROOT / ".gitattributes", tmp_path / ".gitattributes")
    frozen = b'{"subsets": {}}\r\n'
    split = tmp_path / "splits/vibird_train.json"
    split.parent.mkdir()
    split.write_bytes(frozen)
    git("add", ".")
    git("commit", "-qm", "Fixture source")
    assert git("status", "--porcelain") == b""
    hashes = driver.committed_sources(tmp_path)
    for key, name in files.items():
        assert hashes[key] == hashlib.sha256(git("show", f"HEAD:{name}")).hexdigest()
        assert hashes[key] != hashlib.sha256((tmp_path / name).read_bytes()).hexdigest()
    from scripts.sync_code import snapshot

    with snapshot(tmp_path) as (_, payload), tarfile.open(fileobj=payload) as archive:
        assert archive.extractfile("splits/vibird_train.json").read() == frozen
        assert archive.extractfile(".gitattributes") is not None
        for key, name in files.items():
            assert hashlib.sha256(archive.extractfile(name).read()).hexdigest() == hashes[key]


@pytest.fixture
def pipeline(tmp_path, monkeypatch):
    config_dir = tmp_path / "notebooks/sft/configs"
    config_dir.mkdir(parents=True)
    (config_dir / "modal_training_runtime.json").write_bytes(
        (driver.REPO / "notebooks/sft/configs/modal_training_runtime.json").read_bytes()
    )
    package = tmp_path / "data/processed/vibird_sft_vi"
    package.mkdir(parents=True)
    (package / "manifest.json").write_text('{"counts":{"train":8162,"tune":551}}')
    snapshot = hashlib.sha256((package / "manifest.json").read_bytes()).hexdigest()
    configs = {model: resolve_config(CONFIG_PATH, model_key=model) for model in SFT_MODELS}
    for model, spec in SFT_MODELS.items():
        stack = STACKS[spec["stack"]]
        audit = {
            "model": configs[model]["model"]["hf_id"],
            "revision": configs[model]["model"]["revision"],
            "dataset_manifest_sha256": snapshot,
            "transformers_version": stack["transformers"],
            "tokenizers_version": stack["tokenizers"],
            "splits": {},
        }
        for split, count in (("train", 8162), ("tune", 551)):
            path = package / f"{split}_token_lengths_{spec['tokens']}.jsonl"
            path.write_text("simulated length records")
            audit["splits"][split] = {
                "samples": count,
                "lengths_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        (package / f"token_audit_{spec['tokens']}.json").write_text(json.dumps(audit))

    monkeypatch.setattr(driver, "REPO", tmp_path)
    monkeypatch.delenv("VITS_DATA_DIR", raising=False)
    monkeypatch.setenv("LLM_API_KEY", "simulated-key")
    monkeypatch.setattr(driver, "resolve_config", lambda path, root, model_key: configs[model_key])
    monkeypatch.setattr(
        driver, "committed_sources", lambda repo: dict(configs["gemma-4-e4b"]["sources"])
    )
    monkeypatch.setattr(driver, "verify_workspace", lambda repo: {"workspace": "ayaka-cursor4"})
    monkeypatch.setattr("scripts.sync_code.is_dirty", lambda repo: False)
    monkeypatch.setattr("scripts.sync_code.head_commit", lambda repo: "b" * 40)
    monkeypatch.setattr(driver, "verify_inference_endpoint", lambda *args: [{"id": "verified"}])
    calls = []

    def execute(repo, arguments, **kwargs):
        arguments = [str(value) for value in arguments]
        calls.append(arguments)
        if "scripts/modal_train_data.py" in arguments:
            if "--plan" in arguments:
                return {
                    "status": "READY",
                    "dataset_manifest_sha256": snapshot,
                    "token_sets": ["qwen", "gemma"],
                }
        if "full" in arguments:
            return {"call_id": "fc-simulated"}
        if "result" in arguments:
            model = current_model[0]
            return {
                "run_id": RUN_ID,
                "status": "completed",
                "global_step": 1022,
                "run_dir": f"/opt/vits/outputs/training/vibird-vi/{model}/{RUN_ID}",
                "model": configs[model]["model"],
                "sources": {**configs[model]["sources"], "dataset_manifest_sha256": snapshot},
            }
        if "summarize" in arguments:
            return {"model": current_model[0], "run_id": RUN_ID, "selected_step": 511}

    current_model = ["gemma-4-e4b"]
    monkeypatch.setattr(driver, "run_command", execute)
    monkeypatch.setattr(
        driver,
        "prepare_adapters",
        lambda *args, **kwargs: {
            str(step): {"remote_path": f"/adapters/{current_model[0]}/{RUN_ID}/checkpoint-{step}"}
            for step in (511, 1022)
        },
    )

    def run(action, *options, model="gemma-4-e4b"):
        current_model[0] = model
        driver.main(["--model", model, action, *options])

    def state(model="gemma-4-e4b"):
        path = tmp_path / "outputs/training/notebook_sessions" / model / "session.json"
        return json.loads(path.read_text()) if path.exists() else {}

    return run, state, calls, package


def test_complete_gemma_pipeline_never_dispatches_smoke_or_dev(pipeline):
    run, state, calls, _ = pipeline
    run("prepare")
    run("train")
    run("result")
    run("serve")
    run("select", "--endpoint", "https://simulated.modal.run/v1")
    assert state()["train_call_id"] == "fc-simulated"
    assert state()["run_id"] == RUN_ID
    assert state()["selected_step"] == 511
    saved_result = json.loads(
        (
            driver.REPO / "outputs/training/notebook_sessions/gemma-4-e4b/training_result.json"
        ).read_text(encoding="utf-8")
    )
    assert saved_result["global_step"] == 1022
    assert saved_result["run_id"] == RUN_ID
    assert sum("full" in call for call in calls) == 1
    assert not any("smoke" in call or "dev" in call for call in calls)
    scoring = [call for call in calls if "vits-run" in call]
    assert len(scoring) == 2
    assert all(call[call.index("--served-model") + 1] != "gemma-4-e4b" for call in scoring)
    assert all(call[call.index("--subset") + 1] == "tune" for call in scoring)
    assert all(call[call.index("--model") + 1] == "gemma-4-e4b" for call in scoring)
    assert calls[-1][calls[-1].index("stop") + 1] == "vits-gemma-4-e4b-sft"
    assert "--yes" in calls[-1]


def test_qwen_reuses_snapshot_and_keeps_its_own_state(pipeline):
    run, state, calls, _ = pipeline
    run("prepare")
    run("train")
    calls.clear()
    run("prepare", "--reuse-snapshot", model="qwen2.5-coder-7b")
    run("train", model="qwen2.5-coder-7b")
    assert not any("--upload" in call for call in calls)
    assert state()["model"] == "gemma-4-e4b"
    assert state("qwen2.5-coder-7b")["model"] == "qwen2.5-coder-7b"


def test_train_refuses_duplicate_submission(pipeline):
    run, _, calls, _ = pipeline
    run("prepare")
    run("train")
    calls.clear()
    with pytest.raises(ValueError, match="already recorded"):
        run("train")
    assert calls == []


def test_train_refuses_changed_source_before_submission(pipeline, monkeypatch):
    run, state, calls, _ = pipeline
    run("prepare")
    calls.clear()
    monkeypatch.setattr("scripts.sync_code.head_commit", lambda repo: "d" * 40)
    with pytest.raises(ValueError, match="prepare"):
        run("train")
    assert calls == []
    assert not state().get("submission_pending")


def test_same_model_result_from_another_recipe_is_refused(pipeline, monkeypatch):
    run, state, _, _ = pipeline
    run("prepare")
    run("train")
    normal = driver.run_command

    def another_recipe(repo, arguments, **kwargs):
        result = normal(repo, arguments, **kwargs)
        if "result" in arguments:
            result["sources"]["config_sha256"] = "e" * 64
        return result

    monkeypatch.setattr(driver, "run_command", another_recipe)
    with pytest.raises(ValueError, match="prepared model, recipe or dataset"):
        run("result")
    assert state()["run_id"] == ""


def test_ambiguous_submission_is_not_retried_and_call_id_can_be_recovered(pipeline, monkeypatch):
    run, state, _, _ = pipeline
    run("prepare")
    normal = driver.run_command

    def failed(repo, args, **kwargs):
        if "full" in args:
            raise KeyboardInterrupt
        return normal(repo, args, **kwargs)

    monkeypatch.setattr(driver, "run_command", failed)
    with pytest.raises(KeyboardInterrupt):
        run("train")
    assert state()["submission_pending"] is True
    with pytest.raises(ValueError, match="already recorded"):
        run("train")
    run("result", "--call-id", "fc-recovered")
    assert state()["train_call_id"] == "fc-recovered"
    assert state()["submission_pending"] is False


def test_prepare_rejects_stale_audit_before_upload(pipeline):
    run, _, calls, package = pipeline
    path = package / "token_audit_gemma.json"
    audit = json.loads(path.read_text())
    audit["revision"] = "c" * 40
    path.write_text(json.dumps(audit))
    with pytest.raises(ValueError, match="Stale tokenizer audit"):
        run("prepare")
    assert calls == []


def test_wrong_model_call_result_is_refused(pipeline, monkeypatch):
    run, state, _, _ = pipeline
    run("prepare")
    run("train")
    monkeypatch.setattr(
        driver,
        "run_command",
        lambda *args, **kwargs: {
            "run_id": RUN_ID,
            "run_dir": f"/qwen2.5-coder-7b/{RUN_ID}",
            "status": "completed",
            "global_step": 1022,
        },
    )
    with pytest.raises(ValueError, match="different model"):
        run("result")
    assert state()["run_id"] == ""


def test_stop_works_even_without_local_dataset(pipeline):
    run, _, calls, package = pipeline
    (package / "manifest.json").unlink()
    run("stop")
    assert "stop" in calls[0] and "--yes" in calls[0]


def test_preview_does_not_run_commands_or_create_session(pipeline):
    run, state, calls, _ = pipeline
    run("preview")
    assert state() == {} and calls == []


def test_request_drift_is_rejected_before_remote_operations(pipeline, monkeypatch):
    run, _, calls, _ = pipeline
    monkeypatch.setattr(
        driver,
        "load_model_config",
        lambda model: {
            "request": {
                "temperature": 0.5,
                "max_tokens": 1024,
                "extra_body": {"repetition_penalty": 1.0},
            },
        },
    )
    with pytest.raises(ValueError, match="Inference request differs"):
        run("prepare")
    assert calls == []
