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
    folder = ROOT / "outputs/training/gemma_base_dev_recheck"
    rows = []
    for line in (folder / "scores.jsonl").read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            break  # A concurrently appended final line may not be complete yet.
    if len(rows) < 1534:
        return False
    expected = {
        r["id"] for r in read("outputs/training/gemma_base_dev_recheck/payload.json")["rows"]
    }
    assert len(rows) == len({r["id"] for r in rows}) == len(expected) == 1534
    assert {r["id"] for r in rows} == expected
    assert all(r["score"]["gold_error"] is None for r in rows)
    assert all(r["sql_timeout_s"] is None and r["score"]["pred_error"] != "timeout" for r in rows)
    cancelled = [
        r for r in rows if r.get("provenance") == "user_requested_cancellation_counted_incorrect"
    ]
    for row in cancelled:
        assert not row["score"]["correct"] and row["id"] == "bird-dev-00524"
        assert (folder / "user_cancellation.json").is_file()
    gemma_base = sum(r["score"]["correct"] for r in rows)
    qwen = read("outputs/training/notebook_sessions/qwen2.5-coder-7b/dev_results.json")
    qwen16 = read("outputs/training/qwen_alpha_dev/summary.json")
    gemma = read("outputs/training/gemma_runtime_diagnostic/dev-strength-v1-summary.json")
    assert qwen16["scoring_complete"] and gemma["scoring_complete"]

    def old_count(key):
        metric = qwen["metrics"][key]
        assert metric["n"] == 1534
        correct = round(metric["ex"] * 1534 / 100)
        assert round(100 * correct / 1534, 2) == metric["ex"]
        return correct

    entries = [
        ("Qwen2.5-Coder-7B", "Base", old_count("0")),
        ("Qwen2.5-Coder-7B", "SFT, alpha 32", old_count("511")),
        ("Qwen2.5-Coder-7B", "SFT, alpha 16", qwen16["variants"]["alpha16"]["correct"]),
        ("Gemma 4 E4B", "Base", gemma_base),
        ("Gemma 4 E4B", "SFT, alpha 32", gemma["variants"]["cp1022"]["correct"]),
        ("Gemma 4 E4B", "SFT, alpha 16", gemma["variants"]["cp1022-half"]["correct"]),
    ]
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
            raise SystemExit("Waiting for all 1534 Gemma base scores; no final table written.")
        time.sleep(15)
