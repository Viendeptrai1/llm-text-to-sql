"""Export a compact, reproducible notebook dataset from the saved SFT artifacts."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRAINING = ROOT / "outputs/training"
OUTPUT = ROOT / "notebooks/11_ket_qua_sft/data/sft_report.json"
MODELS = {"qwen2.5-coder-7b": "Qwen2.5-Coder-7B", "gemma-4-e4b": "Gemma 4 E4B"}


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def read_columns(path: Path, columns: dict) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return [
            {key: cast(row[key]) for key, cast in columns.items()} for row in csv.DictReader(stream)
        ]


def load_training(model: str) -> dict:
    session_dir = TRAINING / "notebook_sessions" / model
    session = read(session_dir / "session.json")
    index = read(session_dir / "training_artifact_index.json")
    selection = read(session_dir / "selection.json")
    run_id = session["run_id"]
    if run_id != index["run_id"] or run_id != selection["run_id"]:
        raise ValueError(f"Artifacts refer to different runs for {model}")
    if session["selected_step"] != selection["selected_step"]:
        raise ValueError(f"Selected checkpoint changed for {model}")
    run = session_dir / run_id
    cfg = read(run / "run.json")["config"]
    attempt = run / "attempts" / index["attempt_id"]
    summary = read(attempt / "summary.json")
    train_csv, tune_csv = attempt / "train_metrics.csv", attempt / "tune_loss.csv"
    train = read_columns(
        train_csv,
        {"global_step": int, "train_loss": float, "loss_sum": float, "supervised_tokens": int},
    )
    tune = read_columns(tune_csv, {"global_step": int, "eval_loss": float, "n": int})
    total = cfg["schedule"]["total_optimizer_updates"]
    if (
        summary["status"] != "completed"
        or [row["global_step"] for row in train] != list(range(1, total + 1))
        or len(tune) != summary["tune_loss_evaluations"]
        or tune[0]["global_step"] != 0
        or tune[-1]["global_step"] != total
        or any(row["n"] != 551 for row in tune)
    ):
        raise ValueError(f"Incomplete training or tune logs for {model}")
    return {
        "model": MODELS[model],
        "model_revision": cfg["model"]["revision"],
        "run_id": run_id,
        "attempt_id": index["attempt_id"],
        "selected_step": selection["selected_step"],
        "checkpoint_ex": selection["rows"],
        "schedule": cfg["schedule"],
        "total_compute_seconds": summary["train"]["training_compute_duration_s"],
        "peak_allocated_bytes": summary["train_peak_allocated_bytes"],
        "trainable_parameters": read(attempt / "attempt.json")["runtime_model"][
            "trainable_parameters"
        ],
        "train": train,
        "tune": tune,
        "sources": [
            path.relative_to(ROOT).as_posix()
            for path in (
                train_csv,
                tune_csv,
                attempt / "summary.json",
                attempt / "attempt.json",
                run / "run.json",
                session_dir / "selection.json",
            )
        ],
    }


def load_dev(runs: dict) -> list[dict]:
    qwen, gemma = runs.values()
    qwen_launch = read(TRAINING / "qwen_alpha_dev/launch.json")
    gemma_payload = read(TRAINING / "gemma_runtime_diagnostic/full_dev_payload.json")
    for run, evidence in ((qwen, qwen_launch), (gemma, gemma_payload)):
        if (run["run_id"], run["selected_step"]) != (evidence["run_id"], evidence["step"]):
            raise ValueError(f"Dev adapter does not match the tune-selected run for {run['model']}")
    if read(TRAINING / "gemma_base_dev_recheck/launch.json")["revision"] != gemma["model_revision"]:
        raise ValueError("Gemma base revision does not match the SFT run")
    qwen_dev = ROOT / "outputs/vibird-dev-vi/qwen2.5-coder-7b"
    qwen_prefix = f"zero_shot-sft-bf16-{qwen['run_id']}"
    dev_sources = [
        (qwen, "Base", 0, qwen_dev / f"{qwen_prefix}-0-with-descriptions/results.jsonl", None),
        (
            qwen,
            "SFT α32",
            qwen["selected_step"],
            qwen_dev / f"{qwen_prefix}-{qwen['selected_step']}-with-descriptions/results.jsonl",
            None,
        ),
        (
            qwen,
            "SFT α16",
            qwen["selected_step"],
            TRAINING / "qwen_alpha_dev/scores.jsonl",
            "alpha16",
        ),
        (gemma, "Base", 0, TRAINING / "gemma_base_dev_recheck/scores.jsonl", "base"),
        (
            gemma,
            "SFT α32",
            gemma["selected_step"],
            TRAINING / "gemma_runtime_diagnostic/dev-strength-v1-scores.jsonl",
            "cp1022",
        ),
        (
            gemma,
            "SFT α16",
            gemma["selected_step"],
            TRAINING / "gemma_runtime_diagnostic/dev-strength-v1-scores.jsonl",
            "cp1022-half",
        ),
    ]
    result = []
    expected_ids = None
    for run, label, step, path, variant in dev_sources:
        raw = [row for row in read_rows(path) if variant is None or row["variant"] == variant]
        scores = [row.get("score", row) for row in raw]
        ids = {row["id"] for row in scores}
        if expected_ids is None:
            expected_ids = ids
        if len(scores) != 1534 or len(ids) != 1534 or ids != expected_ids:
            raise ValueError(f"Dev coverage mismatch for {run['model']} {label}")
        if any(row["gold_error"] is not None for row in scores):
            raise ValueError(f"Gold errors for {run['model']} {label}")
        correct = sum(row["correct"] for row in scores)
        result.append(
            {
                "model": run["model"],
                "configuration": label,
                "checkpoint": step,
                "correct": correct,
                "n": len(scores),
                "protocol": "API · 30 s" if variant is None else "Batch 32 · không timeout",
                "manual_cancellations": sum(
                    row.get("provenance") == "user_requested_cancellation_counted_incorrect"
                    for row in raw
                ),
                "source": path.relative_to(ROOT).as_posix(),
            }
        )
    return result


def main() -> None:
    runs = {model: load_training(model) for model in MODELS}
    report = {"training": runs, "dev": load_dev(runs)}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(report, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
