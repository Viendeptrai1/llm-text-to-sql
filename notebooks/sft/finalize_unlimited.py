"""Finalize/backup unlimited EX once the CPU re-scoring artifacts are ready.

This companion does not execute SQL, launch inference, or change predictions.
It can safely wait while an older controller is still finishing CPU work.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import time
import zipfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from notebooks.sft.run_dev import Controller, scoring_lock, write_json  # noqa: E402
from scripts.select_sft_checkpoint import run_dir, summarize  # noqa: E402

MODELS = ("gemma-4-e4b", "qwen2.5-coder-7b")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    sessions = {
        m: read(ROOT / "outputs/training/notebook_sessions" / m / "session.json") for m in MODELS
    }
    variants = [
        (m, split, step, run_dir(m, s["run_id"], step, split))
        for m, s in sessions.items()
        for split in ("dev", "tune")
        for step in ((0, s["selected_step"]) if split == "dev" else (511, 1022))
    ]
    print("Waiting for all eight unlimited scoring artifacts; no SQL/GPU work.", flush=True)
    while True:
        ready = True
        for _, _, _, directory in variants:
            try:
                metrics = read(directory / "metrics.json")
                audit = read(directory / "unlimited_scoring_audit.json")
                ready &= "sql_timeout_s" in metrics and metrics["sql_timeout_s"] is None
                ready &= audit["sql_timeout_s"] is None
            except (FileNotFoundError, json.JSONDecodeError):
                ready = False
        if ready:
            break
        time.sleep(2)
    with scoring_lock():
        for _, split, _, directory in variants:
            metrics = read(directory / "metrics.json")
            audit = read(directory / "unlimited_scoring_audit.json")
            predictions = directory / "predictions.jsonl"
            assert (
                hashlib.sha256(predictions.read_bytes()).hexdigest() == audit["prediction_sha256"]
            )
            assert metrics["n"] == (1534 if split == "dev" else 551)
            assert (
                metrics["gold_errors"] == metrics["timeouts"] == metrics["missing_predictions"] == 0
            )
        for model, session in sessions.items():
            folder = ROOT / "outputs/training/notebook_sessions" / model
            step = session["selected_step"]
            metrics = {
                str(s): read(run_dir(model, session["run_id"], s, "dev") / "metrics.json")
                for s in (0, step)
            }
            result = {
                "model": model,
                "run_id": session["run_id"],
                "selected_step": step,
                "n": 1534,
                "metrics": metrics,
                "gold_valid": True,
                "sql_timeout_s": None,
                "gold_sql_timeout_s": None,
                "ex_gain_points": round(metrics[str(step)]["ex"] - metrics["0"]["ex"], 2),
            }
            write_json(folder / "dev_results.json", result)
            selection = summarize(model, session["run_id"])
            assert selection["selected_step"] == step
            selection["sql_timeout_s"] = None
            write_json(folder / "selection.json", selection)
            write_json(
                folder / "dev_status.json",
                {
                    "stage": "completed",
                    "utc": datetime.now(UTC).isoformat(),
                    "model": model,
                    "run_id": session["run_id"],
                    "selected_step": step,
                    "sql_timeout_s": None,
                    "results": result,
                },
            )
            print(model, {s: m["ex"] for s, m in metrics.items()}, flush=True)
    report_rows = []
    for model, session in sessions.items():
        controller = Controller(model, "huynghiem" if model == "gemma-4-e4b" else None)
        controller.backup()
        folder = controller.folder
        archive = folder / session["run_id"] / "ex_tune_artifacts.zip"
        if archive.exists():
            history = archive.with_name("ex_tune_artifacts_before_unlimited.zip")
            if not history.exists():
                shutil.copy2(archive, history)
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as output:
            for name in (
                "selection.json",
                "session.json",
                "training_result.json",
                "inference_runtime.json",
            ):
                path = folder / name
                output.write(path, path.relative_to(ROOT))
            for step in (511, 1022):
                for path in run_dir(model, session["run_id"], step, "tune").rglob("*"):
                    if path.is_file():
                        output.write(path, path.relative_to(ROOT))
        controller.command(
            [
                "uv",
                "run",
                "--locked",
                "--group",
                "modal",
                "modal",
                "volume",
                "put",
                "vits-sft-backups",
                archive,
                f"/{session['run_id']}/evaluation/ex_tune_artifacts.zip",
                "--force",
                "--profile",
                controller.primary,
                "--env",
                "main",
            ],
            controller.primary,
        )
        receipt = {
            "utc": datetime.now(UTC).isoformat(),
            "sql_timeout_s": None,
            "dev_profile": "huynghiem",
            "tune_profile": controller.primary,
            "dev_zip_sha256": hashlib.sha256(
                (folder / session["run_id"] / "dev_artifacts.zip").read_bytes()
            ).hexdigest(),
            "tune_zip_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        }
        write_json(folder / "unlimited_backup_receipt.json", receipt)
        result = read(folder / "dev_results.json")
        base, sft = result["metrics"]["0"], result["metrics"][str(session["selected_step"])]
        report_rows.append(
            f"| {model} | {base['ex']:.2f}% | {sft['ex']:.2f}% | "
            f"{result['ex_gain_points']:+.2f} | {session['selected_step']} |"
        )
    report = (
        "# EX theo tính đúng đắn, không giới hạn thời gian SQL\n\n"
        f"Hoàn tất lúc {datetime.now(UTC).isoformat()}. "
        "Mỗi cấu hình đủ 1.534 câu dev; không bỏ mẫu hoặc thay SQL dự đoán. "
        "SQL model và gold đều không deadline; không gọi lại LLM/GPU.\n\n"
        "| Model | EX base | EX sau SFT | Tăng (điểm %) | Checkpoint |\n"
        "|---|---:|---:|---:|---:|\n" + "\n".join(report_rows) + "\n\n"
        "Các câu đã chạy xong được giữ kết quả, ID từng timeout được chạy lại "
        "không deadline cho cả bốn cấu hình. Chỉ kết quả thực thi quyết định EX. "
        "Chi tiết trong unlimited_scoring_audit.json, metrics.json và "
        "unlimited_backup_receipt.json của từng run. "
        "Lịch sử 30 giây giữ riêng trong scoring_policy_history/.\n"
    )
    (ROOT / "notebooks/sft/UNLIMITED_RESULTS.md").write_text(report, encoding="utf-8")
    print("Unlimited metrics and both tune/dev backups finalized.", flush=True)


if __name__ == "__main__":
    main()
