"""Deterministic CPU boundary tests; no model, network, torch, or SQL execution."""

import hashlib
import json
import math
import sys
from types import SimpleNamespace

import pytest

from vitext2sql.preparation import vietnamese_sft as producer
from vitext2sql.training import audit
from vitext2sql.training.audit import audit_dataset, encode_messages, pad_batch


def test_producer_uses_canonical_package_and_manifest_labels():
    assert audit._producer_module() is producer
    assert set(producer._code_hashes()) == {
        "vietnamese_sft.py",
        "vitext2sql/data.py",
        "vitext2sql/prompts.py",
        "vitext2sql/column_descriptions.py",
        "vitext2sql/schema.py",
        "vitext2sql/executor.py",
    }


def test_producer_rejects_cached_foreign_checkout(monkeypatch, tmp_path):
    monkeypatch.setitem(
        sys.modules,
        "vitext2sql.preparation.vietnamese_sft",
        SimpleNamespace(__file__=str(tmp_path / "vietnamese_sft.py")),
    )
    with pytest.raises(ValueError, match="another checkout"):
        audit._producer_module()


def test_producer_rejects_imported_foreign_checkout(monkeypatch, tmp_path):
    monkeypatch.delitem(sys.modules, "vitext2sql.preparation.vietnamese_sft")
    monkeypatch.setattr(
        audit.importlib,
        "import_module",
        lambda name: SimpleNamespace(__file__=str(tmp_path / "vietnamese_sft.py")),
    )
    with pytest.raises(ValueError, match="another checkout"):
        audit._producer_module()


class ToyTokenizer:
    eos_token_id = 2
    pad_token_id = 2
    chat_template = "toy-v1: role headers, assistant EOS and trailing newline"

    @staticmethod
    def text_ids(text):
        return [ord(character) + 10 for character in text]

    def apply_chat_template(
        self, messages, *, tokenize, add_generation_prompt, truncation, return_dict=False
    ):
        assert tokenize is True and truncation is False and return_dict is False
        text = "".join(f"<{message['role']}>\n{message['content']}\n" for message in messages[:2])
        ids = self.text_ids(text + "<assistant>\n")
        if not add_generation_prompt:
            ids += self.text_ids(messages[2]["content"]) + [self.eos_token_id] + self.text_ids("\n")
        return ids

    @staticmethod
    def decode(ids, *, skip_special_tokens, clean_up_tokenization_spaces):
        assert skip_special_tokens is False and clean_up_tokenization_spaces is False
        return "".join("<eos>" if value == 2 else chr(value - 10) for value in ids)


def messages(sql="SELECT 1"):
    return [
        {"role": "system", "content": "Write SQL."},
        {"role": "user", "content": "Câu hỏi tiếng Việt"},
        {"role": "assistant", "content": f"```sql\n{sql}\n```"},
    ]


def digest(value):
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8"
    )


