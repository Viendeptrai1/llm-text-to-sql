"""Verify inference argv, adapter identity and endpoint metadata without running a server."""

import io
import json
import runpy
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError

import pytest

from notebooks.sft.shared import notebook_workflow as workflow
from vitext2sql.data import ROOT
from vitext2sql.training.config import CONFIG_PATH, lora_targets, resolve_config

RUN_ID = "20261202T010203123456Z-" + "a" * 32


@pytest.mark.parametrize("model", ["gemma-4-e4b", "qwen2.5-coder-7b"])
def test_server_uses_same_pinned_image_precision_context_and_seed(model, monkeypatch):
    observed = {}

    class FakeImage:
        @staticmethod
        def from_registry(image, **kwargs):
            observed["image"] = image
            observed["image_setup"] = kwargs
            return FakeImage()

        def entrypoint(self, value):
            return self

        def env(self, value):
            observed["environment"] = value
            return self

    class FakeApp:
        def __init__(self, name):
            pass

        def server(self, **kwargs):
            observed["gpu"] = kwargs["gpu"]
            return lambda cls: cls

    fake_modal = SimpleNamespace(
        is_local=lambda: True,
        Image=FakeImage,
        App=FakeApp,
        Secret=SimpleNamespace(from_name=lambda *args, **kwargs: object()),
        Volume=SimpleNamespace(from_name=lambda *args, **kwargs: object()),
        enter=lambda: lambda function: function,
        exit=lambda: lambda function: function,
    )
    monkeypatch.setitem(sys.modules, "modal", fake_modal)
    for name in ("VLLM_ARGS", "MAX_MODEL_LEN", "LORA_RANK"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("MODEL", model)
    monkeypatch.setenv("GPU", "L40S")
    monkeypatch.setenv("SFT_COMPARISON", "1")
    monkeypatch.setenv("LORA", f"{model}-sft-511=/adapters/{model}/{RUN_ID}/checkpoint-511")
    values = runpy.run_path(str(ROOT / "notebooks/sft/modal_apps/serve_inference.py"))
    command = values["VLLM_CMD"]
    assert command[command.index("--dtype") + 1] == "bfloat16"
    assert command[command.index("--max-model-len") + 1] == "16384"
    assert command[command.index("--seed") + 1] == "42"
    assert command[command.index("--chat-template-content-format") + 1] == "string"
    assert command[command.index("--max-lora-rank") + 1] == "16"
    assert (
        command[command.index("--revision") + 1]
        == resolve_config(CONFIG_PATH, model_key=model)["model"]["revision"]
    )
    assert observed["gpu"] == "L40S"
    assert observed["image_setup"] == {
        "setup_dockerfile_commands": [
            "RUN ln -sf /usr/bin/python3 /usr/local/bin/python && python -m pip --version"
        ]
    }
    assert observed["image"] == (
        "vllm/vllm-openai@sha256:cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484"
    )


@pytest.fixture
def endpoint(monkeypatch):
    model = "gemma-4-e4b"
    base = {"id": model, "root": "google/gemma-4-E4B-it", "max_model_len": 16384}
    adapter = {
        "id": model + "-sft-511",
        "root": f"/adapters/{model}/{RUN_ID}/checkpoint-511",
        "parent": model,
    }
    data = [base, adapter]

    def response(request, timeout):
        assert request.full_url == "https://example.modal.run/v1/models"
        assert request.get_header("Authorization") == "Bearer simulated-key"
        return io.StringIO(json.dumps({"data": data}))

    monkeypatch.setattr(workflow, "urlopen", response)
    return data


def test_endpoint_metadata_binds_requested_checkpoint(endpoint):
    adapters = {"511": {"remote_path": endpoint[1]["root"]}}
    assert (
        workflow.verify_inference_endpoint(
            "https://example.modal.run/v1",
            "gemma-4-e4b",
            "google/gemma-4-E4B-it",
            adapters,
            "simulated-key",
        )
        == endpoint
    )


def test_endpoint_waits_for_transient_startup_503(endpoint, monkeypatch):
    original = workflow.urlopen
    requests = []
    sleeps = []

    def warming(request, timeout):
        requests.append(request)
        if len(requests) == 1:
            raise HTTPError(request.full_url, 503, "warming up", None, None)
        return original(request, timeout)

    monkeypatch.setattr(workflow, "urlopen", warming)
    monkeypatch.setattr(workflow.time, "sleep", sleeps.append)
    adapters = {"511": {"remote_path": endpoint[1]["root"]}}
    assert (
        workflow.verify_inference_endpoint(
            "https://example.modal.run/v1",
            "gemma-4-e4b",
            "google/gemma-4-E4B-it",
            adapters,
            "simulated-key",
        )
        == endpoint
    )
    assert len(requests) == 2 and sleeps == [5]


def test_endpoint_auth_failure_is_not_retried(endpoint, monkeypatch):
    def unauthorized(request, timeout):
        raise HTTPError(request.full_url, 401, "unauthorized", None, None)

    monkeypatch.setattr(workflow, "urlopen", unauthorized)
    monkeypatch.setattr(workflow.time, "sleep", lambda _: pytest.fail("must not retry auth"))
    with pytest.raises(HTTPError):
        workflow.verify_inference_endpoint(
            "https://example.modal.run/v1",
            "gemma-4-e4b",
            "google/gemma-4-E4B-it",
            {"511": {"remote_path": endpoint[1]["root"]}},
            "simulated-key",
        )


def test_endpoint_startup_wait_has_a_deadline(endpoint, monkeypatch):
    clock = iter([0, 0, 1201])

    def unavailable(request, timeout):
        raise HTTPError(request.full_url, 503, "unavailable", None, None)

    monkeypatch.setattr(workflow, "urlopen", unavailable)
    monkeypatch.setattr(workflow.time, "monotonic", lambda: next(clock))
    monkeypatch.setattr(workflow.time, "sleep", lambda _: pytest.fail("deadline exceeded"))
    with pytest.raises(HTTPError):
        workflow.verify_inference_endpoint(
            "https://example.modal.run/v1",
            "gemma-4-e4b",
            "google/gemma-4-E4B-it",
            {"511": {"remote_path": endpoint[1]["root"]}},
            "simulated-key",
        )


@pytest.mark.parametrize("wrong", ["context", "adapter"])
def test_wrong_endpoint_is_rejected_before_tune_requests(endpoint, wrong):
    adapters = {"511": {"remote_path": endpoint[1]["root"]}}
    if wrong == "context":
        endpoint[0]["max_model_len"] = 8192
    else:
        endpoint[1]["root"] = "/adapters/old-run/checkpoint-511"
    with pytest.raises(ValueError):
        workflow.verify_inference_endpoint(
            "https://example.modal.run/v1",
            "gemma-4-e4b",
            "google/gemma-4-E4B-it",
            adapters,
            "simulated-key",
        )


@pytest.mark.parametrize("wrong", [False, True])
def test_adapter_is_checked_before_upload(tmp_path, monkeypatch, wrong):
    folder = tmp_path / "notebooks/sft/configs"
    folder.mkdir(parents=True)
    for name in ("modal_training_runtime.json", "model_registry.yaml"):
        shutil.copyfile(ROOT / "notebooks/sft/configs" / name, folder / name)
    shutil.copyfile(ROOT / "uv.lock", tmp_path / "uv.lock")
    config = resolve_config(CONFIG_PATH, model_key="gemma-4-e4b")
    adapter = {
        **config["lora"],
        "target_modules": lora_targets(config),
        "base_model_name_or_path": config["model"]["hf_id"],
        "revision": config["model"]["revision"],
    }
    if wrong:
        adapter["revision"] = "c" * 40
    uploaded = []

    def transfer(repo, arguments, **kwargs):
        if "get" in arguments:
            local = Path(arguments[arguments.index("get") + 3])
            local.write_bytes(
                json.dumps(adapter).encode() if local.suffix == ".json" else b"weights"
            )
        elif "put" in arguments:
            uploaded.append(arguments)

    monkeypatch.setattr(workflow, "run_command", transfer)
    if wrong:
        with pytest.raises(ValueError, match="Downloaded adapter differs"):
            workflow.prepare_adapters(tmp_path, "gemma-4-e4b", RUN_ID, [511], execute=True)
        assert uploaded == []
    else:
        result = workflow.prepare_adapters(tmp_path, "gemma-4-e4b", RUN_ID, [511], execute=True)
        assert len(uploaded) == 1
        assert len(result["511"]["adapter_sha256"]) == 64
