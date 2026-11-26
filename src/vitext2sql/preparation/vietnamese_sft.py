"""Package Vietnamese ViBIRD fit/tune examples with the inference-time prompt.

The English v4 preparation is an input, not a source of Vietnamese prompts.  The
fixed split remains authoritative even when English preparation recovered a row.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import vitext2sql.column_descriptions as column_descriptions_module
import vitext2sql.data as data_module
import vitext2sql.executor as executor_module
import vitext2sql.prompts as prompts_module
import vitext2sql.schema as schema_module
from vitext2sql.column_descriptions import load_column_descriptions, select_grounded_evidence
from vitext2sql.data import load_examples
from vitext2sql.prompts import zero_shot_messages

POLICY = "bird-vietnamese-sft-verified-v3"
ENGLISH_POLICY = "bird-english-sft-verified-v4"
OUTPUT_DIR = Path("processed/vibird_sft_vi")
ENGLISH_DIR = Path("processed/vibird_sft_en")
OUTPUT_FILES = (
    "train.jsonl", "train_index.jsonl", "tune.jsonl", "tune_index.jsonl",
    "metadata.jsonl", "review.jsonl",
)
ROOT_SOURCES = {
    "split": "splits/vibird_train.json",
    "repairs": "notebooks/data_preparation/curated_repairs.json",
    "semantic_reviews": "notebooks/data_preparation/semantic_review.json",
    "evidence_rules": "notebooks/data_preparation/verified_evidence_rules.json",
    "column_notes": "notebooks/data_preparation/verified_column_notes.json",
}
DATA_SOURCES = {
    "train": "vibird/vibird_train.json",
    "dev": "vibird/vibird_dev.json",
    "english_report": "processed/vibird_sft_en/report.json",
    "english_clean": "processed/vibird_sft_en/clean.jsonl",
    "english_metadata": "processed/vibird_sft_en/column_descriptions.jsonl",
}


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _canonical(value) -> bytes:
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return text.encode("utf-8")


def _digest(value) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def _write_jsonl(path: Path, rows) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def _indexed(rows, key, label):
    result = {}
    for row in rows:
        identifier = key(row)
        if not isinstance(identifier, str) or not identifier.strip() or identifier in result:
            raise ValueError(f"Invalid or duplicate ID in {label}: {identifier!r}")
        result[identifier] = row
    return result


def _source_hashes(root: Path, data_dir: Path) -> dict[str, str]:
    return {
        **{f"root/{path}": _sha256(root / path) for path in ROOT_SOURCES.values()},
        **{f"data/{path}": _sha256(data_dir / path) for path in DATA_SOURCES.values()},
    }


def _code_hashes() -> dict[str, str]:
    files = {
        "vietnamese_sft.py": Path(__file__),
        "vitext2sql/data.py": Path(data_module.__file__),
        "vitext2sql/prompts.py": Path(prompts_module.__file__),
        "vitext2sql/column_descriptions.py": Path(column_descriptions_module.__file__),
        "vitext2sql/schema.py": Path(schema_module.__file__),
        "vitext2sql/executor.py": Path(executor_module.__file__),
    }
    return {name: _sha256(path) for name, path in files.items()}


def _load_inputs(root: Path, data_dir: Path):
    hashes = _source_hashes(root, data_dir)
    source = json.loads((data_dir / DATA_SOURCES["train"]).read_bytes())
    raw = _indexed(source, lambda row: row["id"], "raw train")
    split = json.loads((root / ROOT_SOURCES["split"]).read_bytes())
    subsets = split["subsets"]
    ids = {}
    for name in ("fit", "tune"):
        values = subsets[name]
        if not isinstance(values, list) or not values:
            raise ValueError(f"Split {name} must be a nonempty ID list")
        ids[name] = set(_indexed(values, lambda value: value, name))
        if not ids[name] <= raw.keys():
            raise ValueError(f"Split {name} contains IDs absent from raw train")
        if name in split.get("counts", {}) and split["counts"][name] != len(ids[name]):
            raise ValueError(f"Split {name} count does not match its IDs")
    if ids["fit"] & ids["tune"]:
        raise ValueError("Official fit and tune IDs overlap")
    databases = {name: {raw[qid]["db_id"] for qid in ids[name]} for name in ids}
    if databases["fit"] & databases["tune"]:
        raise ValueError("Official fit and tune databases overlap")
    dev_rows = json.loads((data_dir / DATA_SOURCES["dev"]).read_bytes())
    dev = _indexed(dev_rows, lambda row: row["id"], "raw dev")
    dev_dbs = {row["db_id"] for row in dev_rows}
    if any(not isinstance(db, str) or not db.strip() for db in dev_dbs):
        raise ValueError("Development database IDs must be nonblank strings")
    if dev.keys() & (ids["fit"] | ids["tune"]):
        raise ValueError("Development and official fit/tune IDs overlap")
    if dev_dbs & (databases["fit"] | databases["tune"]):
        raise ValueError("Development and official fit/tune databases overlap")


    report = json.loads((data_dir / DATA_SOURCES["english_report"]).read_bytes())
    if report.get("policy") != ENGLISH_POLICY:
        raise ValueError("English preparation must be rebuilt with the verified v4 policy")
    report_sources = {
        "source_sha256": hashes[f"data/{DATA_SOURCES['train']}"],
        "dev_sha256": hashes[f"data/{DATA_SOURCES['dev']}"],
        "split_sha256": hashes[f"root/{ROOT_SOURCES['split']}"],
        **{f"{name}_sha256": hashes[f"root/{ROOT_SOURCES[name]}"]
           for name in ("repairs", "semantic_reviews", "evidence_rules", "column_notes")},
    }
    if any(report.get(name) != digest for name, digest in report_sources.items()):
        raise ValueError("English v4 report does not match its current source files")
    for name, source_key in (("clean.jsonl", "english_clean"),
                             ("column_descriptions.jsonl", "english_metadata")):
        if report.get("output_sha256", {}).get(name) != hashes[f"data/{DATA_SOURCES[source_key]}"]:
            raise ValueError(f"English v4 output is missing or changed: {name}")
    metadata_dev_dbs = {
        row["db_id"] for row in _read_jsonl(data_dir / DATA_SOURCES["english_metadata"])
        if row.get("split") == "dev"
    }
    if any(not isinstance(db, str) or not db.strip() for db in metadata_dev_dbs):
        raise ValueError("Development metadata database IDs must be nonblank strings")
    if metadata_dev_dbs & (databases["fit"] | databases["tune"]):
        raise ValueError("Development metadata and official fit/tune databases overlap")
    dev_counts = {
        "dev": len(dev), "dev_databases": len(dev_dbs),
        "dev_metadata_databases": len(metadata_dev_dbs),
    }


    repair_file = json.loads((root / ROOT_SOURCES["repairs"]).read_bytes())
    if repair_file.get("source_sha256") != hashes[f"data/{DATA_SOURCES['train']}"]:
        raise ValueError("Curated repairs do not match raw train")
    repairs = repair_file["repairs"]
    clean = _read_jsonl(data_dir / DATA_SOURCES["english_clean"])
    clean_by_id = _indexed(clean, lambda row: row["sample"]["id"], "English clean")
    for qid, item in clean_by_id.items():
        sample = item["sample"]
        if qid not in raw or sample["db_id"] != raw[qid]["db_id"] or item.get("status") != "clean":
            raise ValueError(f"English clean does not match raw train: {qid}")
        expected_repair = repairs.get(qid)
        if item.get("curated_repair") != expected_repair:
            raise ValueError(f"English clean repair provenance does not match: {qid}")
        original_sql = raw[qid]["SQL"]
        expected_sql = original_sql
        if expected_repair and "sql_literal" in expected_repair:
            literal = expected_repair["sql_literal"]
            old = "'" + literal["old"].replace("'", "''") + "'"
            new = "'" + literal["new"].replace("'", "''") + "'"
            if old not in original_sql or old == new:
                raise ValueError(f"Invalid curated SQL literal for {qid}")
            expected_sql = original_sql.replace(old, new)
        if sample.get("SQL") != expected_sql:
            raise ValueError(f"Unverified SQL change in English clean: {qid}")

    examples = _indexed(load_examples("vibird", "train", "vi", data_dir),
                        lambda ex: ex.id, "loaded Vietnamese train")
    if examples.keys() != raw.keys():
        raise ValueError("Vietnamese loader does not match raw train IDs")
    used_ids = (ids["fit"] & clean_by_id.keys()) | ids["tune"]
    db_paths = {}
    for qid in used_ids:
        ex = examples[qid]
        if ex.db_id != raw[qid]["db_id"]:
            raise ValueError(f"Vietnamese loader database mismatch: {qid}")
        if not isinstance(ex.question, str) or not ex.question.strip():
            raise ValueError(f"Blank Vietnamese question: {qid}")
        if not isinstance(ex.gold_sql, str) or not ex.gold_sql.strip():
            raise ValueError(f"Blank SQL label: {qid}")
        if ex.meta.get("evidence_source") not in {
            "vi", "vi_translated_en", "en_fallback", "missing"
        }:
            raise ValueError(f"Missing Vietnamese evidence provenance: {qid}")
        if ex.db_id in db_paths and db_paths[ex.db_id] != ex.db_path:
            raise ValueError(f"Multiple database paths for {ex.db_id}")
        db_paths[ex.db_id] = ex.db_path
    db_hashes = {db: _sha256(path) for db, path in sorted(db_paths.items())}
    return hashes, ids, raw, clean_by_id, examples, db_hashes, dev_counts


def _make_record(ex, descriptions, repair=None):
    # Keep gold out of both selectors even if their implementations later change.
    prompt_ex = replace(ex, gold_sql="")
    facts = select_grounded_evidence(prompt_ex, descriptions)
    messages = zero_shot_messages(prompt_ex, descriptions=descriptions)
    prompt_hash = _digest(messages)
    messages.append({"role": "assistant", "content": f"```sql\n{ex.gold_sql.strip()}\n```"})
    meta = dict(ex.meta)
    meta["grounded_evidence"] = [
        {"id": fact.rule_id, "source": fact.source, "text": fact.text} for fact in facts
    ]
    if repair is not None:
        meta["curated_repair"] = repair
    return {
        "record": {"messages": messages},
        "index": {"id": ex.id, "db_id": ex.db_id, "meta": meta, "prompt_sha256": prompt_hash},
        "question": ex.question,
        "evidence": ex.evidence or " ".join(fact.text for fact in facts),
        "sql": ex.gold_sql.strip(),
    }


def _group_key(item):
    return item["index"]["db_id"], item["index"]["prompt_sha256"]


def _review(item, split, reason, **details):
    return {"id": item["index"]["id"], "db_id": item["index"]["db_id"],
            "split": split, "reason": reason, "question": item["question"],
            "evidence": item["evidence"], "sql": item["sql"],
            "meta": item["index"]["meta"], **details}


def _manifest_sha(manifest):
    return _digest({key: value for key, value in manifest.items() if key != "manifest_sha256"})


def build_vietnamese_sft(root, data_dir):
    """Build fit-only training and complete official tune records; return the manifest.

    Outputs are staged on the same filesystem and individually replaced atomically,
    with the manifest committed last. An interrupted commit is rejected by the reader.
    """
    root, data_dir = Path(root), Path(data_dir)
    sources, ids, raw, clean, examples, databases, dev_counts = _load_inputs(root, data_dir)
    code_hashes = _code_hashes()
    descriptions = load_column_descriptions(data_dir / DATA_SOURCES["english_metadata"])
    # schema_text is cached by path; a repeated build must see the current SQLite file.
    schema_module.schema_text.cache_clear()
    train_groups = defaultdict(list)
    tune_groups = defaultdict(list)
    for qid in raw:
        if qid in ids["fit"] and qid in clean:
            item = clean[qid]
            ex = replace(examples[qid], gold_sql=item["sample"]["SQL"])
            candidate = _make_record(ex, descriptions, item.get("curated_repair"))
            candidate["old_literal"] = None
            repair = item.get("curated_repair") or {}
            literal = repair.get("sql_literal")
            if (literal and any(value in candidate["evidence"] for value in
                                (literal["old"], literal["old"].replace("'", "''")))):
                candidate["old_literal"] = literal["old"]
            train_groups[_group_key(candidate)].append(candidate)
        elif qid in ids["tune"]:
            candidate = _make_record(examples[qid], descriptions)
            tune_groups[_group_key(candidate)].append(candidate)

    train, review = [], []
    for group in train_groups.values():
        if len({item["sql"] for item in group}) > 1:
            for item in group:
                review.append(_review(item, "train", "conflicting_sql_for_same_prompt",
                                      collision_ids=[other["index"]["id"] for other in group],
                                      old_literal=item["old_literal"]))
            continue
        first = None
        for item in group:
            if item["old_literal"] is not None:
                review.append(_review(item, "train", "old_literal_in_input_evidence",
                                      old_literal=item["old_literal"]))
            elif first is None:
                train.append(item)
                first = item
            else:
                review.append(_review(item, "train", "exact_duplicate",
                                      duplicate_of=first["index"]["id"]))
    tune = []
    for group in tune_groups.values():
        tune.extend(group)
        if len(group) > 1:
            for item in group:
                review.append(_review(item, "tune", "validation_input_collision",
                                      collision_ids=[other["index"]["id"] for other in group],
                                      conflicting_sql=len({other["sql"] for other in group}) > 1))

    # Restore raw source order after grouping, including every tune row exactly once.
    order = {qid: position for position, qid in enumerate(raw)}
    train.sort(key=lambda item: order[item["index"]["id"]])
    tune.sort(key=lambda item: order[item["index"]["id"]])
    review.sort(key=lambda item: (order[item["id"]], item["reason"]))
    if {item["index"]["id"] for item in tune} != ids["tune"]:
        raise ValueError("Tune output does not cover the entire official subset")

    out = data_dir / OUTPUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".stage-", dir=out) as tmp:
        stage = Path(tmp)
        for name, records in (("train", train), ("tune", tune)):
            _write_jsonl(stage / f"{name}.jsonl", (item["record"] for item in records))
            _write_jsonl(stage / f"{name}_index.jsonl", (item["index"] for item in records))
        shutil.copyfile(data_dir / DATA_SOURCES["english_metadata"], stage / "metadata.jsonl")
        _write_jsonl(stage / "review.jsonl", review)
        counts = {
            "train": len(train), "tune": len(tune), "review": len(review),
            **dev_counts,
            "fit_official": len(ids["fit"]), "tune_official": len(ids["tune"]),
            "english_clean": len(clean), "clean_in_fit": len(ids["fit"] & clean.keys()),
            "excluded_clean_outside_fit": len(clean.keys() - ids["fit"]),
            "train_conflicting_sql": sum(r["reason"] == "conflicting_sql_for_same_prompt"
                                         for r in review),
            "train_duplicate": sum(r["reason"] == "exact_duplicate" for r in review),
            "train_old_literal": sum(r.get("old_literal") is not None for r in review),
            "tune_collision": sum(r["reason"] == "validation_input_collision" for r in review),
        }
        manifest = {
            "policy": POLICY, "version": 3, "language": "vi", "dataset": "vibird",
            "source_sha256": sources, "code_sha256": code_hashes,
            "database_sha256": databases, "counts": counts,
            "output_sha256": {name: _sha256(stage / name) for name in OUTPUT_FILES},
        }
        manifest["manifest_sha256"] = _manifest_sha(manifest)
        (stage / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        # Do not publish a mixture derived from sources modified during the build.
        db_paths = {ex.db_id: ex.db_path for ex in examples.values() if ex.db_id in databases}
        if (_source_hashes(root, data_dir) != sources or _code_hashes() != code_hashes
                or any(_sha256(db_paths[db]) != digest for db, digest in databases.items())):
            raise ValueError("Source, code or database changed during Vietnamese SFT build")
        for name in (*OUTPUT_FILES, "manifest.json"):
            (stage / name).replace(out / name)
    return manifest


def peek_vietnamese_sft_manifest(data_dir):
    """Read only the manifest for display; this does not validate the dataset.

    The self-hash detects accidental manifest edits, not changed inputs, databases,
    prompts or outputs. Use read_vietnamese_sft on cloud before relying on data.
    """
    path = Path(data_dir) / OUTPUT_DIR / "manifest.json"
    manifest = json.loads(path.read_bytes())
    if (manifest.get("policy") != POLICY or manifest.get("version") != 3
            or manifest.get("dataset") != "vibird" or manifest.get("language") != "vi"
            or manifest.get("manifest_sha256") != _manifest_sha(manifest)):
        raise ValueError("Vietnamese SFT manifest is invalid or has changed")
    return manifest


def read_vietnamese_sft(root, data_dir):
    """Validate the complete package against current inputs and return its manifest.

    Missing, changed or inconsistent sources, code, databases, files and manifest
    are errors rather than silently returning a stale dataset.
    """
    root, data_dir = Path(root), Path(data_dir)
    out = data_dir / OUTPUT_DIR
    manifest = peek_vietnamese_sft_manifest(data_dir)
    sources, ids, _, clean, examples, databases, dev_counts = _load_inputs(root, data_dir)
    if (manifest.get("source_sha256") != sources or manifest.get("code_sha256") != _code_hashes()
            or manifest.get("database_sha256") != databases):
        raise ValueError("Vietnamese SFT source, prompt code or database has changed")
    hashes = manifest.get("output_sha256")
    if not isinstance(hashes, dict) or set(hashes) != set(OUTPUT_FILES):
        raise ValueError("Vietnamese SFT manifest has an invalid output list")
    for name in OUTPUT_FILES:
        if _sha256(out / name) != hashes[name]:
            raise ValueError(f"Vietnamese SFT output changed: {name}")
    if hashes["metadata.jsonl"] != sources[f"data/{DATA_SOURCES['english_metadata']}"]:
        raise ValueError("Vietnamese metadata differs from verified English metadata")
    counts = manifest["counts"]
    expected_counts = {
        "fit_official": len(ids["fit"]), "tune_official": len(ids["tune"]),
        **dev_counts,
        "english_clean": len(clean), "clean_in_fit": len(ids["fit"] & clean.keys()),
        "excluded_clean_outside_fit": len(clean.keys() - ids["fit"]),
    }
    if any(counts.get(key) != value for key, value in expected_counts.items()):
        raise ValueError("Vietnamese SFT manifest source counts do not match inputs")
    descriptions = load_column_descriptions(out / "metadata.jsonl")
    schema_module.schema_text.cache_clear()
    index_ids = {}
    for name in ("train", "tune"):
        records = _read_jsonl(out / f"{name}.jsonl")
        index = _read_jsonl(out / f"{name}_index.jsonl")
        indexed = _indexed(index, lambda row: row["id"], f"{name} index")
        index_ids[name] = set(indexed)
        if len(records) != len(index) or len(records) != counts[name]:
            raise ValueError(f"Vietnamese {name} records and index are misaligned")
        for record, entry in zip(records, index, strict=True):
            qid = entry["id"]
            if qid not in examples or entry["db_id"] != examples[qid].db_id:
                raise ValueError(f"Vietnamese {name} index database mismatch: {qid}")
            sql = clean[qid]["sample"]["SQL"] if name == "train" and qid in clean else (
                examples[qid].gold_sql
            )
            messages = record["messages"]
            prompt_ex = replace(examples[qid], gold_sql="")
            expected_prompt = zero_shot_messages(prompt_ex, descriptions=descriptions)
            expected_facts = [
                {"id": fact.rule_id, "source": fact.source, "text": fact.text}
                for fact in select_grounded_evidence(prompt_ex, descriptions)
            ]
            expected_repair = (
                clean[qid].get("curated_repair") if name == "train" and qid in clean else None
            )
            if ([message["role"] for message in messages] != ["system", "user", "assistant"]
                    or _digest(messages[:2]) != entry["prompt_sha256"]
                    or messages[:2] != expected_prompt
                    or messages[2]["content"] != f"```sql\n{sql.strip()}\n```"
                    or entry["meta"].get("evidence_source")
                    != examples[qid].meta.get("evidence_source")
                    or entry["meta"].get("grounded_evidence") != expected_facts
                    or entry["meta"].get("curated_repair") != expected_repair):
                raise ValueError(f"Vietnamese {name} prompt/index mismatch: {qid}")
        if name == "tune" and indexed.keys() != ids["tune"]:
            raise ValueError("Vietnamese tune index does not cover official tune")
        if name == "train" and not indexed.keys() <= ids["fit"] & clean.keys():
            raise ValueError("Vietnamese training index includes IDs outside official fit/clean")
    review = _read_jsonl(out / "review.jsonl")
    review_by_id = _indexed(review, lambda row: row["id"], "Vietnamese review")
    review_train, review_tune = set(), set()
    for qid, row in review_by_id.items():
        if qid not in examples or row["db_id"] != examples[qid].db_id:
            raise ValueError(f"Vietnamese review database mismatch: {qid}")
        if row["split"] == "train" and row["reason"] in {
            "conflicting_sql_for_same_prompt", "exact_duplicate", "old_literal_in_input_evidence"
        }:
            review_train.add(qid)
        elif row["split"] == "tune" and row["reason"] == "validation_input_collision":
            review_tune.add(qid)
        else:
            raise ValueError(f"Invalid Vietnamese review decision: {qid}")
    if (review_train & index_ids["train"]
            or review_train | index_ids["train"] != ids["fit"] & clean.keys()
            or not review_tune <= ids["tune"]):
        raise ValueError("Vietnamese review decisions do not partition fit or match tune")
    expected_review_counts = {
        "review": len(review),
        "train_conflicting_sql": sum(r["reason"] == "conflicting_sql_for_same_prompt"
                                     for r in review),
        "train_duplicate": sum(r["reason"] == "exact_duplicate" for r in review),
        "train_old_literal": sum(r.get("old_literal") is not None for r in review),
        "tune_collision": sum(r["reason"] == "validation_input_collision" for r in review),
    }
    if any(counts.get(key) != value for key, value in expected_review_counts.items()):
        raise ValueError("Vietnamese review counts do not match manifest")
    db_paths = {ex.db_id: ex.db_path for ex in examples.values() if ex.db_id in databases}
    if (_source_hashes(root, data_dir) != sources or _code_hashes() != manifest["code_sha256"]
            or any(_sha256(db_paths[db]) != digest for db, digest in databases.items())
            or any(_sha256(out / name) != digest for name, digest in hashes.items())):
        raise ValueError("Vietnamese SFT inputs or outputs changed during validation")
    return manifest