@pytest.fixture
def package(tmp_path):
    root, data = tmp_path / "repo", tmp_path / "data"
    out = data / producer.OUTPUT_DIR
    tokenizer = ToyTokenizer()
    split = {"subsets": {"fit": ["fit-short", "fit-long"], "tune": ["tune-1"]}}
    for name in producer.ROOT_SOURCES.values():
        write_json(root / name, split if name == producer.ROOT_SOURCES["split"] else {})
    for name in producer.DATA_SOURCES.values():
        write_json(data / name, [])
    metadata = data / producer.DATA_SOURCES["english_metadata"]
    metadata.write_text("", encoding="utf-8")
    out.mkdir(parents=True)
    (out / "metadata.jsonl").write_bytes(metadata.read_bytes())
    write_rows(out / "review.jsonl", [])
    samples = {
        "train": [messages('SELECT "value"'), messages("SELECT 12345678901234567890")],
        "tune": [messages("SELECT 3")],
    }
    indexes = {
        "train": [
            {"id": "fit-short", "db_id": "train_db", "meta": {"evidence_source": "missing"}},
            {"id": "fit-long", "db_id": "train_db", "meta": {"evidence_source": "vi"}},
        ],
        "tune": [{"id": "tune-1", "db_id": "tune_db", "meta": {"evidence_source": "vi"}}],
    }
    for name in ("train", "tune"):
        for sample, entry in zip(samples[name], indexes[name], strict=True):
            entry["prompt_sha256"] = digest(sample[:2])
        write_rows(out / f"{name}.jsonl", [{"messages": sample} for sample in samples[name]])
        write_rows(out / f"{name}_index.jsonl", indexes[name])
    for database in ("train_db", "tune_db"):
        # Only bytes are hashed: intentionally not a valid SQLite file.
        path = data / "bird/train_databases" / database / f"{database}.sqlite"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"not-executed-sqlite-content")

    def seal():
        manifest = {
            "policy": producer.POLICY,
            "version": 3,
            "dataset": "vibird",
            "language": "vi",
            "source_sha256": producer._source_hashes(root, data),
            "code_sha256": producer._code_hashes(),
            "database_sha256": {
                database: file_hash(data / "bird/train_databases" / database / f"{database}.sqlite")
                for database in ("train_db", "tune_db")
            },
            "counts": {"train": 2, "tune": 1, "fit_official": 2, "tune_official": 1},
            "output_sha256": {name: file_hash(out / name) for name in producer.OUTPUT_FILES},
        }
        manifest["manifest_sha256"] = producer._manifest_sha(manifest)
        write_json(out / "manifest.json", manifest)
        audit = {
            "model": "toy/model",
            "revision": "pinned-revision",
            "dataset_manifest_sha256": file_hash(out / "manifest.json"),
            "chat_template_sha256": hashlib.sha256(
                json.dumps(tokenizer.chat_template, ensure_ascii=False, sort_keys=True).encode()
            ).hexdigest(),
            "splits": {},
        }
        for name in ("train", "tune"):
            records = [
                json.loads(line)
                for line in (out / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
            ]
            entries = [
                json.loads(line)
                for line in (out / f"{name}_index.jsonl").read_text(encoding="utf-8").splitlines()
            ]
            lengths = []
            for record, entry in zip(records, entries, strict=True):
                prompt = tokenizer.apply_chat_template(
                    record["messages"][:2],
                    tokenize=True,
                    add_generation_prompt=True,
                    truncation=False,
                )
                full = tokenizer.apply_chat_template(
                    record["messages"], tokenize=True, add_generation_prompt=False, truncation=False
                )
                lengths.append(
                    {
                        "id": entry["id"],
                        "db_id": entry["db_id"],
                        "prompt_tokens": len(prompt),
                        "completion_tokens": len(full) - len(prompt),
                        "total_tokens": len(full),
                    }
                )
            lengths_path = out / f"{name}_token_lengths_qwen.jsonl"
            write_rows(lengths_path, lengths)
            summary = {
                "samples": len(lengths),
                "source_sha256": manifest["output_sha256"][f"{name}.jsonl"],
                "index_sha256": manifest["output_sha256"][f"{name}_index.jsonl"],
                "lengths_sha256": file_hash(lengths_path),
            }
            for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
                ordered = sorted(row[key] for row in lengths)
                summary[key] = {
                    "sum": sum(ordered),
                    "quantiles": {
                        str(p): ordered[math.ceil(len(ordered) * p / 100) - 1]
                        for p in (50, 95, 99, 100)
                    },
                }
            audit["splits"][name] = summary
        write_json(out / "token_audit_qwen.json", audit)

    seal()
    return root, data, out, tokenizer, seal


def test_exact_target_eos_newline_and_shift():
    tokenizer = ToyTokenizer()
    conversation = messages()
    encoded = encode_messages(conversation, tokenizer, 512)
    target = [label for label in encoded["labels"] if label != -100]
    assert (
        tokenizer.decode(target[:-1], skip_special_tokens=False, clean_up_tokenization_spaces=False)
        == conversation[2]["content"]
    )
    assert target[-1] == tokenizer.eos_token_id
    assert encoded["labels"][-1] == -100  # Template newline after EOS is not a target.
    assert (
        sum(value != -100 for value in encoded["labels"][1:]) == len(conversation[2]["content"]) + 1
    )
    assert len(encoded["input_ids"]) == len(encoded["labels"])


def test_padding_by_position_preserves_shared_eos_pad():
    tokenizer = ToyTokenizer()
    features = [
        encode_messages(messages(sql), tokenizer, 512) for sql in ("SELECT 1", "SELECT 12345")
    ]
    batch = pad_batch(features, tokenizer.pad_token_id, 8, 512)
    assert len(batch["input_ids"][0]) % 8 == 0
    for original, ids, labels, attention in zip(
        features, batch["input_ids"], batch["labels"], batch["attention_mask"], strict=True
    ):
        size = len(original["input_ids"])
        assert labels[:size] == original["labels"]
        assert 2 in labels[:size]
        assert labels[size:] == [-100] * (len(ids) - size)
        assert attention[size:] == [0] * (len(ids) - size)


@pytest.mark.parametrize("mode", ["prefix", "missing_eos", "double_eos", "wrong_content", "suffix"])
def test_corrupt_templates_fail(mode):
    class Broken(ToyTokenizer):
        def apply_chat_template(self, *args, **kwargs):
            ids = super().apply_chat_template(*args, **kwargs)
            if not kwargs["add_generation_prompt"]:
                if mode == "prefix":
                    ids[0] += 1
                elif mode == "missing_eos":
                    ids.remove(self.eos_token_id)
                elif mode == "double_eos":
                    ids.insert(-1, self.eos_token_id)
                elif mode == "wrong_content":
                    ids[-3] += 1
                else:
                    ids += self.text_ids("leak")
            return ids

    with pytest.raises(ValueError):
        encode_messages(messages(), Broken(), 512)


def test_context_and_role_boundaries():
    tokenizer = ToyTokenizer()
    feature = encode_messages(messages(), tokenizer, 512)
    with pytest.raises(ValueError, match="context"):
        encode_messages(messages(), tokenizer, len(feature["input_ids"]) - 1)
    with pytest.raises(ValueError, match="context"):
        pad_batch([feature], 2, 128, len(feature["input_ids"]))
    for malformed in (
        [],
        messages()[:2],
        [{"role": "user", "content": "x"}] * 3,
        [*messages()[:2], {"role": "assistant", "content": "  "}],
    ):
        with pytest.raises(ValueError):
            encode_messages(malformed, tokenizer, 512)
    invalid = {key: list(value) for key, value in feature.items()}
    invalid["labels"] = [-100] * len(invalid["labels"])
    with pytest.raises(ValueError):
        pad_batch([invalid], 2)


def test_complete_audit_is_json_safe_and_measures_supervision(package):
    root, data, out, tokenizer, _ = package
    result, examples = audit_dataset(root, data, tokenizer, 512)
    assert json.loads(json.dumps(result)) == result
    assert result["counts"] == {"train": 2, "tune": 1}
    assert result["database_counts"] == {"train": 1, "tune": 1}
    assert len(examples) == 3
    assert (
        result["splits"]["train"]["completion_tokens"]["sum"]
        - result["splits"]["train"]["supervised_tokens"]["sum"]
        == 2
    )
    assert {"longest_train", "shortest_train", "missing_evidence", "quoted_identifier"} <= result[
        "audit_selection"
    ]["representatives"].keys()
    assert all(
        row["post_eos_whitespace"] == "\n" and row["padding_masked"] and row["eos_supervised"]
        for row in examples
    )
    again, selected = audit_dataset(root, data, tokenizer, 512)
    assert again == result and selected == examples
    assert result["sqlite_verification"]["status"] == "not_requested"
    verified, _ = audit_dataset(root, data, tokenizer, 512, verify_sqlite=True)
    assert verified["sqlite_verification"]["status"] == "verified"
    assert len(verified["sqlite_verification"]["verified_sha256"]) == 2
    assert not any(key in result for key in ("messages", "input_ids", "labels"))
    assert result["token_statistics_policy"]["batch_size"] == 1
    assert result["token_statistics_policy"]["runtime_dataloader_padding_measured"] is False
    for split in result["splits"].values():
        assert (
            split["padded_tokens"]["sum"]
            == split["input_tokens"]["sum"] + split["padding_tokens"]["sum"]
        )
    for example in examples:
        assert example["padded_tokens"] == example["input_tokens"] + example["padding_tokens"]


@pytest.mark.parametrize("change", ["payload", "source", "template", "manifest", "sqlite"])
def test_changed_bytes_fail(package, change):
    root, data, out, tokenizer, _ = package
    if change == "template":
        tokenizer.chat_template = "changed"
    else:
        path = {
            "payload": out / "train.jsonl",
            "source": root / producer.ROOT_SOURCES["split"],
            "manifest": out / "manifest.json",
            "sqlite": data / "bird/train_databases/train_db/train_db.sqlite",
        }[change]
        path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError):
        audit_dataset(root, data, tokenizer, 512, verify_sqlite=change == "sqlite")


