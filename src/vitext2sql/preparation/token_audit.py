"""Measure English SFT records using the pinned Qwen chat template, without truncation."""

import argparse
import hashlib
import json
import math
from collections import Counter
from importlib.metadata import version
from itertools import zip_longest
from pathlib import Path

from transformers import AutoTokenizer

from vitext2sql.data import DATA_DIR

MODEL = "Qwen/Qwen2.5-Coder-7B-Instruct"
REVISION = "c03e6d358207e414f1eca0bb1891e29f1db0e242"
LIMITS = (4096, 8192, 16384)


def _sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _quantiles(values):
    ordered = sorted(values)
    return {str(p): ordered[math.ceil(len(ordered) * p / 100) - 1] for p in (50, 95, 99, 100)}


def audit(data_dir, model=MODEL, revision=REVISION):
    out = Path(data_dir) / "processed/vibird_sft_en"
    report = json.loads((out / "report.json").read_bytes())
    for name in ("clean.jsonl", "sft.jsonl"):
        if _sha256(out / name) != report["output_sha256"][name]:
            raise ValueError(f"SFT output changed since the report: {name}")
    tokenizer = AutoTokenizer.from_pretrained(model, revision=revision, trust_remote_code=False)
    destination = out / "token_lengths_qwen.jsonl"
    temporary = destination.with_suffix(".jsonl.tmp")
    lengths, prompt_lengths, counts = [], [], Counter()
    try:
        with (
            (out / "clean.jsonl").open(encoding="utf-8") as clean,
            (out / "sft.jsonl").open(encoding="utf-8") as sft,
            temporary.open("w", encoding="utf-8", newline="\n") as target,
        ):
            for clean_line, sft_line in zip_longest(clean, sft):
                if clean_line is None or sft_line is None:
                    raise ValueError("Clean and SFT files do not have the same number of records.")
                sample = json.loads(clean_line)["sample"]
                messages = json.loads(sft_line)["messages"]
                if [m["role"] for m in messages] != ["system", "user", "assistant"]:
                    raise ValueError(f"Unexpected messages for {sample['id']}")
                prompt = tokenizer.apply_chat_template(
                    messages[:2], tokenize=True, add_generation_prompt=True, truncation=False
                )
                whole = tokenizer.apply_chat_template(
                    messages, tokenize=True, add_generation_prompt=False, truncation=False
                )
                if whole[: len(prompt)] != prompt:
                    raise ValueError(f"Chat prompt is not a token prefix for {sample['id']}")
                length, prompt_length = len(whole), len(prompt)
                lengths.append(length)
                prompt_lengths.append(prompt_length)
                for limit in LIMITS:
                    counts[limit] += length > limit
                target.write(
                    json.dumps(
                        {
                            "id": sample["id"],
                            "db_id": sample["db_id"],
                            "prompt_tokens": prompt_length,
                            "total_tokens": length,
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
        if not lengths:
            raise ValueError("The SFT file is empty.")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    summary = {
        "model": model,
        "revision": revision,
        "template": "transformers apply_chat_template; assistant included; no truncation",
        "chat_template_sha256": hashlib.sha256(
            json.dumps(tokenizer.chat_template, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "transformers_version": version("transformers"),
        "tokenizers_version": version("tokenizers"),
        "samples": len(lengths),
        "prompt_tokens_quantiles": _quantiles(prompt_lengths),
        "total_tokens_quantiles": _quantiles(lengths),
        "exceeds_limit": {str(limit): counts[limit] for limit in LIMITS},
        "sft_sha256": report["output_sha256"]["sft.jsonl"],
        "clean_sha256": report["output_sha256"]["clean.jsonl"],
        "token_lengths_sha256": _sha256(destination),
    }
    path = out / "token_audit_qwen.json"
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)
    return summary


def main():
    data_dir = DATA_DIR
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=data_dir)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--revision", default=REVISION)
    args = parser.parse_args()
    print(json.dumps(audit(args.data_dir, args.model, args.revision), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
