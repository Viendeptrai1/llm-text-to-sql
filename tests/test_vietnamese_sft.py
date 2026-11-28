"""Small fixtures exercise Vietnamese packaging without downloaded data or a GPU."""

import hashlib
import json
import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest

from vitext2sql.column_descriptions import load_column_descriptions, select_grounded_evidence
from vitext2sql.data import load_examples
from vitext2sql.preparation import vietnamese_sft as vi
from vitext2sql.prompts import zero_shot_messages


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8"
    )


def _rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _refresh_report(root, data_dir):
    report = {
        "policy": vi.ENGLISH_POLICY,
        "source_sha256": _hash(data_dir / vi.DATA_SOURCES["train"]),
        "dev_sha256": _hash(data_dir / vi.DATA_SOURCES["dev"]),
        "split_sha256": _hash(root / vi.ROOT_SOURCES["split"]),
        **{
            f"{name}_sha256": _hash(root / vi.ROOT_SOURCES[name])
            for name in ("repairs", "semantic_reviews", "evidence_rules", "column_notes")
        },
        "output_sha256": {
            "clean.jsonl": _hash(data_dir / vi.DATA_SOURCES["english_clean"]),
            "column_descriptions.jsonl": _hash(data_dir / vi.DATA_SOURCES["english_metadata"]),
        },
    }
    _json(data_dir / vi.DATA_SOURCES["english_report"], report)


@pytest.fixture
def corpus(tmp_path):
    root, data_dir = tmp_path / "repo", tmp_path / "data"

    def row(qid, db, question, sql, vi_evidence="", en_evidence=""):
        return {
            "id": qid,
            "db_id": db,
            "question": "English question " + qid,
            "question_vi": question,
            "SQL": sql,
            "evidence": en_evidence,
            "evidence_vi": vi_evidence,
            "translation_method": "fixture",
        }

    raw = [
        row("a", "fitdb", "Hãy hiển thị grade", "SELECT grade FROM item"),
        row("b", "fitdb", "Hãy hiển thị grade", "SELECT grade FROM item"),
        row("c", "fitdb", "Có bao nhiêu?", "SELECT 1", "Dùng số lượng."),
        row("d", "fitdb", "Có bao nhiêu?", "SELECT 2", "Dùng số lượng."),
        row(
            "e",
            "fitdb",
            "Loại trà nào?",
            "SELECT kind FROM item WHERE kind = 'tea'",
            "Loại 'tea' là trà.",
        ),
        row(
            "f",
            "fitdb",
            "Loại táo nào?",
            "SELECT kind FROM item WHERE kind = 'apple'",
            "Trả về loại táo.",
        ),
        row(
            "g",
            "fitdb",
            "Loại cà phê nào?",
            "SELECT kind FROM item WHERE kind = 'coffee'",
            "",
            "The stored value is 'coffee'.",
        ),
        row("h", "fitdb", "Tìm grade phù hợp", "SELECT kind FROM item WHERE kind = 'good'"),
        row("x", "fitdb", "Không thuộc fit", "SELECT 7"),
        row("t1", "tunedb", "Đếm grade", "SELECT 1"),
        row("t2", "tunedb", "Đếm grade", "SELECT 2"),
        row("t3", "tunedb", "Giá trị nào?", "SELECT 3", "Không", "Use English evidence."),
    ]
    _json(data_dir / vi.DATA_SOURCES["train"], raw)
    _json(
        data_dir / vi.DATA_SOURCES["dev"],
        [
            {
                "id": "dev1",
                "db_id": "devdb",
                "question_vi": "",
                "SQL": "DEV_SQL_SENTINEL",
                "evidence_vi": "DEV_EVIDENCE_SENTINEL",
            },
            {"id": "dev2", "db_id": "devdb", "question_vi": None, "SQL": None},
        ],
    )
    _json(
        root / vi.ROOT_SOURCES["split"],
        {
            "subsets": {
                "fit": ["a", "b", "c", "d", "e", "f", "g", "h"],
                "tune": ["t1", "t2", "t3"],
            },
            "excluded": {"x": "not fit"},
            "counts": {"fit": 8, "tune": 3, "excluded": 1},
        },
    )
    repairs = {
        "e": {"sql_literal": {"table": "item", "column": "kind", "old": "tea", "new": "TEA"}},
        "f": {"sql_literal": {"table": "item", "column": "kind", "old": "apple", "new": "APPLE"}},
        "g": {"sql_literal": {"table": "item", "column": "kind", "old": "coffee", "new": "COFFEE"}},
        "h": {"sql_literal": {"table": "item", "column": "kind", "old": "good", "new": "GOOD"}},
    }
    _json(
        root / vi.ROOT_SOURCES["repairs"],
        {
            "source_sha256": _hash(data_dir / vi.DATA_SOURCES["train"]),
            "repairs": repairs,
        },
    )
    for name in ("semantic_reviews", "evidence_rules", "column_notes"):
        _json(root / vi.ROOT_SOURCES[name], {})
    clean = []
    for source in raw:
        if source["id"] not in {"a", "b", "c", "d", "e", "f", "g", "h", "x"}:
            continue
        sample = dict(source)
        repair = repairs.get(source["id"])
        if repair:
            literal = repair["sql_literal"]
            sample["SQL"] = sample["SQL"].replace(
                "'" + literal["old"] + "'", "'" + literal["new"] + "'"
            )
        item = {"sample": sample, "status": "clean", "reason": "verified"}
        if repair:
            item["curated_repair"] = repair
        clean.append(item)
    _jsonl(data_dir / vi.DATA_SOURCES["english_clean"], clean)
    metadata = [
        {
            "split": "train",
            "db_id": db,
            "table": "item",
            "column": "grade",
            "column_description": "The student grade.",
            "csv": f"{db}/item.csv",
            "evidence_rules": [
                {
                    "id": f"{db}-grade",
                    "text": "B means good.",
                    "source": f"{db}/item.csv",
                    "triggers": ["grade"],
                }
            ],
        }
        for db in ("fitdb", "tunedb")
    ]
    metadata.append(
        {
            "split": "train",
            "db_id": "fitdb",
            "table": "item",
            "column": "kind",
            "column_description": "",
            "source_note": "Kinds come from the source CSV.",
            "csv": "fitdb/item.csv",
        }
    )
    metadata.append(
        {
            "split": "dev",
            "db_id": "devdb",
            "table": "item",
            "column": "grade",
            "column_description": "DEV_DESCRIPTION_SENTINEL",
            "csv": "devdb/item.csv",
        }
    )
    _jsonl(data_dir / vi.DATA_SOURCES["english_metadata"], metadata)
    for db in ("fitdb", "tunedb"):
        path = data_dir / "bird" / "train_databases" / db / f"{db}.sqlite"
        path.parent.mkdir(parents=True)
        with sqlite3.connect(path) as conn:
            conn.execute("CREATE TABLE item (grade TEXT, kind TEXT)")
    _refresh_report(root, data_dir)
    return root, data_dir


