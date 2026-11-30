"""Choose the SFT checkpoint by EX on the tune split, served by vLLM like the base models.

The training run backs up every saved checkpoint (every 50 updates by default) to the
backup volume, so checkpoints can be compared after training at no training cost.
This script does not call Modal: `plan` prints the commands, `summarize` reads the
tune runs they produce and applies the selection rule (highest tune EX; on a tie the
earlier checkpoint). The test set is never read.

    uv run python scripts/select_sft_checkpoint.py plan --run-id <run> --steps 128,256,...
    uv run python scripts/select_sft_checkpoint.py summarize --steps 128,256,...
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = "qwen2.5-coder-7b"
ADAPTER_FILES = ("adapter_config.json", "adapter_model.safetensors")
TAG = "sft-bf16-{step}"
# The data directory may live outside the checkout (VITS_DATA_DIR), as in vitext2sql.data.
DATA_DIR = Path(os.environ.get("VITS_DATA_DIR", ROOT / "data"))
DESCRIPTIONS = DATA_DIR / "processed/vibird_sft_vi/metadata.jsonl"


def served_name(step: int) -> str:
    return f"{MODEL}-sft-{step}"


def run_dir(step: int) -> Path:
    tag = TAG.format(step=step)
    return ROOT / f"outputs/vibird-train.tune-vi/{MODEL}/zero_shot-{tag}-with-descriptions"


def plan(run_id: str, steps: list[int], backups: str, adapters: str) -> str:
    q = shlex.quote
    lines = ["# 1. Copy the adapter files of each checkpoint into the serving volume."]
    for step in steps:
        source = f"/{run_id}/checkpoints/checkpoint-{step}"
        local = f"/tmp/vits-sft/{run_id}/checkpoint-{step}"
        lines.append(f"mkdir -p {q(local)}")
        for name in ADAPTER_FILES:
            lines.append(f"modal volume get {backups} {q(source + '/' + name)} {q(local + '/')}")
        lines.append(f"modal volume put {adapters} {q(local)} {q(f'/{run_id}/checkpoint-{step}')}")
    modules = " ".join(f"{served_name(s)}=/adapters/{run_id}/checkpoint-{s}" for s in steps)
    lines += [
        "",
        "# 2. Serve the bf16 base with every adapter (one L40S session).",
        f"MODEL={MODEL} GPU=L40S APP_SUFFIX=sft LORA={q(modules)} \\",
        "  uv run --group serve modal deploy modal_apps/serve_vllm.py",
        "",
        "# 3. Zero-shot EX on tune for each checkpoint (input D, 30 s SQL limit).",
    ]
    for step in steps:
        lines.append(
            f"uv run vits-run --dataset vibird --split train --subset tune --lang vi "
            f"--model {MODEL} --served-model {served_name(step)} --method zero_shot "
            f"--workers 64 --timeout 30 --column-descriptions {q(str(DESCRIPTIONS))} "
            f"--tag {TAG.format(step=step)}"
        )
    lines += [
        "",
        "# 4. uv run python scripts/select_sft_checkpoint.py summarize --steps "
        + ",".join(map(str, steps)),
    ]
    return "\n".join(lines)


def summarize(steps: list[int]) -> dict:
    rows = []
    for step in steps:
        metrics = run_dir(step) / "metrics.json"
        if not metrics.exists():
            rows.append({"step": step, "ex": None})
            continue
        m = json.loads(metrics.read_text(encoding="utf-8"))
        rows.append({"step": step, "ex": m["ex"], "soft_f1": m.get("soft_f1"), "n": m["n"]})
    done = [r for r in rows if r["ex"] is not None]
    best = max(done, key=lambda r: (r["ex"], -r["step"])) if done else None
    return {
        "rows": rows,
        "selected_step": best["step"] if best else None,
        "rule": "highest tune EX; tie -> earlier checkpoint",
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="action", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--run-id", required=True)
    p.add_argument("--steps", required=True)
    p.add_argument("--backups", default="vits-sft-backups")
    p.add_argument("--adapters", default="vits-adapters")
    s = sub.add_parser("summarize")
    s.add_argument("--steps", required=True)
    args = ap.parse_args()
    steps = sorted({int(x) for x in args.steps.split(",")})
    if args.action == "plan":
        print(plan(args.run_id, steps, args.backups, args.adapters))
    else:
        result = summarize(steps)
        for r in result["rows"]:
            print(f"checkpoint-{r['step']:>5}: EX {r['ex']}  Soft F1 {r.get('soft_f1')}")
        print(f"selected: checkpoint-{result['selected_step']} ({result['rule']})")


if __name__ == "__main__":
    main()
