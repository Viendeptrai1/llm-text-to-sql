"""Audit frozen dev prompts on CPU with the model's pinned tokenizer; no weights/GPU."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import replace
from pathlib import Path

from vitext2sql.column_descriptions import load_column_descriptions
from vitext2sql.data import select_examples
from vitext2sql.llm import load_model_config
from vitext2sql.prompts import zero_shot_messages
from vitext2sql.training.config import CONFIG_PATH, _tokenizer, resolve_config

ROOT = Path(__file__).resolve().parents[2]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    config = resolve_config(CONFIG_PATH, root=ROOT, model_key=args.model)
    data = ROOT / "data"
    package = data / "processed/vibird_sft_vi"
    manifest = json.loads((package / "manifest.json").read_text(encoding="utf-8"))
    assert (
        digest(data / "vibird/vibird_dev.json")
        == manifest["source_sha256"]["data/vibird/vibird_dev.json"]
    )
    assert digest(package / "metadata.jsonl") == manifest["output_sha256"]["metadata.jsonl"]
    examples = select_examples({"dataset": "vibird", "split": "dev", "lang": "vi"})
    assert len(examples) == len({ex.id for ex in examples}) == 1534
    assert len({ex.db_id for ex in examples}) == 11
    train = select_examples({"dataset": "vibird", "split": "train", "lang": "vi"})
    assert not {ex.id for ex in examples} & {ex.id for ex in train}
    assert not {ex.db_id for ex in examples} & {ex.db_id for ex in train}
    descriptions = load_column_descriptions(package / "metadata.jsonl")
    assert all(("dev", ex.db_id) in descriptions for ex in examples)
    sqlite = {}
    for path in sorted({ex.db_path for ex in examples}):
        key = "data/" + path.relative_to(data).as_posix()
        sha = digest(path)
        expected = manifest["database_sha256"].get(key)
        if expected is not None and expected != sha:
            raise ValueError(f"SQLite differs from prepared manifest: {key}")
        sqlite[key] = sha
    tokenizer = _tokenizer(config, data, local_files_only=True)
    kwargs = (
        load_model_config(args.model)["request"]
        .get("extra_body", {})
        .get("chat_template_kwargs", {})
    )
    prompt_hash, lengths = hashlib.sha256(), []
    for ex in examples:
        messages = zero_shot_messages(replace(ex, gold_sql=""), descriptions=descriptions)
        prompt_hash.update(json.dumps(messages, ensure_ascii=False, sort_keys=True).encode())
        tokens = tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            truncation=False,
            return_dict=False,
            **kwargs,
        )
        if not isinstance(tokens, list) or not all(isinstance(token, int) for token in tokens):
            raise TypeError("Tokenizer must return token IDs, not a batch mapping")
        lengths.append(len(tokens))
    if max(lengths) + 1024 > 16384:
        raise ValueError("Dev prompt plus output budget exceeds context; no truncation allowed")
    result = {
        "model": config["model"],
        "n": 1534,
        "databases": 11,
        "prompt_sha256": prompt_hash.hexdigest(),
        "min_prompt_tokens": min(lengths),
        "max_prompt_tokens": max(lengths),
        "max_tokens": 1024,
        "context": 16384,
        "truncated_inputs": 0,
        "sqlite_sha256": sqlite,
        "descriptions_sha256": digest(package / "metadata.jsonl"),
        "dev_sha256": digest(data / "vibird/vibird_dev.json"),
    }
    path = ROOT / "outputs/training/notebook_sessions" / args.model / "dev_prompt_audit.json"
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "sqlite_sha256"}, indent=2))


if __name__ == "__main__":
    main()
