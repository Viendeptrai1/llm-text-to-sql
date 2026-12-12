"""CPU-only, fail-closed verification of the Vietnamese SFT training boundary."""

from __future__ import annotations

import hashlib
import importlib
import json
import math
import random
import re
import sys
from itertools import zip_longest
from pathlib import Path

from ..data import ROOT

MASK_POLICY = {
    "prompt": "system/user/assistant header masked with -100",
    "target": "exact assistant content and one EOS; post-EOS whitespace masked",
    "padding": "right padding masked by position, not token ID",
    "shift": "labels aligned with input_ids; loss applies one next-token shift",
    "reduction": "supervised_tokens counts labels[1:] != -100",
    "truncation": False,
}


def _producer_module():
    """Load the repository producer without relying on the caller's cwd/sys.path."""
    name = "vitext2sql.preparation.vietnamese_sft"
    path = ROOT / "src/vitext2sql/preparation/vietnamese_sft.py"
    module = sys.modules.get(name)
    if module is not None and Path(module.__file__).resolve() != path.resolve():
        raise ValueError("Producer module belongs to another checkout")
    module = importlib.import_module(name)
    if Path(module.__file__).resolve() != path.resolve():
        raise ValueError("Producer module belongs to another checkout")
    return module


def _prompt_inputs(out, data_dir):
    """Raw ViBIRD train examples by ID and the package's column descriptions."""
    from vitext2sql import schema
    from vitext2sql.column_descriptions import load_column_descriptions
    from vitext2sql.data import load_examples

    schema.schema_text.cache_clear()
    examples = load_examples("vibird", "train", "vi", data_dir)
    return {example.id: example for example in examples}, load_column_descriptions(
        out / "metadata.jsonl"
    )


def _expected_prompt(example, descriptions):
    """The producer's prompt: zero-shot messages of the example without its gold SQL."""
    from dataclasses import replace

    from vitext2sql.prompts import zero_shot_messages

    return zero_shot_messages(replace(example, gold_sql=""), descriptions=descriptions)


def _regenerate_prompts(out, data_dir):
    """Require the current code to rebuild every frozen train/tune prompt byte for byte.

    Used when producer code changed after the package was frozen: training reads the
    frozen prompts, but inference (vits-run) builds them with the current code, so the
    two must still agree exactly. Returns the number of prompts checked.
    """
    examples, descriptions = _prompt_inputs(out, data_dir)
    checked = 0
    for name in ("train", "tune"):
        for sample, entry in zip_longest(
            _rows(out / f"{name}.jsonl"), _rows(out / f"{name}_index.jsonl")
        ):
            if sample is None or entry is None or entry.get("id") not in examples:
                raise ValueError(f"Prompt regeneration: misaligned {name} rows")
            if sample["messages"][:2] != _expected_prompt(examples[entry["id"]], descriptions):
                raise ValueError(
                    f"Current code no longer reproduces the frozen {name} prompt: {entry['id']}"
                )
            checked += 1
    return checked


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )


