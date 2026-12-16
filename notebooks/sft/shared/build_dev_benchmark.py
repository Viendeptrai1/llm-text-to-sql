"""Refresh the dev EX table in the SFT summary after scoring is complete."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "notebooks/sft/SFT_BENCHMARK_SUMMARY.md"
TABLE_START = "<!-- BEGIN DEV EX TABLE -->"
TABLE_END = "<!-- END DEV EX TABLE -->"


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def build():
    entries = []
    for model, folder, adapter in (
        ("Qwen2.5-Coder-7B", "qwen2.5-coder-7b", "sft-cp511-a32"),
        ("Gemma 4 E4B", "gemma-4-e4b", "sft-cp1022-a16"),
    ):
        for tag, initial_name, final_name in (
            ("empty-hints-schema-diag-sus-zero+vi-rows0-r2", "Zero-shot", "PHTT"),
            (adapter, "SFT", "SFT + PHTT"),
        ):
            directory = ROOT / "outputs/vibird-dev-vi" / folder / (
                f"exec_feedback-{tag}-with-descriptions"
            )
            if not all((directory / name).is_file() for name in (
                "attempts.jsonl", "results.jsonl", "metrics.json"
            )):
                return False

            def rows(name, directory=directory):
                return [json.loads(line) for line in
                        (directory / name).read_text(encoding="utf-8").splitlines()
                        if line.strip()]

            first = [r for r in rows("attempts.jsonl") if r["attempt"] == 0]
            final = rows("results.jsonl")
            ids = {f"bird-dev-{i:05d}" for i in range(1, 1535)}
            for records in (first, final):
                assert len(records) == 1534 and {r["id"] for r in records} == ids
                assert all(r.get("gold_error") is None for r in records)
            metrics = read(directory / "metrics.json")
            assert metrics["n"] == 1534
            assert metrics["sql_timeout_s"] == 300 and metrics["gold_timeout_s"] is None
            correct = sum(r["correct"] for r in final)
            assert round(100 * correct / 1534, 2) == metrics["ex"]
            entries.extend([
                (model, initial_name, sum(r["correct"] for r in first)),
                (model, final_name, correct),
            ])
    table = "| Mô hình | Cấu hình | Câu đúng | EX |\n|---|---|---:|---:|\n"
    for model, method, correct in entries:
        ex = f"{100 * correct / 1534:.2f}".replace(".", ",")
        table += f"| {model} | {method} | {correct} | {ex}% |\n"
    document = OUTPUT.read_text(encoding="utf-8")
    if document.count(TABLE_START) != 1 or document.count(TABLE_END) != 1:
        raise ValueError(f"Expected one marked benchmark table in {OUTPUT}")
    before, start, remainder = document.partition(TABLE_START)
    _, end, after = remainder.partition(TABLE_END)
    if not end:
        raise ValueError(f"Benchmark table markers are out of order in {OUTPUT}")
    text = f"{before}{start}\n{table}{end}{after}"
    if text == document:
        print(f"Benchmark up to date: {OUTPUT}", flush=True)
        return True
    temporary = OUTPUT.with_suffix(".md.tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(OUTPUT)
    print(f"Wrote {OUTPUT}", flush=True)
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait", action="store_true")
    args = parser.parse_args()
    while not build():
        if not args.wait:
            raise SystemExit("Waiting for complete benchmark files; no final table written.")
        time.sleep(15)
