"""Run the execution-feedback controls (L1, L3, L4) with the SFT adapter on a Kaggle 2xT4.

The L0 number of the fine-tuned model (52.61 EX on ViBIRD dev) was measured on Kaggle with
Transformers + PEFT, NF4/fp16 and greedy decoding. This runner keeps that stack: it starts
scripts/serve_cloud_model.py (the same server as the SSH host) once per GPU with the
selected adapter, then drives `vits-run --method exec_feedback` against it.

Phases (one Kaggle session each, both GPUs busy):
  L4_L3  L4 (full feedback v2) on GPU 0 and L3 (signal only) on GPU 1
  L1     L1 (self-review on every query; L2 is derived from it) split in two shards

Safety checks before any full run: input hashes, adapter SHA-256, 11 staged dev databases,
`--expect-adapter` on every request batch, and a smoke run whose first SQL must equal the
L0 benchmark SQL. Every run writes to /kaggle/working as it goes; a soft deadline stops the
workers before Kaggle's 12-hour limit so that partial predictions are saved and can be
resumed in a later session.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HF_ID = "Qwen/Qwen2.5-Coder-7B-Instruct"
REVISION = "c03e6d358207e414f1eca0bb1891e29f1db0e242"
ADAPTER_SHA256 = "66ca5fea1ad470f066866558d03a64ce863e534006ff1311f6d0e8f2ae69aab4"
DEV_SIZE = 1534
SERVED = "qwen2.5-coder-7b-sft"
BASE_PORT = 8100
CONFIGS = {
    "L4": {"tag": "empty-hints-schema-rows0-r2-sft1022", "flags": []},
    "L3": {"tag": "empty-signal-r2-sft1022", "flags": ["--fb-content", "signal"]},
    "L1": {
        "tag": "always-review-r2-sft1022",
        "flags": ["--fb-trigger", "always", "--fb-content", "none"],
    },
}
METHOD_DIR = "exec_feedback-{tag}-with-descriptions"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def log(message: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {message}", flush=True)


# ---------------------------------------------------------------- inputs and data


def find_adapter(input_root: Path) -> Path:
    hits = [
        p.parent
        for p in input_root.rglob("adapter_model.safetensors")
        if p.parent.name == "checkpoint-1022"
    ]
    if len(hits) != 1:
        raise RuntimeError(f"Expected one checkpoint-1022 adapter under {input_root}: {hits}")
    if sha256(hits[0] / "adapter_model.safetensors") != ADAPTER_SHA256:
        raise RuntimeError("Adapter SHA-256 differs from the selected checkpoint")
    return hits[0]


def stage_data(input_root: Path, data_dir: Path) -> None:
    """Copy questions and dev SQLite files off the slow input mount (see CLAUDE.md)."""
    sources = list(input_root.rglob("vibird_dev.json"))
    if len(sources) != 1:
        raise RuntimeError(f"Expected one vibird_dev.json, found {sources}")
    source_root = sources[0].parent.parent
    (data_dir / "vibird").mkdir(parents=True, exist_ok=True)
    shutil.copy2(sources[0], data_dir / "vibird" / "vibird_dev.json")
    shutil.copytree(
        source_root / "bird" / "dev_databases",
        data_dir / "bird" / "dev_databases",
        dirs_exist_ok=True,
    )
    databases = sorted((data_dir / "bird" / "dev_databases").rglob("*.sqlite"))
    if len(databases) != 11:
        raise RuntimeError(f"Expected 11 dev SQLite databases, found {len(databases)}")
    questions = json.loads((data_dir / "vibird" / "vibird_dev.json").read_text("utf-8"))
    if len(questions) != DEV_SIZE:
        raise RuntimeError(f"Expected {DEV_SIZE} dev questions, found {len(questions)}")
    log(f"Staged {len(questions)} dev questions and {len(databases)} databases in {data_dir}")


def download_base(cache_dir: Path) -> Path:
    from huggingface_hub import snapshot_download

    snapshot = Path(
        snapshot_download(
            HF_ID,
            revision=REVISION,
            cache_dir=str(cache_dir),
            allow_patterns=["*.json", "*.safetensors", "merges.txt", "vocab.json"],
        )
    )
    index = json.loads((snapshot / "model.safetensors.index.json").read_text())
    missing = [n for n in set(index["weight_map"].values()) if not (snapshot / n).is_file()]
    if snapshot.name != REVISION or missing:
        raise RuntimeError(f"Base snapshot incomplete: {snapshot} missing {missing}")
    log(f"Base weights ready at {snapshot}")
    return snapshot


# ---------------------------------------------------------------- servers


def gpus() -> list[tuple[int, str]]:
    out = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=index,uuid", "--format=csv,noheader"], text=True
    )
    rows = [line.split(", ") for line in out.strip().splitlines()]
    return [(int(index), uuid) for index, uuid in rows]


def server_config(snapshot: Path, adapter: Path, gpu: tuple[int, str], port: int) -> dict:
    index, uuid = gpu
    return {
        "hf_id": HF_ID,
        "revision": REVISION,
        "model_snapshot": str(snapshot),
        "adapter_directory": str(adapter),
        "adapter_sha256": ADAPTER_SHA256,
        "max_model_len": 16384,
        "profiles": {
            "sft": {"gpu_index": index, "gpu_uuid": uuid, "port": port, "served_name": SERVED}
        },
    }


def health(port: int) -> dict | None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=10) as response:
            return json.loads(response.read())
    except (OSError, ValueError):
        return None


def start_server(code: Path, serve_dir: Path, config: dict, port: int) -> subprocess.Popen:
    serve_dir.mkdir(parents=True, exist_ok=True)
    (serve_dir / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    process = subprocess.Popen(
        [
            sys.executable,
            str(code / "scripts" / "serve_cloud_model.py"),
            "--config",
            str(serve_dir / "config.json"),
            "--profile",
            "sft",
        ],
        stdout=(serve_dir / "server.log").open("w"),
        stderr=subprocess.STDOUT,
    )
    deadline = time.monotonic() + 30 * 60
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(
                f"Server on port {port} exited: {(serve_dir / 'server.log').read_text()[-3000:]}"
            )
        status = health(port)
        if status and status.get("status") == "ready":
            if status.get("adapter_sha256") != ADAPTER_SHA256:
                raise RuntimeError(f"Server on port {port} serves the wrong adapter")
            if status.get("generation", {}).get("repetition_penalty") != 1.0:
                raise RuntimeError(f"Server on port {port} does not decode like the benchmark")
            log(f"Server ready on port {port}: {status['gpu_name']} {status['gpu_uuid']}")
            return process
        time.sleep(10)
    raise RuntimeError(f"Server on port {port} did not become ready in 30 minutes")


# ---------------------------------------------------------------- runs


def vits_run(
    code: Path,
    data_dir: Path,
    metadata: Path,
    commit: str,
    port: int,
    level: str,
    out: Path,
    extra: list[str],
) -> list[str]:
    spec = CONFIGS[level]
    return [
        sys.executable,
        "-m",
        "vitext2sql.run",
        "--dataset",
        "vibird",
        "--split",
        "dev",
        "--lang",
        "vi",
        "--model",
        "qwen2.5-coder-7b",
        "--served-model",
        SERVED,
        "--base-url",
        f"http://127.0.0.1:{port}/v1",
        "--expect-adapter",
        ADAPTER_SHA256,
        "--workers",
        "2",
        "--timeout",
        "none",
        "--column-descriptions",
        str(metadata),
        "--method",
        "exec_feedback",
        *spec["flags"],
        "--tag",
        spec["tag"],
        "--out",
        str(out),
        *extra,
    ]


def run_env(code: Path, data_dir: Path, commit: str) -> dict:
    env = os.environ.copy()
    env.update(
        PYTHONPATH=str(code / "src"),
        VITS_DATA_DIR=str(data_dir),
        VITS_GIT_COMMIT=commit,
        VITS_GIT_DIRTY="0",
        LLM_API_KEY="EMPTY",
        PYTHONIOENCODING="utf-8",
    )
    return env


def predictions(out: Path, level: str) -> Path:
    return (
        out
        / "vibird-dev-vi"
        / "qwen2.5-coder-7b"
        / METHOD_DIR.format(tag=CONFIGS[level]["tag"])
        / "predictions.jsonl"
    )


def count_lines(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open(encoding="utf-8") as handle:
        return sum(1 for line in handle if line.strip())


def smoke(
    code,
    data_dir,
    metadata,
    commit,
    port,
    reference: dict,
    smoke_dir: Path,
    n: int,
    min_agree: float = 0.95,
) -> float:
    """First-call SQL should match the L0 benchmark (same prompt, adapter, greedy decoding).

    Different torch builds can flip a few greedy decisions, so exact agreement on every
    question is not required; a low rate means a wrong prompt or model and stops the run.
    The comparison table takes L0 from these same runs (first attempt), not from the old
    benchmark, so the levels share one environment either way."""
    shutil.rmtree(smoke_dir, ignore_errors=True)
    command = vits_run(
        code,
        data_dir,
        metadata,
        commit,
        port,
        "L4",
        smoke_dir,
        ["--limit", str(n), "--fb-rounds", "0"],
    )
    subprocess.run(command, check=True, env=run_env(code, data_dir, commit), cwd=code)
    rows = [json.loads(line) for line in predictions(smoke_dir, "L4").open(encoding="utf-8")]
    if len(rows) != n:
        raise RuntimeError(f"Smoke on port {port}: {len(rows)}/{n} predictions")
    differ = [r["id"] for r in rows if r["sql_initial"].strip() != reference[r["id"]].strip()]
    agree = 1 - len(differ) / n
    log(
        f"Smoke on port {port}: {n - len(differ)}/{n} first SQL identical to the L0 benchmark"
        + (f" (differ: {differ})" if differ else "")
    )
    if agree < min_agree:
        raise RuntimeError(f"Smoke on port {port}: agreement {agree:.0%} < {min_agree:.0%}")
    return agree


def run_jobs(code, data_dir, metadata, commit, jobs, deadline_s: float, retries: int = 2):
    """jobs: list of (name, port, level, out, extra, expected). Runs in parallel; resumes
    each job up to `retries` times while predictions are missing; stops at the deadline."""
    env = run_env(code, data_dir, commit)
    start = time.monotonic()
    state = {name: {"attempt": 0, "process": None} for name, *_ in jobs}
    logs = {}
    while True:
        active = False
        for name, port, level, out, extra, expected in jobs:
            s = state[name]
            done = count_lines(predictions(out, level))
            process = s["process"]
            if process is not None and process.poll() is None:
                active = True
                continue
            if done >= expected or s["attempt"] > retries:
                continue
            if time.monotonic() - start > deadline_s:
                continue
            s["attempt"] += 1
            logs[name] = out / f"{name}.attempt{s['attempt']}.log"
            logs[name].parent.mkdir(parents=True, exist_ok=True)
            log(f"Start {name} attempt {s['attempt']} ({done}/{expected} done)")
            s["process"] = subprocess.Popen(
                vits_run(code, data_dir, metadata, commit, port, level, out, extra),
                env=env,
                cwd=code,
                stdout=logs[name].open("w"),
                stderr=subprocess.STDOUT,
            )
            active = True
        progress = ", ".join(
            f"{name} {count_lines(predictions(out, level))}/{expected}"
            for name, _, level, out, _, expected in jobs
        )
        log(f"Progress: {progress}")
        if not active:
            break
        if time.monotonic() - start > deadline_s:
            log("Soft deadline reached: stopping workers so partial results are saved")
            for s in state.values():
                if s["process"] is not None and s["process"].poll() is None:
                    s["process"].terminate()
            time.sleep(30)
            break
        time.sleep(120)
    return {name: count_lines(predictions(out, level)) for name, _, level, out, _, _ in jobs}


def merge_shards(shard_outs: list[Path], level: str, merged_out: Path) -> Path:
    """Concatenate shard predictions into one run folder scored over the full split."""
    target = predictions(merged_out, level)
    target.parent.mkdir(parents=True, exist_ok=True)
    seen = set()
    with target.open("w", encoding="utf-8") as out:
        for shard in shard_outs:
            for line in predictions(shard, level).open(encoding="utf-8"):
                row = json.loads(line)
                if row["id"] in seen:
                    raise RuntimeError(f"Duplicate id across shards: {row['id']}")
                seen.add(row["id"])
                out.write(line if line.endswith("\n") else line + "\n")
    config = json.loads(
        (predictions(shard_outs[0], level).parent / "run_config.json").read_text("utf-8")
    )
    config["shard"] = None
    config["merged_from_shards"] = [str(s) for s in shard_outs]
    (target.parent / "run_config.json").write_text(json.dumps(config, indent=2), "utf-8")
    log(f"Merged {len(seen)} predictions into {target.parent}")
    return target


def score(code, data_dir, commit, pred: Path) -> None:
    env = run_env(code, data_dir, commit)
    subprocess.run(
        [sys.executable, "-m", "vitext2sql.evaluate", str(pred)], check=True, env=env, cwd=code
    )
    subprocess.run(
        [sys.executable, "-m", "vitext2sql.analyze", str(pred)], check=True, env=env, cwd=code
    )


# ---------------------------------------------------------------- main


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--phase", choices=("L4_L3", "L1"), required=True)
    ap.add_argument("--code", type=Path, required=True, help="extracted code payload")
    ap.add_argument("--metadata", type=Path, required=True)
    ap.add_argument("--reference", type=Path, required=True, help="L0 benchmark SQL per id")
    ap.add_argument("--commit", required=True)
    ap.add_argument("--input-root", type=Path, default=Path("/kaggle/input"))
    ap.add_argument("--work", type=Path, default=Path("/kaggle/working"))
    ap.add_argument("--tmp", type=Path, default=Path("/tmp/vits-feedback"))
    ap.add_argument("--smoke", type=int, default=20)
    ap.add_argument("--smoke-min-agree", type=float, default=0.95)
    ap.add_argument("--deadline-hours", type=float, default=11.0)
    args = ap.parse_args(argv)

    if sha256(args.metadata) != "3fcee6c76b32802305d07754e987feeeb528cb87091901e217e7c3670a3f1d3f":
        raise RuntimeError("metadata.jsonl differs from the frozen SFT package")
    reference = {
        row["id"]: row["sql"] for row in map(json.loads, args.reference.open(encoding="utf-8"))
    }
    if len(reference) != DEV_SIZE:
        raise RuntimeError("L0 reference must cover the full dev split")
    adapter = find_adapter(args.input_root)
    data_dir = args.tmp / "data"
    stage_data(args.input_root, data_dir)
    snapshot = download_base(args.tmp / "hf")

    devices = gpus()
    if len(devices) != 2:
        raise RuntimeError(f"Expected two GPUs, found {devices}")
    ports = [BASE_PORT + i for i in range(2)]
    servers = []
    for device, port in zip(devices, ports, strict=True):  # one at a time: host RAM
        servers.append(
            start_server(
                args.code,
                args.tmp / f"serve-gpu{device[0]}",
                server_config(snapshot, adapter, device, port),
                port,
            )
        )
    try:
        for port in ports:
            smoke(
                args.code,
                data_dir,
                args.metadata,
                args.commit,
                port,
                reference,
                args.tmp / f"smoke-{port}",
                args.smoke,
                args.smoke_min_agree,
            )
        runs = args.work / "runs"
        deadline = args.deadline_hours * 3600
        if args.phase == "L4_L3":
            jobs = [
                ("L4", ports[0], "L4", runs, [], DEV_SIZE),
                ("L3", ports[1], "L3", runs, [], DEV_SIZE),
            ]
        else:
            jobs = [
                ("L1-shard0", ports[0], "L1", args.work / "shard0", ["--shard", "0/2"], 767),
                ("L1-shard1", ports[1], "L1", args.work / "shard1", ["--shard", "1/2"], 767),
            ]
        counts = run_jobs(args.code, data_dir, args.metadata, args.commit, jobs, deadline)
        log(f"Finished generation: {counts}")
        complete = all(counts[name] >= expected for name, *_, expected in jobs)
        if args.phase == "L1" and complete:
            merged = merge_shards([args.work / "shard0", args.work / "shard1"], "L1", runs)
            score(args.code, data_dir, args.commit, merged)
        elif args.phase == "L4_L3":
            for level in ("L4", "L3"):
                if counts[level] >= DEV_SIZE:
                    score(args.code, data_dir, args.commit, predictions(runs, level))
        torch_version = subprocess.run(  # greedy outputs depend on the torch build
            [sys.executable, "-c", "import torch; print(torch.__version__)"],
            capture_output=True,
            text=True,
        ).stdout.strip()
        summary = {
            "torch": torch_version,
            "phase": args.phase,
            "commit": args.commit,
            "counts": counts,
            "complete": complete,
            "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        (args.work / f"summary-{args.phase}.json").write_text(json.dumps(summary, indent=2))
        log(json.dumps(summary))
        if not complete:
            raise SystemExit("Some runs are incomplete; outputs kept for a resumed session")
    finally:
        for server in servers:
            server.terminate()


if __name__ == "__main__":
    main()