def test_fit_tune_provenance_and_review(corpus):
    root, data_dir = corpus
    manifest = vi.build_vietnamese_sft(root, data_dir)
    assert vi.read_vietnamese_sft(root, data_dir) == manifest
    out = data_dir / vi.OUTPUT_DIR
    train, train_index = _rows(out / "train.jsonl"), _rows(out / "train_index.jsonl")
    tune, tune_index = _rows(out / "tune.jsonl"), _rows(out / "tune_index.jsonl")
    review = _rows(out / "review.jsonl")
    assert [row["id"] for row in train_index] == ["a", "f", "h"]
    assert [row["id"] for row in tune_index] == ["t1", "t2", "t3"]
    assert {row["db_id"] for row in train_index}.isdisjoint(row["db_id"] for row in tune_index)
    assert manifest["counts"]["train"] == 3
    assert manifest["counts"]["tune"] == manifest["counts"]["tune_official"] == 3
    assert manifest["counts"]["dev"] == 2
    assert manifest["counts"]["dev_databases"] == 1
    assert manifest["counts"]["dev_metadata_databases"] == 1
    assert f"data/{vi.DATA_SOURCES['dev']}" in manifest["source_sha256"]
    assert manifest["counts"]["excluded_clean_outside_fit"] == 1
    assert manifest["counts"]["train_conflicting_sql"] == 2
    assert manifest["counts"]["train_duplicate"] == 1
    assert manifest["counts"]["train_old_literal"] == 2
    assert manifest["counts"]["tune_collision"] == 2
    by_id = {row["id"]: row for row in review}
    assert by_id["b"]["reason"] == "exact_duplicate" and by_id["b"]["duplicate_of"] == "a"
    assert by_id["c"]["reason"] == by_id["d"]["reason"] == "conflicting_sql_for_same_prompt"
    assert by_id["e"]["reason"] == "old_literal_in_input_evidence"
    assert by_id["e"]["old_literal"] == "tea"
    assert by_id["g"]["reason"] == "old_literal_in_input_evidence"
    assert by_id["g"]["meta"]["evidence_source"] == "en_fallback"
    assert by_id["g"]["evidence"] == "The stored value is 'coffee'."
    assert by_id["g"]["sql"] == "SELECT kind FROM item WHERE kind = 'COFFEE'"
    assert by_id["t1"]["reason"] == "validation_input_collision"
    assert by_id["e"]["evidence"] == "Loại 'tea' là trà."
    assert by_id["e"]["sql"] == "SELECT kind FROM item WHERE kind = 'TEA'"
    assert by_id["t2"]["conflicting_sql"] is True
    assert train[1]["messages"][-1]["content"] == (
        "```sql\nSELECT kind FROM item WHERE kind = 'APPLE'\n```"
    )
    assert train_index[1]["meta"]["curated_repair"]["sql_literal"]["old"] == "apple"
    assert tune[1]["messages"][-1]["content"] == "```sql\nSELECT 2\n```"
    assert train_index[0]["meta"]["evidence_source"] == "missing"
    assert train_index[0]["meta"]["grounded_evidence"] == []
    assert "External knowledge: Không có thông tin." in train[0]["messages"][1]["content"]
    assert tune_index[2]["meta"]["evidence_source"] == "en_fallback"
    assert "Use English evidence." in tune[2]["messages"][1]["content"]
    assert (out / "metadata.jsonl").read_bytes() == (
        data_dir / vi.DATA_SOURCES["english_metadata"]
    ).read_bytes()
    assert "source_note" in (out / "metadata.jsonl").read_text(encoding="utf-8")


