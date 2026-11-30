"""Phase 2 must not train on unsupported or contradictory annotations."""

import sqlite3

import pytest


@pytest.fixture
def prep():
    pytest.importorskip("pandas")
    from vitext2sql.preparation import vibird_prep

    return vibird_prep


def test_missing_sqlite_column_is_not_fixed_by_matching_metadata(prep, tmp_path):
    path = prep.db_path("vibird", "train", "store", tmp_path)
    path.parent.mkdir(parents=True)
    with sqlite3.connect(path) as database:
        database.execute("CREATE TABLE item (actual_price REAL)")
        database.execute("INSERT INTO item VALUES (5)")
    row = {"db_id": "store", "SQL": "SELECT old_price FROM item"}
    verification = prep._verify_candidate(tmp_path, row, retry=False)
    status, _ = prep._decide(
        row, exclusion=None, evidence="missing", cached="ok", verification=verification
    )
    assert status == "rejected"
    row["SQL"] = "SELECT actual_price FROM item"
    assert prep._verify_candidate(tmp_path, row, retry=True) == ("stable", None)


def test_invalid_english_evidence_requires_review(prep):
    row = {"question": "How many items?", "evidence": "FALSE;"}
    status, _ = prep._decide(
        row, exclusion=None, evidence="invalid", cached="ok", verification=("schema_ok", None)
    )
    assert status == "review"


def test_missing_vietnamese_evidence_does_not_exclude_english_example(prep):
    row = {"question": "How many items?", "evidence": "Status 2 means active.", "evidence_vi": ""}
    status, _ = prep._decide(
        row, exclusion=None, evidence="present", cached="ok", verification=("schema_ok", None)
    )
    assert status == "clean"


@pytest.mark.parametrize("cached", ["ok", "empty", "null"])
def test_valid_local_example_needs_no_external_match(prep, cached):
    row = {"question": "Are any items left?", "evidence": ""}
    status, _ = prep._decide(
        row, exclusion=None, evidence="missing", cached=cached, verification=("schema_ok", None)
    )
    assert status == "clean"


def test_empty_result_flagged_as_unscorable_is_not_training_data(prep):
    row = {"question": "Are any items left?", "evidence": ""}
    status, _ = prep._decide(
        row,
        exclusion="gold reads a table with no rows: items",
        evidence="missing",
        cached="empty",
        verification=("schema_ok", None),
    )
    assert status == "review"


def test_truncated_retry_is_not_treated_as_a_matching_answer(prep, tmp_path, monkeypatch):
    monkeypatch.setattr(prep, "RETRY_ROW_LIMIT", 1)
    path = prep.db_path("vibird", "train", "store", tmp_path)
    path.parent.mkdir(parents=True)
    with sqlite3.connect(path) as database:
        database.executescript("CREATE TABLE item (price INT); INSERT INTO item VALUES (1), (2);")
    row = {"db_id": "store", "question": "What is the price?", "SQL": "SELECT price FROM item"}
    verification = prep._verify_candidate(tmp_path, row, retry=True)
    status, _ = prep._decide(
        row, exclusion="timeout", evidence="missing", cached="timeout", verification=verification
    )
    assert verification == ("result_too_large", None)
    assert status == "review"


def test_curated_literal_requires_a_unique_sqlite_value(prep, tmp_path):
    path = prep.db_path("vibird", "train", "store", tmp_path)
    path.parent.mkdir(parents=True)
    with sqlite3.connect(path) as database:
        database.executescript(
            "CREATE TABLE item (kind TEXT); INSERT INTO item VALUES ('TEA'), ('TEA ');"
        )
    row = {"id": "example", "db_id": "store", "SQL": "SELECT kind FROM item WHERE kind = 'tea'"}
    repair = {"sql_literal": {"table": "item", "column": "kind", "old": "tea", "new": "TEA"}}
    candidate = prep._apply_curated_repair(row, repair)
    assert candidate["SQL"] == "SELECT kind FROM item WHERE kind = 'TEA'"
    assert row["SQL"].endswith("'tea'")
    problem = prep._verify_literal(tmp_path, candidate, repair["sql_literal"])
    assert problem[0] == "literal_unconfirmed"