@pytest.mark.parametrize("change", ["prompt", "duplicate", "nonmember", "db_leak", "missing_tune"])
def test_consistently_rehashed_invalid_packages_fail(package, change):
    root, data, out, tokenizer, seal = package
    path = out / "train_index.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if change == "prompt":
        rows[0]["prompt_sha256"] = "0" * 64
    elif change == "duplicate":
        rows[1]["id"] = rows[0]["id"]
    elif change == "nonmember":
        rows[0]["id"] = "not-fit"
    elif change == "db_leak":
        rows[0]["db_id"] = "tune_db"
    else:
        split_path = root / producer.ROOT_SOURCES["split"]
        split = json.loads(split_path.read_bytes())
        split["subsets"]["tune"] = ["different-tune"]
        write_json(split_path, split)
    write_rows(path, rows)
    seal()
    with pytest.raises(ValueError):
        audit_dataset(root, data, tokenizer, 512)


@pytest.mark.parametrize(
    "field", ["id", "db_id", "total_tokens", "prompt_tokens", "completion_tokens"]
)
def test_rehashed_cached_length_drift_fails(package, field):
    root, data, out, tokenizer, _ = package
    path = out / "train_token_lengths_qwen.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    rows[0][field] = "wrong" if field in ("id", "db_id") else rows[0][field] + 1
    write_rows(path, rows)
    audit_path = out / "token_audit_qwen.json"
    audit = json.loads(audit_path.read_bytes())
    audit["splits"]["train"]["lengths_sha256"] = file_hash(path)
    write_json(audit_path, audit)
    with pytest.raises(ValueError):
        audit_dataset(root, data, tokenizer, 512)