def test_shared_prompt_selection_never_uses_gold(corpus):
    root, data_dir = corpus
    vi.build_vietnamese_sft(root, data_dir)
    out = data_dir / vi.OUTPUT_DIR
    examples = {ex.id: ex for ex in load_examples("vibird", "train", "vi", data_dir)}
    descriptions = load_column_descriptions(out / "metadata.jsonl")
    for split in ("train", "tune"):
        index = _rows(out / f"{split}_index.jsonl")
        records = _rows(out / f"{split}.jsonl")
        for record, entry in zip(records, index, strict=True):
            ex = examples[entry["id"]]
            different_gold = replace(ex, gold_sql="SELECT 'this must never enter the prompt'")
            assert zero_shot_messages(ex, descriptions=descriptions) == zero_shot_messages(
                different_gold, descriptions=descriptions
            )
            assert select_grounded_evidence(ex, descriptions) == select_grounded_evidence(
                different_gold, descriptions
            )
            assert record["messages"][:2] == zero_shot_messages(ex, descriptions=descriptions)
            assert "this must never enter the prompt" not in record["messages"][1]["content"]
            assert "English question" not in record["messages"][1]["content"]
    train = _rows(out / "train.jsonl")
    assert "External knowledge: Không có thông tin." in train[0]["messages"][1]["content"]


def test_rebuild_uses_current_schema_instead_of_cached_schema(corpus):
    root, data_dir = corpus
    vi.build_vietnamese_sft(root, data_dir)
    path = data_dir / "bird/train_databases/fitdb/fitdb.sqlite"
    with sqlite3.connect(path) as conn:
        conn.execute("ALTER TABLE item ADD COLUMN fresh_column INTEGER")
    manifest = vi.build_vietnamese_sft(root, data_dir)
    assert vi.read_vietnamese_sft(root, data_dir) == manifest
    messages = _rows(data_dir / vi.OUTPUT_DIR / "train.jsonl")[0]["messages"]
    assert "fresh_column" in messages[1]["content"]


def test_overlapping_databases_are_rejected_even_outside_clean(corpus):
    root, data_dir = corpus
    split_path = root / vi.ROOT_SOURCES["split"]
    split = json.loads(split_path.read_text(encoding="utf-8"))
    split["subsets"]["fit"].append("x")
    split["subsets"]["tune"].append("c")
    split["subsets"]["fit"].remove("c")
    split["counts"]["tune"] += 1
    _json(split_path, split)
    with pytest.raises(ValueError, match="databases overlap"):
        vi.build_vietnamese_sft(root, data_dir)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("id", "a", "IDs overlap"),
        ("id", "t1", "IDs overlap"),
        ("db_id", "fitdb", "databases overlap"),
        ("db_id", "tunedb", "databases overlap"),
    ],
)
def test_dev_id_and_database_overlap_are_rejected(corpus, field, value, message):
    root, data_dir = corpus
    path = data_dir / vi.DATA_SOURCES["dev"]
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows[0][field] = value
    _json(path, rows)
    _refresh_report(root, data_dir)
    with pytest.raises(ValueError, match=message):
        vi.build_vietnamese_sft(root, data_dir)