def test_conflicting_labels_are_quarantined_and_exact_duplicates_removed(prep):
    samples = [
        {"id": key, "db_id": "example", "question": question, "SQL": sql, "evidence": ev}
        for key, question, sql, ev in [
            ("a", "One?", "SELECT 1", ""),
            ("b", "One?", "SELECT 1", " (no evidence) "),
            ("c", "How many?", "SELECT 2", ""),
            ("d", "How many?", "SELECT 3", ""),
        ]
    ]
    rows = [{"sample": sample, "status": "clean"} for sample in samples]
    prep._remove_duplicates(rows)
    assert [row["status"] for row in rows] == ["clean", "rejected", "review", "review"]
    assert rows[1]["duplicate_of"] == "a"


def test_sql_audit_distinguishes_invalid_and_valid_empty_results(prep, tmp_path, monkeypatch):
    from vitext2sql.preparation import sql_quality

    monkeypatch.setattr(sql_quality, "AUDIT_ROWS", 1)
    path = prep.db_path("vibird", "train", "store", tmp_path)
    path.parent.mkdir(parents=True)
    with sqlite3.connect(path) as database:
        database.executescript("CREATE TABLE item(price INT); INSERT INTO item VALUES (1), (2);")
    queries = {
        "SELECT price FROM item": "partial",
        "SELECT price FROM item WHERE price < 0": "empty",
        "SELECT SUM(price) FROM item WHERE price < 0": "null",
        "SELECT color FROM item": "schema",
        "SELECT FROM item": "syntax",
    }
    for sql, expected in queries.items():
        assert sql_quality.audit_candidate(tmp_path, {"db_id": "store", "SQL": sql})[0] == expected


