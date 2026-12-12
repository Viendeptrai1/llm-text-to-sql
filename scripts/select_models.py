"""Serve each model with vLLM and run a method on the tune subsets.

    uv run python scripts/select_models.py --gpu l4 [--models a b ...] [--vllm /path/to/vllm]

    # final runs on the reporting sets, several methods per served model:
    uv run python scripts/select_models.py --models qwen2.5-coder-7b \
        --sets vibird:dev --runs final.jsonl \
        --variant "" "--method zero_shot --lang vi" --variant "" "--method zero_shot --lang en"

    # execution feedback, one or more variants per model (TAG and vits-run flags):
    uv run python scripts/select_models.py --models qwen2.5-coder-7b --method exec_feedback \
        --variant always-hints-rows5-r4 "--fb-trigger always --fb-rows 5 --fb-rounds 4" \
        --runs feedback.jsonl

Default (model selection): Vietnamese zero-shot, results in outputs/model_selection/runs-vi.jsonl.
This is separate from the historical runs.jsonl and English runs-en.jsonl.
Pass --lang en for an explicit English comparison.

For each model (default: every model in configs/model_registry.yaml, in file order):

    1. start `vllm serve` (scripts/vllm_cmd.py) and wait until it answers
    2. run `vits-run --method zero_shot --split train --subset tune` on each dataset
    3. stop the server and delete the downloaded weights (disk)

One line per (model, dataset) goes to the selection results file with the
EX numbers, token counts, latencies and wall-clock times; a model that fails to
start gets a line with its error. Models already listed there are skipped, so
the script can be re-run after an interruption. Server logs are kept in
outputs/model_selection/logs-<lang>/.

Only train data is used (the tune subsets); dev and test stay untouched.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import signal
import statistics
import subprocess
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import yaml  # noqa: E402
from vllm_cmd import PORT, command  # noqa: E402

from vitext2sql.llm import load_model_config  # noqa: E402
from vitext2sql.run import output_dir  # noqa: E402
from vitext2sql.run import parse_args as parse_run_args  # noqa: E402

OUT = ROOT / "outputs" / "model_selection"
DEFAULT_SETS = ("vibird:train:tune",)  # dataset:split[:subset]
STARTUP_TIMEOUT = 45 * 60
LOG_PATTERNS = re.compile(
    r"(downloading weights|Loading weights took|Model loading took|KV cache|"
    r"Maximum concurrency|torch.compile|CUDA graph|Graph capturing|Error|error:)",
    re.I,
)


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def ready() -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/v1/models", timeout=5) as r:
            return r.status == 200
    except OSError:
        return False


def start_server(model: str, gpu: str, vllm: str, log_path: Path):
    cmd = command(model, gpu)
    cmd[0] = vllm
    log = open(log_path, "w")  # noqa: SIM115 - closed in stop_server
    log.write(" ".join(cmd) + "\n")
    log.flush()
    proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    t0 = time.monotonic()
    while time.monotonic() - t0 < STARTUP_TIMEOUT:
        if proc.poll() is not None:
            return proc, log, None, f"vllm exited with code {proc.returncode}"
        if ready():
            return proc, log, round(time.monotonic() - t0, 1), None
        time.sleep(5)
    return proc, log, None, "startup timeout"


def stop_server(proc, log) -> None:
    if proc.poll() is None:
        os.killpg(proc.pid, signal.SIGTERM)
        try:
            proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
    log.close()
    time.sleep(5)  # let the GPU memory go


def hub_dir() -> Path:
    return Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub"


def prune_shared_blobs(hub: Path, min_age: float = 600) -> float:
    """Delete files in hub/blobs that no model folder links to any more; returns GB.

    Recent huggingface_hub keeps the weights in one shared hub/blobs/ folder and
    only symlinks them from models--*/, so removing a model folder frees nothing
    by itself. Files younger than `min_age` seconds are kept: a download in
    progress has its blob before its symlink.
    """
    shared = hub / "blobs"
    if not shared.is_dir():
        return 0.0
    used = {os.path.realpath(p) for p in hub.glob("models--*/**/*") if p.is_symlink()}
    freed = 0
    for blob in shared.rglob("*"):
        if blob.is_file() and not blob.name.startswith(".") and str(blob.resolve()) not in used:
            if time.time() - blob.stat().st_mtime >= min_age:
                freed += blob.stat().st_size
                blob.unlink()
    return freed / 1e9


def delete_weights(hf_id: str) -> None:
    hub = hub_dir()
    shutil.rmtree(hub / f"models--{hf_id.replace('/', '--')}", ignore_errors=True)
    prune_shared_blobs(hub, min_age=0)


def log_facts(log_path: Path) -> list[str]:
    lines = log_path.read_text(errors="replace").splitlines()
    return [ln[-300:] for ln in lines if LOG_PATTERNS.search(ln)][-25:]


def run_dataset(
    model: str,
    target: str,
    workers: int,
    method: str = "zero_shot",
    tag: str = "",
    extra=(),
    *,
    lang: str = "vi",
) -> dict:
    dataset, split, *rest = target.split(":")
    subset = rest[0] if rest else None
    cmd = [
        "vits-run", "--dataset", dataset, "--split", split,
        *(["--subset", subset] if subset else []),
        "--model", model, "--method", method, "--lang", lang,
        "--base-url", f"http://127.0.0.1:{PORT}/v1", "--workers", str(workers),
        *(["--tag", tag] if tag else []), *extra,
    ]  # fmt: skip
    cfg = parse_run_args(cmd[1:])
    t0 = time.monotonic()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    wall = round(time.monotonic() - t0, 1)
    out_dir = output_dir(cfg).resolve()
    logged_path = out_dir.relative_to(ROOT) if out_dir.is_relative_to(ROOT) else out_dir
    row = {"dataset": cfg.dataset, "split": cfg.split, "subset": cfg.subset, "lang": cfg.lang,
           "method": cfg.method, "tag": cfg.tag or "", "out_dir": str(logged_path),
           "wall_seconds": wall, "returncode": proc.returncode}  # fmt: skip
    if proc.returncode != 0 or not (out_dir / "metrics.json").exists():
        row["error"] = (proc.stdout + proc.stderr)[-2000:]
        return row

    metrics = json.loads((out_dir / "metrics.json").read_text())
    invocation = json.loads((out_dir / "run_config.json").read_text())["invocations"][-1]
    preds = [json.loads(x) for x in (out_dir / "predictions.jsonl").read_text().splitlines() if x]
    calls = [c for p in preds for c in p.get("calls", [])]
    secs = [c["seconds"] for c in calls]
    ptoks = [c["prompt_tokens"] or 0 for c in calls]
    ctoks = [c["completion_tokens"] or 0 for c in calls]
    gen = invocation.get("generate_seconds")
    row |= {
        "n": metrics["n"],
        "ex": metrics["ex"],
        "executable": metrics["executable"],
        "timeouts": metrics["timeouts"],
        "gold_errors": metrics["gold_errors"],
        "missing_predictions": metrics.get("missing_predictions", 0),
        "empty_sql": sum(not p["sql"].strip() for p in preds),
        "truncated": sum(c.get("finish_reason") == "length" for c in calls),
        "breakdown": metrics.get("breakdown", {}),
        "generate_seconds": gen,
        "evaluate_seconds": invocation.get("evaluate_seconds"),
        "prompt_tokens": sum(ptoks),
        "completion_tokens": sum(ctoks),
        "max_prompt_tokens": max(ptoks, default=0),
        "mean_completion_tokens": round(statistics.mean(ctoks), 1) if ctoks else None,
        "latency_p50": round(statistics.median(secs), 2) if secs else None,
        "latency_p90": round(sorted(secs)[int(0.9 * (len(secs) - 1))], 2) if secs else None,
        "output_tok_per_s": round(sum(ctoks) / gen, 1) if gen else None,
        "total_tok_per_s": round((sum(ptoks) + sum(ctoks)) / gen, 1) if gen else None,
        "examples_per_min": round(60 * len(preds) / gen, 1) if gen else None,
        "calls_per_example": round(len(calls) / len(preds), 3) if preds else None,
    }
    return row


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--gpu", default="l4")
    ap.add_argument("--models", nargs="+")
    ap.add_argument("--vllm", default="vllm", help="path to the vllm executable")
    ap.add_argument("--workers", type=int, default=64)
    ap.add_argument("--keep-weights", action="store_true")
    ap.add_argument("--method", default="zero_shot")
    ap.add_argument("--lang", default="vi", choices=("vi", "en"), help="question language (vi)")
    ap.add_argument(
        "--variant", nargs=2, action="append", metavar=("TAG", "ARGS"),
        help="output tag and extra vits-run flags (repeatable); default: one untagged run",
    )  # fmt: skip
    ap.add_argument(
        "--runs", help="results file in outputs/model_selection (default: runs-<lang>.jsonl)"
    )
    ap.add_argument(
        "--sets", nargs="+", default=list(DEFAULT_SETS),
        help="dataset:split[:subset] to run, e.g. vibird:dev",
    )  # fmt: skip
    args = ap.parse_args()
    variants = [(tag, shlex.split(extra)) for tag, extra in args.variant or [("", "")]]

    registry_path = ROOT / "notebooks/sft/configs/model_registry.yaml"
    registry = yaml.safe_load(registry_path.read_text())["models"]
    models = args.models or list(registry)
    logs_dir = OUT / f"logs-{args.lang}"
    logs_dir.mkdir(parents=True, exist_ok=True)
    runs_path = OUT / (args.runs or f"runs-{args.lang}.jsonl")
    done = set()
    if runs_path.exists():
        done = {json.loads(x)["model"] for x in runs_path.read_text().splitlines() if x}

    for model in models:
        if model in done:
            print(f"[{now()}] {model}: already done, skipping", flush=True)
            continue
        entry = load_model_config(model)
        log_path = logs_dir / f"{model}.log"
        print(f"[{now()}] {model}: starting vLLM", flush=True)
        proc, log, startup, error = start_server(model, args.gpu, args.vllm, log_path)
        base = {"model": model, "hf_id": entry["hf_id"], "revision": entry.get("revision"),
                "gpu": args.gpu, "max_model_len": entry["max_model_len"],
                "started_at": now(), "startup_seconds": startup}  # fmt: skip
        rows = []
        if error:
            print(f"[{now()}] {model}: FAILED to start ({error})", flush=True)
            rows.append(base | {"dataset": None, "error": error})
        else:
            print(f"[{now()}] {model}: ready after {startup} s", flush=True)
            for tag, extra in variants:
                for target in args.sets:
                    row = run_dataset(
                        model, target, args.workers, args.method, tag, extra, lang=args.lang
                    )
                    rows.append(base | row)
                    print(
                        f"[{now()}] {model} {row['method']}{'-' + tag if tag else ''} "
                        f"{row['lang']} {target}: EX={row.get('ex')} "
                        f"calls/ex={row.get('calls_per_example')} "
                        f"gen={row.get('generate_seconds')}s err={row.get('error', '')[:200]}",
                        flush=True,
                    )
        stop_server(proc, log)
        facts = log_facts(log_path)
        with open(runs_path, "a") as f:
            for row in rows:
                f.write(json.dumps(row | {"server_log": facts}, ensure_ascii=False) + "\n")
        if not args.keep_weights:
            delete_weights(entry["hf_id"])
    print(f"[{now()}] all done", flush=True)


if __name__ == "__main__":
    main()