@pytest.mark.parametrize("db_id", ["fitdb", "tunedb"])
def test_dev_metadata_database_overlap_is_rejected(corpus, db_id):
    root, data_dir = corpus
    path = data_dir / vi.DATA_SOURCES["english_metadata"]
    rows = _rows(path)
    next(row for row in rows if row["split"] == "dev")["db_id"] = db_id
    _jsonl(path, rows)
    _refresh_report(root, data_dir)
    with pytest.raises(ValueError, match="Development metadata.*databases overlap"):
        vi.build_vietnamese_sft(root, data_dir)


def test_dev_content_is_not_used_or_filtered(corpus):
    root, data_dir = corpus
    first = vi.build_vietnamese_sft(root, data_dir)
    out = data_dir / vi.OUTPUT_DIR
    outputs = {name: (out / name).read_bytes() for name in vi.OUTPUT_FILES}
    assert all(
        b"DEV_SQL_SENTINEL" not in outputs[name]
        and b"DEV_EVIDENCE_SENTINEL" not in outputs[name]
        and b"DEV_DESCRIPTION_SENTINEL" not in outputs[name]
        for name in ("train.jsonl", "tune.jsonl")
    )
    path = data_dir / vi.DATA_SOURCES["dev"]
    rows = json.loads(path.read_text(encoding="utf-8"))
    rows[0].update(question_vi="Khác hoàn toàn", SQL="SELECT 'changed'", evidence_vi="khác")
    _json(path, rows)
    _refresh_report(root, data_dir)
    second = vi.build_vietnamese_sft(root, data_dir)
    assert all((out / name).read_bytes() == data for name, data in outputs.items())
    assert second["counts"]["dev"] == first["counts"]["dev"] == 2
    assert (
        second["source_sha256"][f"data/{vi.DATA_SOURCES['dev']}"]
        != (first["source_sha256"][f"data/{vi.DATA_SOURCES['dev']}"])
    )


def test_v4_report_and_verified_sql_are_required(corpus):
    root, data_dir = corpus
    report_path = data_dir / vi.DATA_SOURCES["english_report"]
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["policy"] = "bird-english-sft-verified-v3"
    _json(report_path, report)
    with pytest.raises(ValueError, match="v4"):
        vi.build_vietnamese_sft(root, data_dir)
    _refresh_report(root, data_dir)
    clean_path = data_dir / vi.DATA_SOURCES["english_clean"]
    clean = _rows(clean_path)
    clean[0]["sample"]["SQL"] = "SELECT 999"
    _jsonl(clean_path, clean)
    _refresh_report(root, data_dir)
    with pytest.raises(ValueError, match="Unverified SQL"):
        vi.build_vietnamese_sft(root, data_dir)


def test_manifest_peek_is_lightweight_and_not_dataset_validation(corpus, monkeypatch):
    root, data_dir = corpus
    manifest = vi.build_vietnamese_sft(root, data_dir)
    source = data_dir / vi.DATA_SOURCES["train"]
    source.write_text(source.read_text(encoding="utf-8") + " ", encoding="utf-8")
    seen = []
    original = vi._sha256

    def tracked(path):
        seen.append(path)
        return original(path)

    monkeypatch.setattr(vi, "_sha256", tracked)
    assert vi.peek_vietnamese_sft_manifest(data_dir) == manifest
    assert seen == []
    with pytest.raises(ValueError):
        vi.read_vietnamese_sft(root, data_dir)
    assert seen


def test_manifest_peek_rejects_edited_manifest(corpus):
    root, data_dir = corpus
    vi.build_vietnamese_sft(root, data_dir)
    path = data_dir / vi.OUTPUT_DIR / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["counts"]["tune"] = 2
    _json(path, manifest)
    with pytest.raises(ValueError, match="manifest"):
        vi.peek_vietnamese_sft_manifest(data_dir)