def test_misaligned_cached_rows_and_absent_sources_fail(package):
    root, data, out, tokenizer, _ = package
    path = out / "train_token_lengths_qwen.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    write_rows(path, rows[:1])
    audit_path = out / "token_audit_qwen.json"
    audit = json.loads(audit_path.read_bytes())
    audit["splits"]["train"]["lengths_sha256"] = file_hash(path)
    write_json(audit_path, audit)
    with pytest.raises(ValueError, match="Misaligned"):
        audit_dataset(root, data, tokenizer, 512)
    (root / producer.ROOT_SOURCES["repairs"]).unlink()
    with pytest.raises(ValueError, match="regular"):
        audit_dataset(root, data, tokenizer, 512)


@pytest.mark.parametrize("binding", ["manifest", "summary", "metadata"])
def test_additional_provenance_bindings_fail(package, binding):
    root, data, out, tokenizer, seal = package
    if binding == "metadata":
        (out / "metadata.jsonl").write_text("{}\n", encoding="utf-8")
        seal()
    else:
        path = out / "token_audit_qwen.json"
        audit = json.loads(path.read_bytes())
        if binding == "manifest":
            audit["dataset_manifest_sha256"] = "0" * 64
        else:
            audit["splits"]["train"]["total_tokens"]["sum"] += 1
        write_json(path, audit)
    with pytest.raises(ValueError):
        audit_dataset(root, data, tokenizer, 512)


def test_symlinked_artifact_is_not_trusted(package):
    root, data, out, tokenizer, _ = package
    path = out / "train.jsonl"
    target = out / "original-train.jsonl"
    target.write_bytes(path.read_bytes())
    path.unlink()
    try:
        path.symlink_to(target)
    except OSError:
        pytest.skip("Creating symlinks requires local OS privileges")
    with pytest.raises(ValueError, match="symlink"):
        audit_dataset(root, data, tokenizer, 512)


def test_late_record_context_failure_is_not_sampled_away(package):
    root, data, out, tokenizer, _ = package
    shortest = encode_messages(messages('SELECT "value"'), tokenizer, 512)
    with pytest.raises(ValueError, match="context"):
        audit_dataset(
            root, data, tokenizer, len(shortest["input_ids"]), audit_count=0, pad_to_multiple_of=1
        )


def _drifted_code(monkeypatch):
    changed = {**producer._code_hashes(), "vitext2sql/prompts.py": "0" * 64}
    monkeypatch.setattr(producer, "_code_hashes", lambda: changed)


def _frozen_prompts(out):
    prompts = {}
    for name in ("train", "tune"):
        rows = (out / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
        index = (out / f"{name}_index.jsonl").read_text(encoding="utf-8").splitlines()
        for row, entry in zip(rows, index, strict=True):
            prompts[json.loads(entry)["id"]] = json.loads(row)["messages"][:2]
    return prompts


def test_changed_producer_code_requires_identical_regenerated_prompts(package, monkeypatch):
    root, data, out, tokenizer, _ = package
    frozen = _frozen_prompts(out)
    _drifted_code(monkeypatch)
    monkeypatch.setattr(audit, "_prompt_inputs", lambda out, data: (frozen, None))
    monkeypatch.setattr(audit, "_expected_prompt", lambda example, _: example)
    result, _ = audit_dataset(root, data, tokenizer, 512)
    assert result["verification_scope"]["producer_code"] == "changed_prompts_regenerated"
    assert result["verification_scope"]["prompts_regenerated"] == 3
    assert set(result["producer_code_drift"]) == {"vitext2sql/prompts.py"}

    frozen["fit-long"] = [frozen["fit-long"][0], {"role": "user", "content": "changed"}]
    with pytest.raises(ValueError, match="no longer reproduces the frozen train prompt: fit-long"):
        audit_dataset(root, data, tokenizer, 512)


def test_unchanged_producer_code_skips_regeneration(package, monkeypatch):
    root, data, _, tokenizer, _ = package

    def fail(*_):
        raise AssertionError("prompts must not be regenerated without code drift")

    monkeypatch.setattr(audit, "_prompt_inputs", fail)
    result, _ = audit_dataset(root, data, tokenizer, 512)
    assert result["producer_code_drift"] == {}
    assert result["verification_scope"]["prompts_regenerated"] == 0
