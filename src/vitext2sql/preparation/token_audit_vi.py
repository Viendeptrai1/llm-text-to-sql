"""Measure packed Vietnamese train/tune records with a pinned chat tokenizer."""

import argparse
import hashlib
import json
import math
from collections import Counter
from itertools import zip_longest
from pathlib import Path

from transformers import AutoTokenizer

from vitext2sql.data import DATA_DIR

MODEL = "Qwen/Qwen2.5-Coder-7B-Instruct"
REVISION = "c03e6d358207e414f1eca0bb1891e29f1db0e242"
# Output suffix per tokenizer: token_audit_<suffix>.json, <split>_token_lengths_<suffix>.jsonl
# (the training recipe's base model picks its suffix; see training.config.SFT_MODELS).
TOKENS = "qwen"
LIMITS = (4096, 8192, 16384)


def _sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _quantiles(values):
    ordered = sorted(values)
    return {str(p): ordered[math.ceil(len(ordered) * p / 100) - 1] for p in (50, 95, 99, 100)}


def audit(data_dir, model=MODEL, revision=REVISION, tokens=TOKENS):
    if not tokens.isalpha() or not tokens.islower():
        raise ValueError("Token audit suffix must be a lowercase name")
    out = Path(data_dir) / "processed/vibird_sft_vi"
    manifest_path = out / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for split in ("train", "tune"):
        for name in (f"{split}.jsonl", f"{split}_index.jsonl"):
            if _sha256(out / name) != manifest["output_sha256"][name]:
                raise ValueError(f"Dataset file changed since manifest: {name}")
    tokenizer = AutoTokenizer.from_pretrained(model, revision=revision, trust_remote_code=False)
    results = {}
    for split in ("train", "tune"):
        name = f"{split}_token_lengths_{tokens}.jsonl"
        path = out / name
        temp = path.with_suffix(".jsonl.tmp")
        prompts, completions, totals = [], [], []
        exceeds = Counter()
        try:
            with (
                (out / f"{split}.jsonl").open(encoding="utf-8") as samples,
                (out / f"{split}_index.jsonl").open(encoding="utf-8") as indexes,
                temp.open("w", encoding="utf-8", newline="\n") as target,
            ):
                for sample_line, index_line in zip_longest(samples, indexes):
                    if sample_line is None or index_line is None:
                        raise ValueError(f"Unequal {split} data and index lengths")
                    messages = json.loads(sample_line)["messages"]
                    index = json.loads(index_line)
                    if [message["role"] for message in messages] != ["system", "user", "assistant"]:
                        raise ValueError(f"Unexpected messages for {index['id']}")
                    prompt = list(
                        tokenizer.apply_chat_template(
                            messages[:2],
                            tokenize=True,
                            add_generation_prompt=True,
                            truncation=False,
                            return_dict=False,
                        )
                    )
                    full = list(
                        tokenizer.apply_chat_template(
                            messages,
                            tokenize=True,
                            add_generation_prompt=False,
                            truncation=False,
                            return_dict=False,
                        )
                    )
                    if full[: len(prompt)] != prompt:
                        raise ValueError(f"Chat prompt is not a token prefix for {index['id']}")
                    plen, total = len(prompt), len(full)
                    completion = total - plen
                    if not completion:
                        raise ValueError(f"Empty assistant completion for {index['id']}")
                    prompts.append(plen)
                    completions.append(completion)
                    totals.append(total)
                    for limit in LIMITS:
                        exceeds[limit] += total > limit
                    target.write(
                        json.dumps(
                            {
                                "id": index["id"],
                                "db_id": index["db_id"],
                                "prompt_tokens": plen,
                                "completion_tokens": completion,
                                "total_tokens": total,
                            },
                            ensure_ascii=False,
                        )
                        + "\n"
                    )
            if not totals or len(totals) != manifest["counts"][split]:
                raise ValueError(f"Unexpected {split} count: {len(totals)}")
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)
        results[split] = {
            "samples": len(totals),
            "prompt_tokens": {"sum": sum(prompts), "quantiles": _quantiles(prompts)},
            "completion_tokens": {"sum": sum(completions), "quantiles": _quantiles(completions)},
            "total_tokens": {"sum": sum(totals), "quantiles": _quantiles(totals)},
            "exceeds_limit": {str(limit): exceeds[limit] for limit in LIMITS},
            "source_sha256": manifest["output_sha256"][f"{split}.jsonl"],
            "index_sha256": manifest["output_sha256"][f"{split}_index.jsonl"],
            "lengths_sha256": _sha256(path),
        }
    from importlib.metadata import version

    summary = {
        "model": model,
        "revision": revision,
        "template": "apply_chat_template; assistant included; no truncation",
        "chat_template_sha256": hashlib.sha256(
            json.dumps(tokenizer.chat_template, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "transformers_version": version("transformers"),
        "tokenizers_version": version("tokenizers"),
        "dataset_manifest_sha256": _sha256(manifest_path),
        "splits": results,
    }
    path = out / f"token_audit_{tokens}.json"
    temp = path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)
    return summary


def main():
    data_dir = DATA_DIR
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=data_dir)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--revision", default=REVISION)
    parser.add_argument("--tokens", default=TOKENS, help="output suffix, e.g. gemma")
    args = parser.parse_args()
    summary = audit(args.data_dir, args.model, args.revision, args.tokens)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