@pytest.mark.parametrize(
    "change",
    [
        "source",
        "dev",
        "split",
        "english_metadata",
        "database",
        "output",
        "prompt_code",
        "manifest",
        "index",
    ],
)
def test_read_rejects_any_stale_input_or_output(corpus, monkeypatch, change):
    root, data_dir = corpus
    vi.build_vietnamese_sft(root, data_dir)
    out = data_dir / vi.OUTPUT_DIR
    if change == "source":
        path = data_dir / vi.DATA_SOURCES["train"]
        path.write_text(path.read_text(encoding="utf-8") + " ", encoding="utf-8")
    elif change == "dev":
        path = data_dir / vi.DATA_SOURCES["dev"]
        path.write_text(path.read_text(encoding="utf-8") + " ", encoding="utf-8")
    elif change == "split":
        path = root / vi.ROOT_SOURCES["split"]
        path.write_text(path.read_text(encoding="utf-8") + " ", encoding="utf-8")
    elif change == "english_metadata":
        path = data_dir / vi.DATA_SOURCES["english_metadata"]
        path.write_text(path.read_text(encoding="utf-8") + " ", encoding="utf-8")
    elif change == "database":
        path = data_dir / "bird/train_databases/fitdb/fitdb.sqlite"
        with sqlite3.connect(path) as conn:
            conn.execute("INSERT INTO item VALUES ('B', 'TEA')")
    elif change == "output":
        path = out / "train.jsonl"
        path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    elif change == "prompt_code":
        monkeypatch.setattr(vi, "_code_hashes", lambda: {"vitext2sql/prompts.py": "changed"})
    elif change == "manifest":
        path = out / "manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["counts"]["tune"] = 2
        _json(path, manifest)
    else:
        path = out / "tune_index.jsonl"
        rows = _rows(path)
        rows[0]["db_id"] = "fitdb"
        _jsonl(path, rows)
    with pytest.raises((ValueError, FileNotFoundError)):
        vi.read_vietnamese_sft(root, data_dir)


@pytest.mark.parametrize("change", ["database_id", "sql_label", "prompt"])
def test_read_checks_index_and_labels_even_if_hashes_are_rewritten(corpus, change):
    root, data_dir = corpus
    vi.build_vietnamese_sft(root, data_dir)
    out = data_dir / vi.OUTPUT_DIR
    name = "tune_index.jsonl" if change == "database_id" else "tune.jsonl"
    records = _rows(out / name)
    if change == "database_id":
        records[0]["db_id"] = "fitdb"
    elif change == "sql_label":
        records[0]["messages"][2]["content"] = "```sql\nSELECT 999\n```"
    else:
        records[0]["messages"][1]["content"] += " leaked gold"
        index = _rows(out / "tune_index.jsonl")
        index[0]["prompt_sha256"] = vi._digest(records[0]["messages"][:2])
        _jsonl(out / "tune_index.jsonl", index)
    _jsonl(out / name, records)
    path = out / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["output_sha256"][name] = _hash(out / name)
    if change == "prompt":
        manifest["output_sha256"]["tune_index.jsonl"] = _hash(out / "tune_index.jsonl")
    manifest["manifest_sha256"] = vi._manifest_sha(manifest)
    _json(path, manifest)
    with pytest.raises(ValueError, match="mismatch"):
        vi.read_vietnamese_sft(root, data_dir)


def test_blank_question_fails_without_filtering_tune(corpus):
    root, data_dir = corpus
    path = data_dir / vi.DATA_SOURCES["train"]
    raw = json.loads(path.read_text(encoding="utf-8"))
    next(row for row in raw if row["id"] == "t3")["question_vi"] = "  "
    _json(path, raw)
    repairs_path = root / vi.ROOT_SOURCES["repairs"]
    repairs = json.loads(repairs_path.read_text(encoding="utf-8"))
    repairs["source_sha256"] = _hash(path)
    _json(repairs_path, repairs)
    _refresh_report(root, data_dir)
    with pytest.raises(ValueError, match="Blank Vietnamese question: t3"):
        vi.build_vietnamese_sft(root, data_dir)


def test_interrupted_commit_cannot_be_read_as_a_valid_package(corpus, monkeypatch):
    root, data_dir = corpus
    vi.build_vietnamese_sft(root, data_dir)
    original = Path.replace
    calls = 0

    def interrupted(path, target):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("simulated interruption")
        return original(path, target)

    # Force a different first output while keeping input/report consistent.
    raw_path = data_dir / vi.DATA_SOURCES["train"]
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    next(row for row in raw if row["id"] == "a")["question_vi"] = "Một câu hỏi mới"
    _json(raw_path, raw)
    repair_path = root / vi.ROOT_SOURCES["repairs"]
    repairs = json.loads(repair_path.read_text(encoding="utf-8"))
    repairs["source_sha256"] = _hash(raw_path)
    _json(repair_path, repairs)
    _refresh_report(root, data_dir)
    monkeypatch.setattr(Path, "replace", interrupted)
    with pytest.raises(OSError, match="simulated interruption"):
        vi.build_vietnamese_sft(root, data_dir)
    with pytest.raises(ValueError):
        vi.read_vietnamese_sft(root, data_dir)
