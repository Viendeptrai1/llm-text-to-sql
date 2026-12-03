"""Missing logs during model startup must not look like failed training."""

import json
from types import SimpleNamespace

import pytest

from notebooks.sft.shared import watch_sft as watch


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


def test_live_updates_emit_bursts_and_late_eval_once(monkeypatch):
    monkeypatch.setattr(watch, "render", lambda data: "initial snapshot")
    data = {
        "run": {
            "run_id": "run",
            "config": {
                "schedule": {
                    "total_optimizer_updates": 1022,
                    "optimizer_updates_per_epoch": 511,
                    "microsteps_per_epoch": 8162,
                }
            },
        },
        "attempt": "first",
        "steps": [],
        "evaluations": [],
        "events": [],
    }
    live = watch.LiveUpdates()
    assert live.update(data)[0] == "initial snapshot"
    assert live.update(data) == []
    for step in (1, 2, 3):
        data["steps"].append(
            {
                "global_step": step,
                "epoch_index": 0,
                "epoch": step / 511,
                "utc": f"2026-12-02T01:00:0{step}Z",
                "next_batch_index": step * 16,
                "train_loss": 0.1,
                "learning_rate_used": 0.0001,
                "step_time_s": 20,
            }
        )
    emitted = live.update(data)
    assert len(emitted) == 3
    assert all(f"STEP {step}/1022" in emitted[step - 1] for step in (1, 2, 3))
    assert live.update(data) == []
    data["evaluations"].append(
        {
            "utc": "2026-12-02T01:00:04Z",
            "global_step": 3,
            "eval_loss": 0.2,
            "n": 551,
            "reason": "periodic",
        }
    )
    assert "TUNE LOSS 0.200000" in live.update(data)[0]
    assert live.update(data) == []
    data["attempt"] = "resumed-attempt"
    assert live.update(data)[0] == "initial snapshot"


def test_log_cache_checks_size_and_retries_missing_contents():
    prefix = "/training/model/run"
    attempt = "20261202T032616747401Z-" + "b" * 32
    path = f"{prefix}/attempts/{attempt}/steps.jsonl"
    contents = b'{"global_step":1}\n'
    calls = []
    missing = True

    def entries(directory, **kwargs):
        if directory.endswith("/attempts"):
            return [SimpleNamespace(path=f"{prefix}/attempts/{attempt}")]
        return [SimpleNamespace(path=path, size=len(contents), mtime=1)]

    def read(name):
        if name == path:
            calls.append(name)
            return None if missing else contents
        return None

    volume, cache = SimpleNamespace(iterdir=entries), {}
    assert watch.snapshot(volume, read, {}, prefix, cache)["steps"] == []
    missing = False
    assert watch.snapshot(volume, read, {}, prefix, cache)["steps"] == [{"global_step": 1}]
    watch.snapshot(volume, read, {}, prefix, cache)
    assert len(calls) == 2  # Unchanged visible contents are not re-downloaded.
    contents += b'{"global_step":2}\n'
    assert len(watch.snapshot(volume, read, {}, prefix, cache)["steps"]) == 2
    assert len(calls) == 3
