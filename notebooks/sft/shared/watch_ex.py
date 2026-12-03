"""Watch local EX-tune artifacts. Read-only; never starts inference or training."""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
from notebooks.sft.shared.watch_sft import jsonl  # noqa: E402

MODELS = ("gemma-4-e4b", "qwen2.5-coder-7b")


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def read_rows(path):
    try:
        return {row["id"]: row for row in jsonl(path.read_bytes())}
    except FileNotFoundError:
        return {}


def inspect_model(repo, model):
    session_dir = repo / "outputs/training/notebook_sessions" / model
    state = read_json(session_dir / "session.json")
    control = read_json(session_dir / "orchestration.json")
    run_id = state.get("run_id", "")
    rows = []
    for step in (511, 1022):
        directory = (
            repo
            / "outputs/vibird-train.tune-vi"
            / model
            / (f"zero_shot-sft-bf16-{run_id}-{step}-with-descriptions")
        )
        predictions = read_rows(directory / "predictions.jsonl") if run_id else {}
        results = read_rows(directory / "results.jsonl") if run_id else {}
        metrics = read_json(directory / "metrics.json") if run_id else {}
        complete = (
            len(predictions) == len(results) == 551
            and metrics.get("n") == 551
            and metrics.get("missing_predictions") == 0
        )
        rows.append(
            {
                "step": step,
                "generated": len(predictions),
                "scored": len(results),
                "correct": sum(row.get("correct") is True for row in results.values()),
                "ex": metrics.get("ex") if complete else None,
            }
        )
    return {
        "model": model,
        "run_id": run_id,
        "stage": control.get("stage", "unknown"),
        "error_type": control.get("error_type"),
        "selected": state.get("selected_step"),
        "rows": rows,
    }


def render(model):
    lines = [
        f"{model['model']} | stage={model['stage']} | run={model['run_id'] or 'cho result'}",
        "Checkpoint    SQL da sinh     Da cham SQL     Dung       EX (du 551 cau)",
    ]
    for row in model["rows"]:
        ex = f"{row['ex']:.2f}%" if row["ex"] is not None else "Chua co EX hoan tat"
        correct = str(row["correct"]) if row["scored"] else "--"
        lines.append(
            f"{row['step']:>8}      {row['generated']:>3}/551          "
            f"{row['scored']:>3}/551       {correct:>4}       {ex}"
        )
    if model["selected"]:
        lines.append(f"Checkpoint da chon: {model['selected']}")
    if model["stage"] == "failed":
        lines.append(
            f"Dieu phoi bi loi ({model['error_type']}); xem orchestration.log de khoi phuc."
        )
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS, help="Default: watch both models")
    parser.add_argument("--interval", type=float, default=2)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args(argv)
    if not math.isfinite(args.interval) or args.interval < 0.5:
        parser.error("--interval must be at least 0.5 seconds")
    models = (args.model,) if args.model else MODELS
    print("EX TUNE: chi theo doi, khong tao job. Ctrl+C chi dung monitor.", flush=True)
    print("SQL da sinh khac voi EX. EX chi hien khi du 551 prediction va ket qua cham.", flush=True)
    print(
        "Runner hien ghi results/metrics sau luot thuc thi; cot da cham co the cap nhat mot dot.",
        flush=True,
    )
    previous = None
    while True:
        data = [inspect_model(REPO, model) for model in models]
        if data != previous:
            print(f"\n[{datetime.now().astimezone():%Y-%m-%d %H:%M:%S %Z}]", flush=True)
            for model in data:
                print(render(model), flush=True)
            previous = data
        if args.once:
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nDa dung monitor; khong gui lenh dung inference.")