def test_sft_contains_english_context_and_the_same_enriched_evaluation_prompt(prep, tmp_path):
    import json

    from vitext2sql.column_descriptions import load_column_descriptions
    from vitext2sql.prompts import zero_shot_messages

    path = prep.db_path("vibird", "train", "store", tmp_path)
    path.parent.mkdir(parents=True)
    with sqlite3.connect(path) as database:
        database.execute("CREATE TABLE item (item_name TEXT, price REAL)")
    metadata = tmp_path / "descriptions.jsonl"
    metadata.write_text(
        json.dumps(
            {
                "split": "train",
                "db_id": "store",
                "table": "item",
                "column": "price",
                "column_description": "Price in dollars.",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    descriptions = load_column_descriptions(metadata)
    row = {
        "id": "example",
        "db_id": "store",
        "question": "What is the item price?",
        "question_vi": "VIETNAMESE SHOULD NOT APPEAR",
        "evidence": "Use price.",
        "evidence_vi": "VIETNAMESE EVIDENCE",
        "SQL": "SELECT price FROM item",
    }
    messages = prep._sft_record(row, tmp_path, descriptions)["messages"]
    assert [message["role"] for message in messages] == ["system", "user", "assistant"]
    assert '"item"."price": Price in dollars.' in messages[1]["content"]
    assert "Question: What is the item price?" in messages[1]["content"]
    assert "External knowledge: Use price." in messages[1]["content"]
    assert "VIETNAMESE" not in messages[1]["content"]
    assert messages[-1]["content"] == "```sql\nSELECT price FROM item\n```"
    assert messages[:2] == zero_shot_messages(
        prep._example(row, tmp_path), descriptions=descriptions
    )


def test_missing_evidence_check_flags_ungrounded_value_without_asserting_it_is_wrong():
    pytest.importorskip("sqlglot")
    from vitext2sql.preparation.semantic_checks import ungrounded_literals

    row = {
        "question": "How many customers called Adrian?",
        "evidence": "",
        "SQL": "SELECT COUNT(*) FROM customers WHERE name = 'Adam'",
    }
    assert ungrounded_literals(row) == ["Adam"]
    row["question"] = "How many customers called Adam?"
    assert ungrounded_literals(row) == []


def test_source_evidence_rule_requires_csv_and_sqlite_confirmation(prep, tmp_path):
    import hashlib

    from vitext2sql.preparation.evidence_rules import attach_verified_rules

    path = prep.db_path("vibird", "train", "school", tmp_path)
    path.parent.mkdir(parents=True)
    with sqlite3.connect(path) as database:
        database.executescript(
            "CREATE TABLE registration(grade TEXT); INSERT INTO registration VALUES ('A'), ('B');"
        )
    csv = path.parent / "database_description" / "registration.csv"
    csv.parent.mkdir()
    csv.write_text("grade: A = excellent; B = good", encoding="utf-8")
    source = csv.relative_to(tmp_path).as_posix()
    metadata = [
        {
            "split": "train",
            "db_id": "school",
            "table": "registration",
            "column": "grade",
            "csv": source,
            "column_description": "Grade",
        }
    ]
    rule = {
        "id": "grades",
        "split": "train",
        "db_id": "school",
        "table": "registration",
        "column": "grade",
        "csv": source,
        "csv_sha256": hashlib.sha256(csv.read_bytes()).hexdigest(),
        "source_fragments": ["A = excellent", "B = good"],
        "expected_values": ["A", "B"],
        "triggers": ["grade B"],
        "text": "B means good.",
    }
    result, audit = attach_verified_rules(tmp_path, metadata, [rule])
    assert audit[0]["status"] == "verified"
    assert result[0]["evidence_rules"][0]["text"] == "B means good."
    assert "evidence_rules" not in metadata[0]
    with sqlite3.connect(path) as database:
        database.executescript(
            "ALTER TABLE registration ADD COLUMN height INTEGER; UPDATE registration SET height=0;"
        )
    numeric_metadata = [{**metadata[0], "column": "height"}]
    numeric_rule = {**rule, "column": "height", "expected_values": ["0"]}
    result, audit = attach_verified_rules(tmp_path, numeric_metadata, [numeric_rule])
    assert audit[0]["status"] == "verified"
    result, audit = attach_verified_rules(
        tmp_path, numeric_metadata, [{**numeric_rule, "expected_values": ["999"]}]
    )
    assert audit[0]["status"] == "unavailable"
    result, audit = attach_verified_rules(
        tmp_path, numeric_metadata, [{**numeric_rule, "expected_values": []}]
    )
    assert audit[0]["status"] == "verified"
    missing_metadata = [{**metadata[0], "column": "missing"}]
    result, audit = attach_verified_rules(
        tmp_path, missing_metadata, [{**numeric_rule, "column": "missing", "expected_values": []}]
    )
    assert audit[0]["status"] == "unavailable"
    csv.write_text("grade: A = excellent; B = very good", encoding="utf-8")
    result, audit = attach_verified_rules(tmp_path, metadata, [rule])
    assert audit[0]["status"] == "unavailable"
    assert "evidence_rules" not in result[0]


def test_semantic_review_rejects_changed_source_sample(tmp_path):
    import json

    pytest.importorskip("sqlglot")
    from vitext2sql.preparation.semantic_checks import load_semantic_reviews, sample_fingerprint

    row = {"id": "one", "question": "Which customer?", "evidence": "", "SQL": "SELECT name"}
    path = tmp_path / "reviews.json"
    path.write_text(
        json.dumps(
            {
                "source_sha256": "source",
                "reviews": {"one": {"reason": "check", "basis_sha256": sample_fingerprint(row)}},
            }
        ),
        encoding="utf-8",
    )
    assert "one" in load_semantic_reviews(path, "source", [row])
    with pytest.raises(ValueError, match="đã thay đổi"):
        load_semantic_reviews(path, "source", [{**row, "question": "Which person?"}])


def test_evidence_review_tracks_source_supplement_and_quarantine():
    pytest.importorskip("sqlglot")
    pytest.importorskip("pandas")  # evidence_review imports the EDA analysis module
    from vitext2sql.preparation.evidence_review import review_records

    train = [{"id": str(i), "db_id": "school", "question": f"Question {i}"} for i in range(3)]
    original = [{**row, "evidence": "" if row["id"] != "1" else "FALSE;"} for row in train]
    decisions = [
        {
            "sample": {**train[0], "evidence": "B means good."},
            "status": "clean",
            "supplementary_evidence": [{"source": "grades.csv"}],
        },
        {"sample": {**train[1], "evidence": ""}, "status": "clean"},
        {
            "sample": {**train[2], "evidence": ""},
            "status": "review",
            "reason": "Check SQL",
            "semantic_review": {"reason": "Wrong column"},
        },
    ]
    result = review_records(["0", "1", "2"], train, original, decisions)
    assert [row["result"] for row in result] == ["supplemented", "no_evidence", "review"]
    assert [row["original_evidence_status"] for row in result] == ["missing", "invalid", "missing"]
    assert result[0]["sources"] == [{"source": "grades.csv"}]
    assert result[2]["reason"] == "Check SQL"
    assert result[2]["detail"] == "Wrong column"
    with pytest.raises(ValueError, match="does not match"):
        review_records(
            ["1"],
            train,
            original,
            [
                decisions[0],
                {**decisions[1], "sample": {**train[1], "question": "Changed"}},
                decisions[2],
            ],
        )
    with pytest.raises(ValueError, match="uniquely match"):
        review_records(["0"], train, [*original, original[0]], decisions)
