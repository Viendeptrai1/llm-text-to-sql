"""Read Modal training logs in a terminal. No deployment or GPU job is created."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from notebooks.sft.shared.notebook_workflow import settings  # noqa: E402
from scripts.modal_train_job import _client  # noqa: E402

MODELS = ("gemma-4-e4b", "qwen2.5-coder-7b")
RUN_ID = re.compile(r"[0-9]{8}T[0-9]{12}Z-[0-9a-f]{32}\Z")


def jsonl(contents):
    if not contents:
        return []
    text = contents.decode("utf-8")
    lines = text.splitlines()
    rows = []
    for index, line in enumerate(lines):
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                if index != len(lines) - 1 or text.endswith("\n"):
                    raise
    return rows


def discover_run(volume, read, model, session, requested=None):
    prefix = f"training/vibird-vi/{model}"
    explicit = requested or session.get("run_id")
    names = (
        [explicit]
        if explicit
        else sorted(
            (Path(entry.path).name for entry in volume.iterdir("/" + prefix, recursive=False)),
            reverse=True,
        )
    )
    for name in names:
        if not RUN_ID.fullmatch(name):
            raise ValueError("Invalid run ID")
        raw = read(f"/{prefix}/{name}/run.json")
        if raw is None:
            continue
        run = json.loads(raw)
        if run["config"]["model"]["key"] != model:
            raise ValueError("Run belongs to another model")
        if not explicit and (
            not session.get("prepared_commit")
            or run["code"]["git_commit"] != session["prepared_commit"]
            or run["data"].get("manifest_sha256") != session.get("snapshot")
            or name in {row["run_id"] for row in session.get("previous_runs", [])}
        ):
            continue
        return run, f"/{prefix}/{name}"
    return None, None


def snapshot(volume, read, run, prefix, cache=None):
    attempts = sorted(
        (Path(entry.path).name for entry in volume.iterdir(prefix + "/attempts", recursive=False)),
        reverse=True,
    )
    if not attempts:
        return {"run": run, "steps": [], "evaluations": [], "events": [], "attempt": None}
    attempt = attempts[0]
    if not RUN_ID.fullmatch(attempt):
        raise ValueError("Invalid attempt ID")
    base = f"{prefix}/attempts/{attempt}"
    names = ("steps.jsonl", "eval_loss.jsonl", "events.jsonl")

    def fetch(name):
        path = f"{base}/{name}"
        signature = signatures.get(path)
        if cache is not None and signature is not None and cache.get(path, (None,))[0] == signature:
            return cache[path][1]
        raw = read(path)
        parsed = jsonl(raw)
        # A listing may become visible before file contents; retry missing reads.
        if cache is not None and signature is not None and raw is not None:
            cache[path] = signature, parsed
        return parsed

    signatures = {}
    if cache is not None:
        for entry in volume.iterdir(base, recursive=False):
            if hasattr(entry, "size") and hasattr(entry, "mtime"):
                signatures["/" + entry.path.strip("/")] = (entry.size, entry.mtime)
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(fetch, names))
    return dict(
        run=run, attempt=attempt, steps=records[0], evaluations=records[1], events=records[2]
    )


def render(data, now=None):
    now = now or datetime.now(UTC)
    run, steps, evaluations, events = (
        data[key] for key in ("run", "steps", "evaluations", "events")
    )
    config = run["config"]
    schedule, train = config["schedule"], config["training"]
    total = schedule["total_optimizer_updates"]
    per_epoch = schedule["optimizer_updates_per_epoch"]
    terminal = next(
        (
            row
            for row in reversed(events)
            if row.get("event")
            in {
                "training_completed",
                "training_finished",
                "training_failed",
                "training_interrupted",
                "attempt_failed",
            }
        ),
        {},
    )
    pending = []
    for row in events:
        if row.get("event") == "phase_started":
            pending.append(row["phase"])
        elif row.get("event") == "phase_finished" and row["phase"] in pending:
            pending.remove(row["phase"])
    status = (
        terminal.get("status")
        or terminal.get("event")
        or (
            f"{pending[-1]} (dang xu ly)"
            if pending
            else "Dang train / cho log moi"
            if steps
            else "Dang khoi tao / cho log moi"
        )
    )
    lines = [
        f"SFT {config['model']['key']} | {now.astimezone():%Y-%m-%d %H:%M:%S %Z}",
        f"Run: {run['run_id']}",
        f"Attempt: {data['attempt']}",
        f"Trang thai: {status}",
    ]
    if steps:
        last = steps[-1]
        epoch = last["epoch_index"]
        step = last["global_step"]
        age = max(
            0, (now - datetime.fromisoformat(last["utc"].replace("Z", "+00:00"))).total_seconds()
        )
        lines += [
            f"Epoch: {epoch + 1}/{train['num_train_epochs']} | "
            f"Epoch da xong: {step // per_epoch}/{train['num_train_epochs']}",
            f"Optimizer step: {step}/{total} ({100 * step / total:.1f}%) | "
            f"Batch cap nhat trong epoch: {step - epoch * per_epoch}/{per_epoch}",
            f"Microbatch da xong trong epoch: {last['next_batch_index']}/"
            f"{schedule['microsteps_per_epoch']} | Mau da qua (tinh ca lap epoch): "
            f"{last['samples_completed']}/{schedule['train_samples'] * train['num_train_epochs']}",
            f"Train loss: {last['train_loss']:.6f} | LR: {last['learning_rate_used']:.3e} | "
            f"Grad norm: {last['grad_norm_pre_clip']:.4f}",
            f"Update vua ghi: {last['samples']} mau / {last['microbatches']} microbatch | "
            f"{last['supervised_tokens']} token dap an | {last['step_time_s']:.1f} giay/update",
            f"Log gan nhat: {last['utc']} | Cach hien tai: {age:.0f} giay",
        ]
        peak = last.get("gpu_peak_allocated_bytes")
        if peak is not None:
            lines.append(f"Peak VRAM cua update: {peak / 1024**3:.2f} GiB")
        lines += ["", "Cac update gan nhat:", "  Step    Epoch     Train loss       LR"]
        lines += [
            f"  {row['global_step']:4d}    {row['epoch']:.3f}     "
            f"{row['train_loss']:.6f}     {row['learning_rate_used']:.3e}"
            for row in steps[-8:]
        ]
    else:
        lines.append("Chua co update duoc ghi trong attempt nay (load model / tune loss / resume).")
    if evaluations:
        last_eval = evaluations[-1]
        lines.append(
            f"\nTune loss gan nhat: {last_eval['eval_loss']:.6f} "
            f"tai step {last_eval['global_step']} | n={last_eval['n']} | {last_eval['reason']}"
        )
    else:
        lines.append("\nTune loss: chua co log.")
    lines += [
        "",
        "So lieu la update DA HOAN TAT, khong phai microbatch dang chay tren GPU.",
        "Doc volume: log co the tre ~10 update (vai phut), hoac lau hon khi eval/save.",
        "Ctrl+C chi dung theo doi; job train tren Modal van tiep tuc.",
    ]
    return "\n".join(lines)


class LiveUpdates:
    """Print initial context, then each newly visible record exactly once."""

    def __init__(self):
        self.identity = None
        self.counts = (0, 0, 0)

    def update(self, data):
        identity = data["run"]["run_id"], data["attempt"]
        groups = [data[key] for key in ("steps", "evaluations", "events")]
        counts = tuple(len(rows) for rows in groups)
        if identity != self.identity or any(
            a < b for a, b in zip(counts, self.counts, strict=True)
        ):
            self.identity, self.counts = identity, counts
            return [render(data), "\n--- LIVE: chi in khi co du lieu moi ---"]
        updates = []
        schedule = data["run"]["config"]["schedule"]
        for row in groups[0][self.counts[0] :]:
            step, epoch = row["global_step"], row["epoch_index"]
            updates.append(
                (
                    row["utc"],
                    f"[{row['utc']}] STEP {step}/{schedule['total_optimizer_updates']} | "
                    f"epoch {row['epoch']:.3f} | "
                    f"batch {step - epoch * schedule['optimizer_updates_per_epoch']}/"
                    f"{schedule['optimizer_updates_per_epoch']} | "
                    f"microbatch {row['next_batch_index']}/{schedule['microsteps_per_epoch']} | "
                    f"loss {row['train_loss']:.6f} | LR {row['learning_rate_used']:.3e} | "
                    f"{row['step_time_s']:.1f}s",
                )
            )
        for row in groups[1][self.counts[1] :]:
            updates.append(
                (
                    row["utc"],
                    f"[{row['utc']}] TUNE LOSS {row['eval_loss']:.6f} | "
                    f"step {row['global_step']} | n={row['n']} | {row['reason']}",
                )
            )
        visible = {
            "phase_started",
            "phase_finished",
            "checkpoint_saved",
            "training_started",
            "training_completed",
            "training_finished",
            "training_failed",
            "training_interrupted",
            "attempt_failed",
            "attempt_closed",
        }
        for row in groups[2][self.counts[2] :]:
            if row.get("event") in visible:
                details = " | ".join(
                    f"{key}={row[key]}"
                    for key in ("phase", "status", "global_step", "checkpoint", "error_type")
                    if key in row
                )
                updates.append((row["utc"], f"[{row['utc']}] {row['event']} | {details}"))
        self.counts = counts
        return [message for _, message in sorted(updates, key=lambda item: item[0])]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS, default=MODELS[0])
    parser.add_argument("--interval", type=float, default=1)
    parser.add_argument("--run-id", help="Pin one run; by default follow the current local session")
    parser.add_argument("--once", action="store_true", help="Print a snapshot and exit")
    parser.add_argument("--no-clear", action="store_true")
    parser.add_argument("--dashboard", action="store_true", help="Show full snapshots on changes")
    args = parser.parse_args(argv)
    if not math.isfinite(args.interval) or args.interval < 0.5:
        parser.error("--interval must be at least 0.5 seconds")
    if args.run_id and not RUN_ID.fullmatch(args.run_id):
        parser.error("--run-id is not a valid training run ID")
    cfg = settings(REPO, args.model)
    modal = _client(cfg)
    volume = modal.Volume.from_name(cfg["volumes"]["outputs"], environment_name=cfg["environment"])

    def read(path):
        try:
            return b"".join(volume.read_file(path))
        except (FileNotFoundError, modal.exception.NotFoundError):
            return None

    cached, prefix, call = None, None, None
    live, log_cache = LiveUpdates(), {}
    last_notice = None
    while True:
        try:
            path = REPO / "outputs/training/notebook_sessions" / args.model / "session.json"
            session = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            if session.get("profile", cfg["profile"]) != cfg["profile"]:
                raise ValueError("Session belongs to another profile")
            if session.get("environment", cfg["environment"]) != cfg["environment"]:
                raise ValueError("Session belongs to another environment")
            if cached is None or call != session.get("train_call_id"):
                cached, prefix = discover_run(volume, read, args.model, session, args.run_id)
                call = session.get("train_call_id")
            if cached is None:
                output = "Chua tim thay run cho session hien tai; dang cho Modal ghi metadata."
                if output != last_notice:
                    print(output, flush=True)
                last_notice = output
            else:
                data = snapshot(
                    volume, read, cached, prefix, cache=None if args.once else log_cache
                )
                messages = live.update(data)
                if messages and (args.dashboard or args.once):
                    if sys.stdout.isatty() and not args.no_clear and not args.once:
                        print("\033[2J\033[H", end="")
                    messages = [render(data)]
                if last_notice is not None:
                    print("Da ket noi duoc log Modal.", flush=True)
                for message in messages:
                    print(message, flush=True)
                last_notice = None
        except (FileNotFoundError, modal.exception.NotFoundError):
            notice = "Dang cho Modal ghi thu muc run/attempt; chua co log de hien thi."
            if notice != last_notice:
                print(notice, flush=True)
            last_notice = notice
        except Exception as exc:
            notice = f"Khong doc duoc log ({type(exc).__name__}); job train khong bi thay doi."
            if notice != last_notice:
                print(notice, flush=True)
            last_notice = notice
            if args.once:
                return 1
        if args.once:
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nDa dung theo doi. Khong gui lenh dung training.")
