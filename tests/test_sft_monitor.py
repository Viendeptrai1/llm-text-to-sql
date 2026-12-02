"""Missing logs during model startup must not look like failed training."""

import json
from types import SimpleNamespace

import pytest

from notebooks.sft import watch_sft as watch


@pytest.mark.parametrize("sdk_error", [False, True])
def test_monitor_shows_loading_phase_before_first_step(tmp_path, monkeypatch, capsys, sdk_error):
    class NotFoundError(Exception):
        pass

    run_id = "20261202T032616747452Z-" + "a" * 32
    attempt_id = "20261202T032616747401Z-" + "b" * 32
    prefix = f"/training/vibird-vi/qwen2.5-coder-7b/{run_id}"
    events = [{"event": "phase_started", "phase": "load_model"}]
    run = {
        "run_id": run_id,
        "code": {"git_commit": "commit"},
        "data": {"manifest_sha256": "dataset"},
        "config": {
            "model": {"key": "qwen2.5-coder-7b"},
            "training": {"num_train_epochs": 2},
            "schedule": {"total_optimizer_updates": 1022, "optimizer_updates_per_epoch": 511},
        },
    }

    def read_file(path):
        if path.endswith("/run.json"):
            yield json.dumps(run).encode()
        elif path.endswith("/events.jsonl"):
            yield (json.dumps(events[0]) + "\n").encode()
        else:
            # The SDK raises FileNotFoundError while iterating read_file, not at construction.
            raise (NotFoundError if sdk_error else FileNotFoundError)(path)

    volume = SimpleNamespace(
        read_file=read_file,
        iterdir=lambda path, **kw: [
            SimpleNamespace(
                path=(prefix + "/attempts/" + attempt_id) if path.endswith("/attempts") else prefix
            )
        ],
    )
    modal = SimpleNamespace(
        exception=SimpleNamespace(NotFoundError=NotFoundError),
        Volume=SimpleNamespace(from_name=lambda *args, **kw: volume),
    )
    monkeypatch.setattr(watch, "REPO", tmp_path)
    monkeypatch.setattr(watch, "_client", lambda config: modal)
    monkeypatch.setattr(
        watch,
        "settings",
        lambda *args: {
            "profile": "huynghiem",
            "environment": "main",
            "volumes": {"outputs": "outputs"},
        },
    )
    path = tmp_path / "outputs/training/notebook_sessions/qwen2.5-coder-7b/session.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"prepared_commit": "commit", "snapshot": "dataset"}))
    assert watch.main(["--model", "qwen2.5-coder-7b", "--once"]) == 0
    output = capsys.readouterr().out
    assert "load_model (dang xu ly)" in output
    assert "Chua co update duoc ghi" in output
    assert "Khong doc duoc log" not in output
    assert "Train loss: 0" not in output
