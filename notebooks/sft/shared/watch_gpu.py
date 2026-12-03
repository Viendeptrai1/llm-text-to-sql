"""Read nvidia-smi on an EXISTING training container; never create/stop GPU jobs."""

from __future__ import annotations

import argparse
import asyncio
import csv
import io
import json
import math
import os
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from notebooks.sft.shared.notebook_workflow import (  # noqa: E402
    UV,
    command_environment,
    settings,
    verify_workspace,
)
from scripts.modal_train_job import _client  # noqa: E402

QUERY = (
    "timestamp",
    "index",
    "name",
    "utilization.gpu",
    "memory.used",
    "memory.total",
    "power.draw",
    "temperature.gpu",
)


def parse_samples(output):
    samples = []
    for row in csv.reader(io.StringIO(output)):
        if not row:
            continue
        if len(row) != len(QUERY):
            raise ValueError("Unexpected nvidia-smi columns")
        sample = dict(zip(QUERY, (value.strip() for value in row), strict=True))
        for key in QUERY[3:]:
            try:
                sample[key] = float(sample[key])
            except ValueError:
                sample[key] = None
        samples.append(sample)
    if not samples:
        raise ValueError("nvidia-smi returned no GPU data")
    return samples


def query_gpu(container_id):
    # Modal 1.6.4's non-PTY exec waits without forwarding stdout on Windows.
    # Use its own exec transport, collecting PIPE output locally. No training
    # process/module inside the remote container is patched or restarted.
    if version("modal") != "1.6.4":
        raise RuntimeError("GPU monitor requires the project's pinned Modal 1.6.4")
    from modal.sandbox import _sandbox
    from modal.sandbox.sandbox import _container_exec
    from modal.stream_type import StreamType

    original = _sandbox._ContainerProcess
    result = []

    class Capture(original):
        def __init__(self, *args, **kwargs):
            kwargs.update(stdout=StreamType.PIPE, stderr=StreamType.PIPE)
            super().__init__(*args, **kwargs)

        async def wait(self):
            code, output, _ = await asyncio.gather(
                super().wait(), self.stdout.read(), self.stderr.read()
            )
            result.append((code, output))
            return code

    _sandbox._ContainerProcess = Capture
    try:
        _container_exec(
            pty=False,
            container_id=container_id,
            command=(
                "nvidia-smi",
                "--query-gpu=" + ",".join(QUERY),
                "--format=csv,noheader,nounits",
            ),
        )
    finally:
        _sandbox._ContainerProcess = original
    if not result or result[0][0] != 0:
        raise RuntimeError("nvidia-smi could not read this container's GPU")
    return parse_samples(result[0][1])


def select_container(rows, app, requested=None):
    matches = [row for row in rows if row["app_name"] == app]
    if requested:
        matches = [row for row in matches if row["container_id"] == requested]
    if not matches:
        raise ValueError("No running container found for this model in its workspace")
    if len(matches) != 1:
        raise ValueError("Multiple app containers; pass --container-id for the training container")
    return matches[0]["container_id"]


def display(sample):
    def number(key, suffix):
        value = sample[key]
        return f"{value:.1f}{suffix}" if value is not None else "N/A"

    used, total = sample["memory.used"], sample["memory.total"]
    memory = (
        f"{used / 1024:.2f}/{total / 1024:.2f} GiB ({used / total * 100:.1f}%)"
        if used is not None and total is not None and total > 0
        else "N/A"
    )
    return (
        f"{sample['timestamp']} | GPU {sample['index']} "
        f"{number('utilization.gpu', '%')} | VRAM {memory} | "
        f"{number('power.draw', ' W')} | {number('temperature.gpu', ' C')}"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, choices=("gemma-4-e4b", "qwen2.5-coder-7b"))
    parser.add_argument("--interval", type=float, default=2)
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--container-id")
    args = parser.parse_args(argv)
    if not math.isfinite(args.interval) or not 1 <= args.interval <= 60:
        parser.error("--interval must be between 1 and 60 seconds")
    os.environ["VITS_SFT_MODEL"] = args.model
    cfg = settings(REPO, args.model)
    verify_workspace(REPO)
    _client(cfg)
    response = subprocess.run(
        [
            *UV,
            "modal",
            "container",
            "list",
            "--json",
            "--profile",
            cfg["profile"],
            "--env",
            cfg["environment"],
        ],
        cwd=REPO,
        env=command_environment(REPO),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    app = cfg["app"] + ("-gemma" if args.model == "gemma-4-e4b" else "")
    container = select_container(json.loads(response.stdout), app, args.container_id)
    print(f"{args.model} | {cfg['workspace']}/{cfg['environment']} | {container}", flush=True)
    print(
        "Truc tiep nvidia-smi. GPU % = muc ban; VRAM % = bo nho da dung. Ctrl+C chi dung monitor.",
        flush=True,
    )
    while True:
        for sample in query_gpu(container):
            print(display(sample), flush=True)
        if args.once:
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nDa dung monitor GPU; job train van tiep tuc.")
    except Exception as exc:
        print(
            f"Khong doc duoc GPU ({type(exc).__name__}). Job train khong bi thay doi.",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
