"""Print Bash commands for matched vLLM evaluation, or select from complete tune results.

Both actions run locally. Generated Modal commands must be executed separately.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shlex
from pathlib import Path

from vitext2sql.training.config import SFT_MODELS

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("VITS_DATA_DIR", ROOT / "data"))
DESCRIPTIONS = DATA_DIR / "processed/vibird_sft_vi/metadata.jsonl"
STEPS = (511, 1022)


def tag(run_id, step):
    return f"sft-bf16-{run_id}-{step}"


def served_name(model, step):
    return model if step == 0 else f"{model}-sft-{step}"


def run_dir(model, run_id, step, split="tune"):
    dataset = "vibird-train.tune-vi" if split == "tune" else "vibird-dev-vi"
    return ROOT / "outputs" / dataset / model / (f"zero_shot-{tag(run_id, step)}-with-descriptions")


def evaluation_command(model, run_id, step, split):
    subset = "--split train --subset tune" if split == "tune" else "--split dev"
    return (
        f"uv run vits-run --dataset vibird {subset} --lang vi "
        f"--model {model} --served-model {served_name(model, step)} --method zero_shot "
        f"--workers 16 --eval-workers 1 --timeout none --sample-rows 0 "
        f"--column-descriptions {shlex.quote(str(DESCRIPTIONS))} "
        f"--tag {tag(run_id, step)}"
    )


def plan(model, run_id, backups, adapters, selected_step=None):
    from vitext2sql.modal_training import resolve_runtime_settings

    steps = STEPS if selected_step is None else (selected_step,)
    settings = json.loads(
        (ROOT / "notebooks/sft/configs/modal_training_runtime.json").read_text(encoding="utf-8")
    )
    settings = resolve_runtime_settings(settings, model)
    lines = [
        "# Bash commands. Execute Modal commands explicitly when ready.",
        f"export MODAL_PROFILE={shlex.quote(settings['profile'])}",
        f"export MODAL_ENVIRONMENT={shlex.quote(settings['environment'])}",
    ]
    for step in steps:
        source = f"/{run_id}/checkpoints/checkpoint-{step}"
        local = f"/tmp/vits-sft/{model}/{run_id}/checkpoint-{step}"
        lines.append(f"mkdir -p {shlex.quote(local)}")
        for name in ("adapter_config.json", "adapter_model.safetensors"):
            lines.append(
                f"modal volume get {shlex.quote(backups)} "
                f"{shlex.quote(source + '/' + name)} {shlex.quote(local + '/')}"
            )
        destination = f"/{model}/{run_id}/checkpoint-{step}"
        lines.append(
            f"modal volume put {shlex.quote(adapters)} {shlex.quote(local)} "
            f"{shlex.quote(destination)}"
        )
    modules = " ".join(
        f"{served_name(model, s)}=/adapters/{model}/{run_id}/checkpoint-{s}" for s in steps
    )
    lines.extend(
        [
            "",
            f"MODEL={model} GPU=L40S SFT_COMPARISON=1 APP_SUFFIX=sft LORA={shlex.quote(modules)} "
            "uv run --group serve modal deploy notebooks/sft/modal_apps/serve_inference.py "
            f"--profile {shlex.quote(settings['profile'])} "
            f"--env {shlex.quote(settings['environment'])}",
            "# Set LLM_BASE_URL to this deployment's /v1 endpoint and LLM_API_KEY before scoring.",
        ]
    )
    split = "tune" if selected_step is None else "dev"
    evaluation_steps = steps if split == "tune" else (0, *steps)
    lines.extend(evaluation_command(model, run_id, s, split) for s in evaluation_steps)
    return "\n".join(lines)


def summarize(model, run_id):
    from vitext2sql.data import select_examples

    rows, contracts = [], []
    for step in (0, *STEPS):
        directory = run_dir(model, run_id, step)
        if not (directory / "metrics.json").exists():
            if step == 0:
                continue
            raise ValueError(f"Missing tune evaluation for step {step}")
        run = json.loads((directory / "run_config.json").read_text(encoding="utf-8"))
        expected = {
            "dataset": "vibird",
            "split": "train",
            "subset": "tune",
            "lang": "vi",
            "model": model,
            "method": "zero_shot",
            "sample_rows": 0,
            "served_model": served_name(model, step),
            "tag": tag(run_id, step),
        }
        if any(run.get(k) != v for k, v in expected.items()) or any(
            run.get(k) is not None for k in ("limit", "shard", "shuffle")
        ):
            raise ValueError(f"Mismatched tune evaluation for step {step}")
        ids = {ex.id for ex in select_examples(run)}
        results = [
            json.loads(line)
            for line in (directory / "results.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        metrics = json.loads((directory / "metrics.json").read_text(encoding="utf-8"))
        if (
            len(ids) != 551
            or len(results) != 551
            or {r["id"] for r in results} != ids
            or metrics["n"] != 551
            or metrics.get("missing_predictions") != 0
            or "sql_timeout_s" not in metrics
            or metrics["sql_timeout_s"] is not None
        ):
            raise ValueError(f"Incomplete tune evaluation for step {step}")
        if metrics.get("gold_errors", 0):
            raise ValueError(f"Gold SQL errors for step {step}; inspect execution before selection")
        flags = []
        for row in results:
            # evaluate_file writes 'correct'; accept the older 'ex' field only
            # when it agrees with the native field if both are present.
            flag = row.get("correct", row.get("ex"))
            if type(flag) is not bool or (
                "correct" in row and "ex" in row and row["correct"] != row["ex"]
            ):
                raise ValueError(f"Invalid correctness flag for step {step}")
            flags.append(flag)
        correct = sum(flags)
        reported = metrics["ex"]
        if (
            isinstance(reported, bool)
            or not isinstance(reported, (int, float))
            or not math.isfinite(reported)
            # The production evaluator rounds percentages to two decimals.
            or not math.isclose(reported, 100 * correct / 551, rel_tol=0, abs_tol=0.005000001)
        ):
            raise ValueError(f"Inconsistent EX for step {step}")
        contract = tuple(
            run.get(k) for k in ("column_descriptions_prompt_sha256", "prompt_contract_sha256")
        )
        if not all(contract):
            raise ValueError("Missing prompt provenance")
        contracts.append(contract)
        rows.append({"step": step, "ex": metrics["ex"], "correct": correct, "n": 551})
    if len(set(contracts)) != 1:
        raise ValueError("Tune runs used different prompts")
    best = max(
        (row for row in rows if row["step"] in STEPS), key=lambda r: (r["correct"], -r["step"])
    )
    return {
        "model": model,
        "run_id": run_id,
        "rows": rows,
        "selected_step": best["step"],
        "rule": "highest tune EX; tie -> earlier checkpoint",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "summarize"))
    parser.add_argument("--model", required=True, choices=tuple(SFT_MODELS))
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--backups", default="vits-sft-backups")
    parser.add_argument("--adapters", default="vits-adapters")
    parser.add_argument(
        "--selected-step",
        type=int,
        choices=STEPS,
        help="print dev commands after selecting on tune",
    )
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]{8}T[0-9]{12}Z-[0-9a-f]{32}", args.run_id):
        parser.error("Use the training artifact's complete run ID")
    if args.action == "summarize" and args.selected_step is not None:
        parser.error("--selected-step applies to plan only")
    if args.action == "plan":
        print(plan(args.model, args.run_id, args.backups, args.adapters, args.selected_step))
    else:
        print(json.dumps(summarize(args.model, args.run_id), indent=2))


if __name__ == "__main__":
    main()
