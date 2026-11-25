"""Direct, batch-one SQL generation with immutable resumable evaluation bindings."""

from __future__ import annotations

import hashlib
import json
import os
import time
from collections import defaultdict
from contextlib import nullcontext
from pathlib import Path

from . import evaluation
from .prompts import extract_sql
from .run_metadata import canonical_digest


def _write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(value, handle, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def _append(path, value):
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def _read_log(path, *, repair=False):
    if not path.exists():
        return []
    data = path.read_bytes()
    if data and not data.endswith(b"\n"):
        if not repair:
            raise ValueError("Evaluation log has an incomplete final record")
        end = data.rfind(b"\n") + 1
        with path.open("r+b") as handle:
            handle.truncate(end)
            handle.flush()
            os.fsync(handle.fileno())
        data = data[:end]
    try:
        records = [json.loads(line) for line in data.splitlines()]
    except (ValueError, UnicodeError):
        raise ValueError("Invalid evaluation JSONL record") from None
    if any(not isinstance(record, dict) for record in records):
        raise ValueError("Invalid evaluation JSONL record")
    return records


def _file_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _checkpoint_identity(checkpoint):
    if checkpoint is None:
        return None
    checkpoint = Path(checkpoint).resolve()
    manifest = checkpoint / "checkpoint_manifest.json" if checkpoint.is_dir() else checkpoint
    if not manifest.is_file():
        raise ValueError("Evaluation checkpoint metadata is missing")
    return {"path": str(checkpoint), "manifest_sha256": _file_digest(manifest)}


def _tokenizer_identity(tokenizer):
    return canonical_digest(
        {
            "class": type(tokenizer).__name__,
            "vocab": tokenizer.get_vocab(),
            "chat_template": tokenizer.chat_template,
            "special_tokens": tokenizer.special_tokens_map,
            "eos_token_id": tokenizer.eos_token_id,
            "pad_token_id": tokenizer.pad_token_id,
        }
    )


def _length_bucket(length):
    if length <= 2048:
        return "0-2048"
    if length <= 4096:
        return "2049-4096"
    if length <= 8192:
        return "4097-8192"
    return "8193+"


def _rate(count, n):
    return {"numerator": count, "denominator": n, "fraction": count / n if n else 0.0}


def _counts(rows):
    n = len(rows)
    correct = sum(bool(row["correct"]) for row in rows)
    executable = sum(bool(row["pred_executable"]) for row in rows)
    counts = {
        "ex": correct,
        "executable": executable,
        "sql_error": sum(bool(row.get("sql_error")) for row in rows),
        "missing": sum(bool(row.get("missing")) for row in rows),
        "empty_prediction": sum(bool(row.get("empty_prediction")) for row in rows),
        "truncation": sum(bool(row.get("truncated")) for row in rows),
        "generation_error": sum(row.get("generation_error") is not None for row in rows),
        "gold_error": sum(row.get("gold_error") is not None for row in rows),
    }
    return {
        "n": n,
        "ex": round(100 * correct / n, 2) if n else 0.0,
        "executable": round(100 * executable / n, 2) if n else 0.0,
        "counts": counts,
        "rates": {key: _rate(value, n) for key, value in counts.items()},
        "timeout_rate": None,
    }


def _summarize(rows, records, examples, *, status, fingerprint, base_rows=None):
    metrics = _counts(rows)
    metrics.update(
        {
            "status": status,
            "completed": status == "completed",
            "fingerprint": fingerprint,
            "sql_timeout_s": None,
            "generated": sum(not row["missing"] for row in rows),
            "scored": sum(not row.get("pending", False) for row in rows),
            "breakdown": {},
        }
    )
    by_id = {row["id"]: row for row in rows}
    groups = {
        key: defaultdict(list) for key in ("sql_class", "db_id", "prompt_tokens", "difficulty")
    }
    for record in records:
        example = examples[record["id"]]
        metadata = dict(record.get("meta", {}))
        metadata.update(example.meta)
        values = {
            "sql_class": metadata.get("sql_class", "N/A"),
            "db_id": example.db_id,
            "prompt_tokens": _length_bucket(record["prompt_tokens"]),
            "difficulty": metadata.get("difficulty", "N/A"),
        }
        for key, value in values.items():
            groups[key][str(value)].append(by_id[record["id"]])
    for key, values in groups.items():
        metrics["breakdown"][key] = {name: _counts(items) for name, items in sorted(values.items())}
    if base_rows is not None:
        baseline = {row["id"]: row for row in base_rows}
        pairs = {"wrong_to_right": 0, "right_to_wrong": 0, "both_right": 0, "both_wrong": 0}
        for row in rows:
            before, after = bool(baseline[row["id"]]["correct"]), bool(row["correct"])
            key = (
                ("both_right" if after else "right_to_wrong")
                if before
                else ("wrong_to_right" if after else "both_wrong")
            )
            pairs[key] += 1
        metrics["paired"] = {key: _rate(value, len(rows)) for key, value in pairs.items()}
        metrics["paired"]["ex_delta_percentage_points"] = round(
            metrics["ex"] - _counts(base_rows)["ex"], 2
        )
    else:
        metrics["paired"] = None
    return metrics


def _missing(identifier):
    return {
        "id": identifier,
        "correct": False,
        "pred_executable": False,
        "pred_error": "missing prediction",
        "gold_error": None,
        "missing": True,
        "empty_prediction": False,
        "sql_error": False,
        "truncated": False,
        "generation_error": None,
        "pending": True,
    }


def _validated_log(path, fingerprint, expected, *, repair=False):
    latest = {}
    for row in _read_log(path, repair=repair):
        identifier = row.get("id")
        if identifier not in expected or row.get("fingerprint") != fingerprint:
            raise ValueError("Foreign evaluation record or fingerprint")
        attempt = row.get("attempt")
        if not isinstance(attempt, int) or attempt < 1:
            raise ValueError("Invalid evaluation attempt")
        if identifier in latest and attempt <= latest[identifier]["attempt"]:
            raise ValueError("Duplicate or out-of-order evaluation attempt")
        latest[identifier] = row
    return latest


def _load_base(path, expected_ids, comparison):
    """Only a completed base results.jsonl path is accepted, never an in-memory list."""
    if not isinstance(path, (str, Path)):
        raise TypeError("base_results must be a results.jsonl path")
    path = Path(path)
    try:
        binding = json.loads((path.parent / "config.json").read_text(encoding="utf-8"))
        metrics = json.loads((path.parent / "metrics.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError("Paired base evaluation metadata is unavailable") from None
    if (
        binding.get("base") is not True
        or binding.get("comparison_fingerprint") != comparison
        or binding.get("expected_ids") != expected_ids
        or metrics.get("status") != "completed"
        or metrics.get("fingerprint") != binding.get("fingerprint")
    ):
        raise ValueError("Paired base evaluation binding differs or is incomplete")
    rows = _validated_log(path, binding["fingerprint"], set(expected_ids))
    if set(rows) != set(expected_ids) or any(row.get("missing") for row in rows.values()):
        raise ValueError("Paired base results are incomplete")
    return [rows[identifier] for identifier in expected_ids], {
        "fingerprint": binding["fingerprint"],
        "results_sha256": _file_digest(path),
    }


def evaluate_sql(
    model,
    tokenizer,
    records,
    examples,
    config,
    out_dir: Path,
    *,
    base=False,
    checkpoint=None,
    base_results=None,
    progress_callback=None,
):
    """Generate from system/user only and score the complete expected-ID denominator.

    ``base_results`` is a path to a completed base evaluation's results.jsonl.
    The caller reloads ``checkpoint`` into the supplied model before this call.
    ``progress_callback`` receives (completed_in_this_pass, total, scored_row).
    Failed generations remain retryable; a subsequent call skips successful IDs.
    """
    import torch

    records = list(records)
    expected_ids = [record["id"] for record in records]
    if len(set(expected_ids)) != len(expected_ids) or any(
        not isinstance(i, str) for i in expected_ids
    ):
        raise ValueError("Evaluation IDs must be unique strings")
    example_map = {}
    for example in examples:
        if example.id in example_map:
            raise ValueError("Authoritative example IDs must be unique")
        example_map[example.id] = example
    if any(identifier not in example_map for identifier in expected_ids):
        raise ValueError("Missing authoritative evaluation example")
    settings = config["evaluation"]
    if (
        settings.get("sql_timeout_s") is not None
        or settings.get("do_sample", False) is not False
        or settings.get("num_beams", 1) != 1
        or settings.get("repetition_penalty", 1.0) != 1.0
    ):
        raise ValueError("SQL evaluation requires greedy generation without a SQL deadline")
    maximum = settings["max_new_tokens"]
    if not isinstance(maximum, int) or isinstance(maximum, bool) or maximum <= 0:
        raise ValueError("max_new_tokens must be a positive integer")
    if not base and checkpoint is None:
        raise ValueError("Adapter evaluation requires checkpoint metadata")
    if base and not callable(getattr(model, "disable_adapter", None)):
        raise ValueError("Matched base evaluation requires an adapter-disable context")
    if base and base_results is not None:
        raise ValueError("A base evaluation cannot also have paired base results")

    prompt_bindings = []
    for record in records:
        messages = record["messages"][:2]
        if len(messages) != 2 or [m.get("role") for m in messages] != ["system", "user"]:
            raise ValueError("Evaluation requires system and user messages")
        example = example_map[record["id"]]
        if record["db_id"] != example.db_id:
            raise ValueError("Evaluation database identity differs")
        if not isinstance(record["prompt_tokens"], int) or record["prompt_tokens"] <= 0:
            raise ValueError("Evaluation requires audited prompt token counts")
        stat = example.db_path.stat()
        prompt_bindings.append(
            {
                "id": record["id"],
                "db_id": record["db_id"],
                "prompt_sha256": canonical_digest(messages),
                "prompt_tokens": record["prompt_tokens"],
                "meta_sha256": canonical_digest([record.get("meta", {}), example.meta]),
                "gold_sha256": canonical_digest(example.gold_sql),
                "database": {
                    "path": str(example.db_path.resolve()),
                    "size": stat.st_size,
                    "mtime_ns": stat.st_mtime_ns,
                },
            }
        )
    generation_config = getattr(model, "generation_config", None)
    configured_eos = getattr(generation_config, "eos_token_id", None)
    eos = (
        list(configured_eos)
        if isinstance(configured_eos, (tuple, list))
        else ([configured_eos] if configured_eos is not None else [])
    )
    if tokenizer.eos_token_id is not None and tokenizer.eos_token_id not in eos:
        eos.append(tokenizer.eos_token_id)
    pad = tokenizer.pad_token_id
    if pad is None and eos:
        pad = eos[0]
    if not eos or pad is None:
        raise ValueError("Generation requires explicit EOS and padding token IDs")
    comparison = canonical_digest(
        {
            "records": prompt_bindings,
            "tokenizer": _tokenizer_identity(tokenizer),
            "config_sha256": canonical_digest(config),
            "eos_token_id": eos,
            "pad_token_id": pad,
            "model_generation_config": generation_config.to_dict()
            if generation_config is not None
            else None,
        }
    )
    base_rows, base_identity = None, None
    if base_results is not None:
        base_rows, base_identity = _load_base(base_results, expected_ids, comparison)
    binding = {
        "schema_version": 1,
        "base": base,
        "expected_ids": expected_ids,
        "records": prompt_bindings,
        "comparison_fingerprint": comparison,
        "config_sha256": canonical_digest(config),
        "tokenizer_sha256": _tokenizer_identity(tokenizer),
        "checkpoint": _checkpoint_identity(checkpoint),
        "base_results": base_identity,
        "generation": {
            "batch_size": 1,
            "do_sample": False,
            "num_beams": 1,
            "max_new_tokens": maximum,
            "repetition_penalty": 1.0,
            "eos_token_id": eos,
            "pad_token_id": pad,
        },
        "sql_timeout_s": None,
    }
    binding["fingerprint"] = canonical_digest(binding)
    fingerprint = binding["fingerprint"]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    config_path = out_dir / "config.json"
    if config_path.exists():
        try:
            previous = json.loads(config_path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            raise ValueError("Invalid persisted evaluation binding") from None
        if previous != binding:
            raise ValueError("Evaluation prompt/config/checkpoint binding changed")
    else:
        if any(out_dir.iterdir()):
            raise ValueError("Refusing an unbound nonempty evaluation directory")
        _write_json(config_path, binding)
    expected = set(expected_ids)
    predictions_path, results_path = out_dir / "predictions.jsonl", out_dir / "results.jsonl"
    predictions = _validated_log(predictions_path, fingerprint, expected, repair=True)
    scores = _validated_log(results_path, fingerprint, expected, repair=True)
    predictions_path.touch(exist_ok=True)
    results_path.touch(exist_ok=True)
    for identifier, result in scores.items():
        prediction = predictions.get(identifier)
        if prediction is None or result["attempt"] > prediction["attempt"]:
            raise ValueError("Scored result has no matching prediction")
        if result["attempt"] == prediction["attempt"] and result.get(
            "prediction_sha256"
        ) != canonical_digest(prediction):
            raise ValueError("Scored result differs from its prediction")

    def publish(status):
        rows = []
        for identifier in expected_ids:
            result = scores.get(identifier)
            prediction = predictions.get(identifier)
            if result is None or prediction is None or result["attempt"] != prediction["attempt"]:
                rows.append(_missing(identifier))
            else:
                rows.append(result)
        metrics = _summarize(
            rows, records, example_map, status=status, fingerprint=fingerprint, base_rows=base_rows
        )
        _write_json(out_dir / "metrics.json", metrics)
        return metrics

    def score_prediction(record, prediction):
        result = evaluation.score(example_map[record["id"]], prediction["sql"], timeout=None)
        failed = prediction.get("generation_error") is not None
        result.update(
            {
                "fingerprint": fingerprint,
                "attempt": prediction["attempt"],
                "prediction_sha256": canonical_digest(prediction),
                "db_id": record["db_id"],
                "sql": prediction["sql"],
                "gold_sql": example_map[record["id"]].gold_sql,
                "missing": failed,
                "empty_prediction": not failed and not prediction["sql"].strip(),
                "sql_error": bool(prediction["sql"].strip()) and not result["pred_executable"],
                "truncated": prediction["truncated"],
                "finish_reason": prediction["finish_reason"],
                "generation_error": prediction.get("generation_error"),
                "input_tokens": prediction["input_tokens"],
                "output_tokens": prediction["output_tokens"],
                "generation_elapsed_s": prediction["generation_elapsed_s"],
                "pending": False,
            }
        )
        _append(results_path, result)
        scores[record["id"]] = result

    modes = [(module, module.training) for module in model.modules()]
    old_cache = getattr(model.config, "use_cache", None)
    publish("incomplete")
    try:
        model.eval()
        model.config.use_cache = True
        context = model.disable_adapter() if base else nullcontext()
        with context, torch.no_grad():
            for position, record in enumerate(records, start=1):
                identifier = record["id"]
                previous = predictions.get(identifier)
                if previous is not None and previous.get("generation_error") is None:
                    if (
                        identifier not in scores
                        or scores[identifier]["attempt"] != previous["attempt"]
                    ):
                        score_prediction(record, previous)
                        publish("incomplete")
                    if progress_callback is not None:
                        progress_callback(position, len(records), scores[identifier])
                    continue
                started = time.perf_counter()
                attempt = previous["attempt"] + 1 if previous is not None else 1
                input_count = None
                try:
                    prompt_ids = tokenizer.apply_chat_template(
                        record["messages"][:2],
                        tokenize=True,
                        add_generation_prompt=True,
                        truncation=False,
                    )
                    input_count = len(prompt_ids)
                    if input_count != record["prompt_tokens"]:
                        raise ValueError("Audited evaluation prompt token count changed")
                    device = model.get_input_embeddings().weight.device
                    input_ids = torch.tensor([prompt_ids], dtype=torch.long, device=device)
                    generated = model.generate(
                        input_ids=input_ids,
                        attention_mask=torch.ones_like(input_ids),
                        do_sample=False,
                        num_beams=1,
                        max_new_tokens=maximum,
                        repetition_penalty=1.0,
                        eos_token_id=eos,
                        pad_token_id=pad,
                        use_cache=True,
                        return_dict_in_generate=False,
                    )
                    output_ids = generated[0, input_count:].tolist()
                    eos_ids = set(eos if isinstance(eos, (tuple, list)) else [eos])
                    ended = bool(output_ids and output_ids[-1] in eos_ids)
                    text = tokenizer.decode(output_ids, skip_special_tokens=True)
                    prediction = {
                        "text": text,
                        "sql": extract_sql(text),
                        "output_tokens": len(output_ids),
                        "finish_reason": "eos"
                        if ended
                        else "length"
                        if len(output_ids) >= maximum
                        else "other",
                        "truncated": not ended and len(output_ids) >= maximum,
                        "generation_error": None,
                    }
                except Exception as exc:
                    prediction = {
                        "text": "",
                        "sql": "",
                        "output_tokens": 0,
                        "finish_reason": "error",
                        "truncated": False,
                        "generation_error": type(exc).__name__,
                    }
                prediction.update(
                    {
                        "id": identifier,
                        "db_id": record["db_id"],
                        "fingerprint": fingerprint,
                        "attempt": attempt,
                        "input_tokens": input_count,
                        "generation_elapsed_s": time.perf_counter() - started,
                    }
                )
                _append(predictions_path, prediction)
                predictions[identifier] = prediction
                score_prediction(record, prediction)
                publish("incomplete")
                if progress_callback is not None:
                    progress_callback(position, len(records), scores[identifier])
        complete = all(
            identifier in scores
            and not scores[identifier]["missing"]
            and scores[identifier]["attempt"] == predictions[identifier]["attempt"]
            for identifier in expected_ids
        )
        return publish("completed" if complete else "incomplete")
    except BaseException:
        publish("interrupted")
        raise
    finally:
        model.config.use_cache = old_cache
        for module, training in modes:
            module.training = training
