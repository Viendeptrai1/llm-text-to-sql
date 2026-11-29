"""Column descriptions enrich prompts without replacing schema or looking at gold SQL."""

import json
import sqlite3
from dataclasses import replace
from types import SimpleNamespace

import pytest

from vitext2sql import run
from vitext2sql.column_descriptions import load_column_descriptions, select_column_descriptions
from vitext2sql.data import Example
from vitext2sql.llm import Reply
from vitext2sql.methods import exec_feedback, zero_shot
from vitext2sql.prompts import question_block, zero_shot_messages


def entry(table, column, text, **extra):
    return {
        "split": "dev",
        "db_id": "shop",
        "table": table,
        "column": column,
        "column_description": text,
        **extra,
    }


def write_metadata(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    return path


@pytest.fixture
def example(tmp_path):
    db = tmp_path / "shop.sqlite"
    with sqlite3.connect(db) as connection:
        connection.execute('CREATE TABLE "Shop Inventory" (UnitPrice REAL, internal_code TEXT)')
        connection.execute('CREATE TABLE receipts (UnitPrice REAL, amount REAL)')
    connection.close()
    return Example(
        "shop-1",
        "vibird",
        "dev",
        "shop",
        "What is the price of an item?",
        'Use "Shop Inventory"."UnitPrice".',
        'SELECT internal_code FROM "Shop Inventory"',
        db,
    )


def test_all_descriptions_use_only_matching_database_and_split(tmp_path, example):
    rows = [
        entry("receipts", "amount", "The retail price in dollars."),
        entry("receipts", "UnitPrice", "Cost after tax."),
        entry("Shop Inventory", "UnitPrice", "  Item\tprice in dollars.  ", csv="inventory.csv"),
        entry("Shop Inventory", "UnitPrice", "Wholesale price."),
        entry("Shop Inventory", "internal_code", "Internal tracking key."),
        entry("Shop Inventory", "UnitPrice", "Wrong split price.", split="train"),
        entry("Shop Inventory", "UnitPrice", "Wrong database price.", db_id="another_shop"),
        entry("receipts", "unused", "  "),
    ]
    path = tmp_path / "column_descriptions.jsonl"
    descriptions = load_column_descriptions(write_metadata(path, rows))
    assert set(descriptions) == {("dev", "shop"), ("train", "shop"), ("dev", "another_shop")}
    selected = select_column_descriptions(example, descriptions)
    assert selected == [
        '- "Shop Inventory"."UnitPrice": Item price in dollars.',
        '- "Shop Inventory"."internal_code": Internal tracking key.',
        '- "receipts"."UnitPrice": Cost after tax.',
        '- "receipts"."amount": The retail price in dollars.',
    ]
    reverse = load_column_descriptions(write_metadata(path, reversed(rows)))
    assert select_column_descriptions(example, reverse) == selected
    assert select_column_descriptions(replace(example, gold_sql="SELECT 1"), reverse) == selected




def test_verified_value_note_is_labeled_and_real_description_has_priority(tmp_path, example):
    note = entry("weather", "dewpoint", "", source_note="Dew point is a temperature.")
    path = tmp_path / "metadata.jsonl"
    question = replace(example, question="What is the minimum dewpoint?", evidence="")
    notes = load_column_descriptions(write_metadata(path, [note]))
    assert select_column_descriptions(question, notes) == [
        '- "weather"."dewpoint": CSV value_description: Dew point is a temperature.'
    ]
    description = entry("weather", "dewpoint", "Dew point in degrees.")
    for rows in ([note, description], [description, note]):
        descriptions = load_column_descriptions(write_metadata(path, rows))
        assert select_column_descriptions(question, descriptions) == [
            '- "weather"."dewpoint": Dew point in degrees.'
        ]


def test_prompt_keeps_full_schema_and_descriptions(tmp_path, example):
    path = write_metadata(
        tmp_path / "metadata.jsonl", [entry("Shop Inventory", "UnitPrice", "Item price.")]
    )
    descriptions = load_column_descriptions(path)
    plain = question_block(example)
    enriched = zero_shot_messages(example, descriptions=descriptions)[1]["content"]
    prefix = plain.split("\n\nExternal knowledge:", 1)[0]
    assert enriched.split("\n\nColumn descriptions:", 1)[0] == prefix
    assert enriched.index("CREATE TABLE receipts") < enriched.index("Column descriptions:")
    assert enriched.index("Column descriptions:") < enriched.index("External knowledge:")
    assert enriched.endswith(f"Question: {example.question}")
    no_match = replace(example, question="What values are there?", evidence="")
    assert '"Shop Inventory"."UnitPrice": Item price.' in question_block(
        no_match, descriptions=descriptions
    )


def test_all_descriptions_are_included_without_truncation(tmp_path, example):
    rows = [entry("receipts", f"col_{n:02d}", "Price " + "x" * 700) for n in range(15)]
    rows.append(entry("receipts", "oversized", "Item price " + "x" * 1700))
    descriptions = load_column_descriptions(write_metadata(tmp_path / "metadata.jsonl", rows))
    selected = select_column_descriptions(example, descriptions)
    assert len(selected) == 16
    assert any('"receipts"."oversized"' in line and len(line) > 1700 for line in selected)


@pytest.mark.parametrize("method", [zero_shot, exec_feedback])
def test_generation_methods_request_same_enriched_initial_prompt(tmp_path, example, method):
    path = write_metadata(
        tmp_path / "metadata.jsonl", [entry("Shop Inventory", "UnitPrice", "Item price.")]
    )
    descriptions = load_column_descriptions(path)
    seen = []

    def complete(messages):
        seen.append(messages)
        return Reply("```sql\nSELECT 1\n```", 100, 10, "stop", 0.5)

    cfg = SimpleNamespace(sample_rows=0, timeout=5.0, descriptions=descriptions)
    assert method(example, SimpleNamespace(complete=complete), cfg)["sql"] == "SELECT 1"
    assert seen == [zero_shot_messages(example, descriptions=descriptions)]
    assert '"Shop Inventory"."UnitPrice": Item price.' in seen[0][1]["content"]


def test_run_metadata_variant_cannot_resume_with_changed_descriptions(tmp_path, monkeypatch):
    path = write_metadata(
        tmp_path / "metadata.jsonl", [entry("Shop Inventory", "UnitPrice", "Item price.")]
    )
    plain_argv = ["--dataset", "vibird", "--model", "example", "--out", str(tmp_path)]
    argv = [*plain_argv, "--column-descriptions", str(path)]
    plain = run.parse_args(plain_argv)
    enriched = run.parse_args(argv)
    assert run.output_dir(plain).name == "zero_shot"
    assert run.output_dir(enriched).name == "zero_shot-with-descriptions"

    monkeypatch.setattr("sys.argv", ["vits-run", *argv])
    monkeypatch.setattr(run, "select_examples", lambda _: [])
    monkeypatch.setattr(run, "provenance", lambda _: {})
    monkeypatch.setattr(run, "evaluate_file", lambda *_: {})
    monkeypatch.setattr(run, "print_metrics", lambda _: None)
    run.main()
    config = run.output_dir(enriched) / "run_config.json"
    original = config.read_text(encoding="utf-8")
    saved_config = json.loads(original)
    assert saved_config["column_descriptions"] == str(path.resolve())
    assert len(saved_config["column_descriptions_prompt_sha256"]) == 64

    write_metadata(path, [entry("Shop Inventory", "UnitPrice", "Changed description.")])
    with pytest.raises(SystemExit, match="column descriptions differ"):
        run.main()
    assert config.read_text(encoding="utf-8") == original


def test_new_prompt_does_not_mix_with_legacy_predictions(tmp_path, monkeypatch):
    argv = ["--dataset", "vibird", "--model", "example", "--out", str(tmp_path)]
    target = run.output_dir(run.parse_args(argv))
    target.mkdir(parents=True)
    (target / "predictions.jsonl").write_text('{"id":"old"}\n', encoding="utf-8")
    (target / "run_config.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["vits-run", *argv])
    with pytest.raises(SystemExit, match="prompt contract"):
        run.main()


def test_verified_evidence_uses_question_only_and_keeps_original_evidence(tmp_path, example):
    row = entry("receipts", "amount", "Student grade.", evidence_rules=[{
        "id": "grade", "text": "B means good.", "source": "grades.csv",
        "triggers": ["grade of B"],
    }])
    path = write_metadata(tmp_path / "metadata.jsonl", [row])
    descriptions = load_column_descriptions(path)
    absent = replace(example, question="How many students have a grade of B?", evidence="")
    prompt = question_block(absent, descriptions=descriptions)
    assert "External knowledge: B means good." in prompt
    assert prompt == question_block(
        replace(absent, gold_sql="SELECT 999"), descriptions=descriptions
    )
    assert "External knowledge: Not provided." in question_block(
        replace(absent, question="How many students have a grade of C?"), descriptions=descriptions
    )
    original = replace(absent, evidence="Use the provided evidence.")
    assert "External knowledge: Use the provided evidence." in question_block(
        original, descriptions=descriptions
    )
