"""Read-only local progress monitor for base/SFT dev generation and EX scoring."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from notebooks.sft.shared.watch_ex import read_json, read_rows  # noqa: E402
from scripts.select_sft_checkpoint import run_dir  # noqa: E402


def snapshot(model):
    folder = ROOT / "outputs/training/notebook_sessions" / model
    session = read_json(folder / "session.json")
    status = read_json(folder / "dev_status.json")
    run_id, step = session.get("run_id"), session.get("selected_step")
    lines = [
        f"{model} | {status.get('stage', 'chua chay')} | account={status.get('profile', '--')}"
    ]
    for number in (0, step):
        if not run_id or number is None:
            continue
        directory = run_dir(model, run_id, number, "dev")
        predictions = read_rows(directory / "predictions.jsonl")
        results = read_rows(directory / "results.jsonl")
        metrics = read_json(directory / "metrics.json")
        valid = len(predictions) == len(results) == metrics.get("n") == 1534
        valid = valid and metrics.get("missing_predictions") == metrics.get("gold_errors") == 0
        valid = valid and "sql_timeout_s" in metrics and metrics["sql_timeout_s"] is None
        label = "Base" if number == 0 else f"SFT checkpoint {number}"
        ex = f"{metrics['ex']:.2f}%" if valid else "chua co EX hop le"
        lines.append(f"  {label}: SQL {len(predictions)}/1534 | cham {len(results)}/1534 | EX {ex}")
        if metrics.get("gold_errors"):
            lines.append(f"    SQL chuan loi/timeout: {metrics['gold_errors']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("gemma-4-e4b", "qwen2.5-coder-7b"))
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    models = [args.model] if args.model else ["gemma-4-e4b", "qwen2.5-coder-7b"]
    previous = None
    print(
        "DEV: chi doc file local; Ctrl+C khong dung job. EX chi hien khi du 1534 cau, gold hop le."
    )
    while True:
        value = "\n".join(snapshot(model) for model in models)
        if value != previous:
            print(value, flush=True)
            previous = value
        if args.once:
            break
        time.sleep(2)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