def _digest(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def _sha256(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected regular non-symlink file: {path}")
    # Reject symlinked parent directories as well as the leaf.
    if any(parent.is_symlink() for parent in path.parents):
        raise ValueError(f"Symlinked input path: {path}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _positive(value, name):
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive integer")


def _decode(tokenizer, ids):
    return tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)


def encode_messages(messages, tokenizer, max_length, end_id=None):
    """Encode one complete conversation without truncating or pre-shifting labels.

    ``end_id`` is the token that closes the assistant turn (Gemma's ``<turn|>``); it is
    the last supervised token. Default: the tokenizer's EOS, which Qwen's template emits.
    """
    _positive(max_length, "max_length")
    if (
        not isinstance(messages, list)
        or len(messages) != 3
        or any(not isinstance(message, dict) for message in messages)
        or [message.get("role") for message in messages] != ["system", "user", "assistant"]
        or any(
            not isinstance(message.get("content"), str) or not message["content"].strip()
            for message in messages
        )
    ):
        raise ValueError("Expected nonempty system, user, assistant messages")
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
    if not prompt or full[: len(prompt)] != prompt:
        raise ValueError("Chat prompt prefix mismatch")
    if any(type(token) is not int or token < 0 for token in full):
        raise ValueError("Invalid token IDs")
    if len(full) > max_length:
        raise ValueError("Input exceeds context; truncation is forbidden")
    eos = tokenizer.eos_token_id if end_id is None else end_id
    if type(eos) is not int or eos < 0:
        raise ValueError("Tokenizer must expose an EOS (turn-end) token ID")
    completion = full[len(prompt) :]
    positions = [i for i, token in enumerate(completion) if token == eos]
    if len(positions) != 1 or positions[0] == 0:
        raise ValueError("Assistant target requires nonempty content and exactly one EOS")
    end = len(prompt) + positions[0]
    if _decode(tokenizer, full[len(prompt) : end]) != messages[2]["content"]:
        raise ValueError("Decoded supervised target differs from assistant content")
    suffix = _decode(tokenizer, full[end + 1 :])
    if suffix and not suffix.isspace():
        raise ValueError("Non-whitespace tokens after assistant EOS")
    labels = [-100] * len(prompt) + full[len(prompt) : end + 1] + [-100] * (len(full) - end - 1)
    if not any(label != -100 for label in labels[1:]):
        raise ValueError("All shifted labels are masked")
    return {"input_ids": full, "attention_mask": [1] * len(full), "labels": labels}


def pad_batch(features, pad_token_id, pad_to_multiple_of=8, max_length=16384):
    """Right-pad valid unpadded features, keeping EOS supervision even if EOS=PAD."""
    _positive(pad_to_multiple_of, "pad_to_multiple_of")
    _positive(max_length, "max_length")
    if type(pad_token_id) is not int or pad_token_id < 0 or not features:
        raise ValueError("Require a nonnegative padding ID and nonempty batch")
    for feature in features:
        ids, attention, labels = (feature[key] for key in ("input_ids", "attention_mask", "labels"))
        if (
            not ids
            or len(ids) != len(attention)
            or len(ids) != len(labels)
            or any(type(token) is not int or token < 0 for token in ids)
            or any(value != 1 for value in attention)
            or any(
                type(label) is not int or label not in (-100, token)
                for token, label in zip(ids, labels, strict=True)
            )
            or not any(label != -100 for label in labels[1:])
        ):
            raise ValueError("Invalid unpadded feature or label mask")
    length = (
        math.ceil(max(len(feature["input_ids"]) for feature in features) / pad_to_multiple_of)
        * pad_to_multiple_of
    )
    if length > max_length:
        raise ValueError("Padded batch exceeds context")
    result = {key: [] for key in ("input_ids", "attention_mask", "labels")}
    for feature in features:
        padding = length - len(feature["input_ids"])
        for key, value in (("input_ids", pad_token_id), ("attention_mask", 0), ("labels", -100)):
            result[key].append(list(feature[key]) + [value] * padding)
    return result


def _rows(path):
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            if not line.strip():
                raise ValueError(f"Blank JSONL row: {path}")
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError(f"Expected JSON object: {path}")
            yield value


def _stats(values):
    ordered = sorted(values)
    if not ordered:
        raise ValueError("Empty split")

    def rank(percent):
        return ordered[math.ceil(len(ordered) * percent / 100) - 1]

    return {
        "min": ordered[0],
        "median": rank(50),
        "p90": rank(90),
        "p95": rank(95),
        "p99": rank(99),
        "max": ordered[-1],
        "sum": sum(ordered),
    }


def audit_dataset(
    root: Path,
    data_dir: Path,
    tokenizer,
    max_length: int,
    *,
    pad_to_multiple_of=8,
    seed=42,
    audit_count=20,
    verify_sqlite=False,
    tokens="qwen",
    end_id=None,
):
    """Verify package bytes and every token/mask; never execute SQL or write data.

    Producer code must match the manifest; if it changed after the package was frozen,
    every train/tune prompt is regenerated with the current code and must match byte
    for byte (the drift is recorded). SQLite contents are byte-verified only when
    explicitly requested.
    """
    producer = _producer_module()
    from vitext2sql.data import db_path

    _positive(max_length, "max_length")
    _positive(pad_to_multiple_of, "pad_to_multiple_of")
    if not isinstance(tokens, str) or not re.fullmatch(r"[a-z]+", tokens):
        raise ValueError("Token audit suffix must be a lowercase name")
    if type(audit_count) is not int or not 0 <= audit_count <= 20:
        raise ValueError("audit_count must be between 0 and 20")
    root, data_dir = Path(root), Path(data_dir)
    out = data_dir / producer.OUTPUT_DIR
    files = {}
    tracked = {}

    def verify(path, label, expected=None):
        actual = _sha256(path)
        if expected is not None and actual != expected:
            raise ValueError(f"SHA256 mismatch: {label}")
        files[label] = actual
        tracked[Path(path)] = actual
        return actual

    manifest_sha = verify(out / "manifest.json", "manifest.json")
    manifest = producer.peek_vietnamese_sft_manifest(data_dir)
    code_hashes = producer._code_hashes()
    declared_code = manifest.get("code_sha256")
    if (
        len(code_hashes) != 6
        or not isinstance(declared_code, dict)
        or set(declared_code) != set(code_hashes)
    ):
        raise ValueError("Producer code provenance changed")
    code_drift = {
        name: {"manifest": declared_code[name], "current": digest}
        for name, digest in sorted(code_hashes.items())
        if declared_code[name] != digest
    }
    outputs = manifest.get("output_sha256")
    if not isinstance(outputs, dict) or set(outputs) != set(producer.OUTPUT_FILES):
        raise ValueError("Invalid manifest output inventory")
    for name in producer.OUTPUT_FILES:
        verify(out / name, name, outputs[name])
    regenerated = _regenerate_prompts(out, data_dir) if code_drift else 0
    sources = manifest.get("source_sha256")
    expected_sources = {
        **{f"root/{name}": root / name for name in producer.ROOT_SOURCES.values()},
        **{f"data/{name}": data_dir / name for name in producer.DATA_SOURCES.values()},
    }
    if not isinstance(sources, dict) or set(sources) != set(expected_sources):
        raise ValueError("Invalid source provenance inventory")
    for label, path in expected_sources.items():
        verify(path, label, sources[label])
    if outputs["metadata.jsonl"] != sources[f"data/{producer.DATA_SOURCES['english_metadata']}"]:
        raise ValueError("Metadata provenance mismatch")
    split = json.loads((root / producer.ROOT_SOURCES["split"]).read_bytes())
    subsets = split["subsets"]
    fit, tune = set(subsets["fit"]), set(subsets["tune"])
    if (
        len(fit) != len(subsets["fit"])
        or len(tune) != len(subsets["tune"])
        or fit & tune
        or not fit
        or not tune
    ):
        raise ValueError("Invalid official fit/tune membership")
    if manifest["counts"].get("fit_official") != len(fit) or manifest["counts"].get(
        "tune_official"
    ) != len(tune):
        raise ValueError("Official subset counts mismatch")
    audit_name = f"token_audit_{tokens}.json"
    verify(out / audit_name, audit_name)
    token_audit = json.loads((out / audit_name).read_bytes())
    template_hash = hashlib.sha256(
        json.dumps(tokenizer.chat_template, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    if (
        token_audit.get("dataset_manifest_sha256") != manifest_sha
        or token_audit.get("chat_template_sha256") != template_hash
        or not token_audit.get("model")
        or not token_audit.get("revision")
    ):
        raise ValueError("Token audit manifest/template/model binding mismatch")
    tokenizer_info = {
        "model": token_audit["model"],
        "revision": token_audit["revision"],
        "chat_template_sha256": template_hash,
        "eos_token_id": tokenizer.eos_token_id,
        "target_end_token_id": tokenizer.eos_token_id if end_id is None else end_id,
        "pad_token_id": tokenizer.pad_token_id,
    }
    if type(tokenizer.pad_token_id) is not int or tokenizer.pad_token_id < 0:
        raise ValueError("Missing tokenizer padding ID")
    declared_db = manifest.get("database_sha256")
    if not isinstance(declared_db, dict) or not declared_db:
        raise ValueError("Missing declared database hashes")
    sqlite_hashes = {}
    if verify_sqlite:
        for database, digest in declared_db.items():
            if not isinstance(database, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", database):
                raise ValueError("Unsafe database identifier")
            sqlite_hashes[database] = verify(
                db_path("vibird", "train", database, data_dir), f"sqlite/{database}", digest
            )

    rng = random.Random(seed)
    reservoir, special = [], {}
    seen, databases, summaries = {}, {}, {}
    prompt_digest = hashlib.sha256()
    total_seen = 0
    for name, membership in (("train", fit), ("tune", tune)):
        cached = token_audit["splits"][name]
        if (
            cached.get("source_sha256") != outputs[f"{name}.jsonl"]
            or cached.get("index_sha256") != outputs[f"{name}_index.jsonl"]
        ):
            raise ValueError(f"Token audit source/index mismatch: {name}")
        length_path = out / f"{name}_token_lengths_{tokens}.jsonl"
        verify(length_path, length_path.name, cached["lengths_sha256"])
        seen[name], databases[name] = set(), set()
        values = {
            key: []
            for key in (
                "input_tokens",
                "prompt_tokens",
                "completion_tokens",
                "supervised_tokens",
                "padded_tokens",
                "padding_tokens",
            )
        }
        for record, entry, length in zip_longest(
            _rows(out / f"{name}.jsonl"), _rows(out / f"{name}_index.jsonl"), _rows(length_path)
        ):
            if record is None or entry is None or length is None:
                raise ValueError(f"Misaligned sample/index/cached lengths: {name}")
            qid, database = entry["id"], entry["db_id"]
            if qid in seen[name] or qid not in membership or database not in declared_db:
                raise ValueError(f"Duplicate, nonmember, or undeclared database: {name}/{qid}")
            if length.get("id") != qid or length.get("db_id") != database:
                raise ValueError(f"Cached row identity mismatch: {name}/{qid}")
            messages = record["messages"]
            feature = encode_messages(messages, tokenizer, max_length, end_id)
            if _digest(messages[:2]) != entry.get("prompt_sha256"):
                raise ValueError(f"Prompt digest mismatch: {name}/{qid}")
            plen = next(i for i, label in enumerate(feature["labels"]) if label != -100)
            total = len(feature["input_ids"])
            actual_lengths = {
                "prompt_tokens": plen,
                "completion_tokens": total - plen,
                "total_tokens": total,
            }
            if any(
                type(length.get(key)) is not int or length[key] != value
                for key, value in actual_lengths.items()
            ):
                raise ValueError(f"Cached token length mismatch: {name}/{qid}")
            batch = pad_batch([feature], tokenizer.pad_token_id, pad_to_multiple_of, max_length)
            supervised = sum(label != -100 for label in feature["labels"][1:])
            for key, value in (
                ("input_tokens", total),
                ("prompt_tokens", plen),
                ("completion_tokens", total - plen),
                ("supervised_tokens", supervised),
                ("padded_tokens", len(batch["input_ids"][0])),
                ("padding_tokens", len(batch["input_ids"][0]) - total),
            ):
                values[key].append(value)
            seen[name].add(qid)
            databases[name].add(database)
            prompt_digest.update(
                _canonical(
                    {
                        "split": name,
                        "id": qid,
                        "db_id": database,
                        "prompt_sha256": entry["prompt_sha256"],
                    }
                )
                + b"\n"
            )
            target = [label for label in feature["labels"] if label != -100]
            example = {
                "split": name,
                "id": qid,
                "db_id": database,
                "input_tokens": total,
                "prompt_tokens": plen,
                "supervised_tokens": supervised,
                "padded_tokens": len(batch["input_ids"][0]),
                "padding_tokens": len(batch["input_ids"][0]) - total,
                "decoded_target": _decode(tokenizer, target[:-1]),
                "decoded_target_with_eos": _decode(tokenizer, target),
                "post_eos_whitespace": _decode(
                    tokenizer, feature["input_ids"][plen + len(target) :]
                ),
                "prompt_masked": all(label == -100 for label in feature["labels"][:plen]),
                "padding_masked": all(label == -100 for label in batch["labels"][0][total:]),
                "eos_supervised": target[-1] == tokenizer_info["target_end_token_id"],
            }
            if name == "train":
                if (
                    "longest_train" not in special
                    or total > special["longest_train"]["input_tokens"]
                ):
                    special["longest_train"] = example
                if (
                    "shortest_train" not in special
                    or total < special["shortest_train"]["input_tokens"]
                ):
                    special["shortest_train"] = example
            if entry.get("meta", {}).get("evidence_source") == "missing":
                special.setdefault("missing_evidence", example)
            if re.search(
                r'`[^`\n]+`|"[^"\n]+"|\[[^\]\n]+\]',
                messages[2]["content"].removeprefix("```sql\n").removesuffix("\n```"),
            ):
                special.setdefault("quoted_identifier", example)
            total_seen += 1
            if len(reservoir) < audit_count:
                reservoir.append(example)
            elif audit_count:
                position = rng.randrange(total_seen)
                if position < audit_count:
                    reservoir[position] = example
        count = len(seen[name])
        if count != manifest["counts"][name] or count != cached["samples"]:
            raise ValueError(f"Split count mismatch: {name}")
        for cached_key, values_key in (
            ("prompt_tokens", "prompt_tokens"),
            ("completion_tokens", "completion_tokens"),
            ("total_tokens", "input_tokens"),
        ):
            ordered = sorted(values[values_key])
            quantiles = (
                {str(p): ordered[math.ceil(count * p / 100) - 1] for p in (50, 95, 99, 100)}
                if count
                else {}
            )
            if cached[cached_key] != {"sum": sum(ordered), "quantiles": quantiles}:
                raise ValueError(f"Cached summary mismatch: {name}/{cached_key}")
        summaries[name] = {
            "samples": count,
            **{key: _stats(value) for key, value in values.items()},
        }
    if (
        seen["tune"] != tune
        or seen["train"] & seen["tune"]
        or databases["train"] & databases["tune"]
    ):
        raise ValueError("Incomplete tune membership or train/tune leakage")
    # A concurrent edit must not leave a successful audit bound to mixed versions.
    if (
        any(_sha256(path) != digest for path, digest in tracked.items())
        or producer._code_hashes() != code_hashes
    ):
        raise ValueError("Audit inputs changed during verification")
    examples, selected = [], set()
    for example in [*special.values(), *reservoir]:
        identity = (example["split"], example["id"])
        if identity not in selected and len(examples) < audit_count:
            examples.append(example)
            selected.add(identity)
    result = {
        "manifest_sha256": manifest_sha,
        "file_sha256": files,
        "counts": {name: len(ids) for name, ids in seen.items()},
        "database_counts": {name: len(ids) for name, ids in databases.items()},
        "prompt_digest": prompt_digest.hexdigest(),
        "tokenizer": tokenizer_info,
        "splits": summaries,
        "token_statistics_policy": {
            "input_tokens": "non-padding positions before dynamic padding",
            "padded_tokens": "per-example total positions after padding a batch of one",
            "padding_tokens": "extra padding positions for each example in a batch of one",
            "batch_size": 1,
            "runtime_dataloader_padding_measured": False,
        },
        "checks": dict.fromkeys(
            ("prefix_mismatches", "masked_all", "eos_errors", "truncated", "context_exceeded"), 0
        ),
        "mask_policy": MASK_POLICY.copy(),
        "sqlite_verification": {
            "status": "verified" if verify_sqlite else "not_requested",
            "declared_sha256": declared_db,
            "verified_sha256": sqlite_hashes,
        },
        "producer_code_drift": code_drift,
        "verification_scope": {
            "producer_code": "changed_prompts_regenerated" if code_drift else "verified",
            "source_bytes": "verified",
            "package_and_all_token_masks": "verified",
            "prompts_regenerated": regenerated,
            "sql_executed": False,
            "sqlite_bytes": "verified" if verify_sqlite else "not_requested",
        },
        "max_length": max_length,
        "pad_to_multiple_of": pad_to_multiple_of,
        "audit_selection": {
            "seed": seed,
            "requested": audit_count,
            "returned": len(examples),
            "representatives": {
                key: {"split": value["split"], "id": value["id"]} for key, value in special.items()
            },
        },
    }
    result["fingerprint"] = _digest(
        {
            "file_sha256": files,
            "code_sha256": code_hashes,
            "prompt_digest": result["prompt_digest"],
            "tokenizer": tokenizer_info,
            "mask_policy": MASK_POLICY,
            "max_length": max_length,
            "pad_to_multiple_of": pad_to_multiple_of,
        }
    )
    return result, examples
