"""Tests for the pieces every experiment depends on. They need no downloaded data."""

import sqlite3

import pytest

from vitext2sql.data import Example
from vitext2sql.evaluation import score, summarize
from vitext2sql.executor import execute
from vitext2sql.prompts import extract_sql
from vitext2sql.schema import schema_text


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "shop.sqlite"
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE product (id INTEGER PRIMARY KEY, name TEXT, price REAL);
        INSERT INTO product VALUES (1, 'bút', 5.0), (2, 'vở', 12.5), (3, 'thước', 5.0);
        """
    )
    conn.close()
    return path


def example(db, gold_sql, **meta):
    return Example("x-1", "vibird", "dev", "shop", "câu hỏi", "", gold_sql, db, meta)


def test_execute_returns_rows_and_columns(db):
    res = execute(db, "SELECT name, price FROM product ORDER BY id")
    assert res.ok and res.columns == ["name", "price"]
    assert res.rows == [("bút", 5.0), ("vở", 12.5), ("thước", 5.0)]


def test_execute_reports_sql_errors_instead_of_raising(db):
    res = execute(db, "SELECT nope FROM product")
    assert not res.ok and "no such column" in res.error


def test_execute_is_read_only(db):
    res = execute(db, "DELETE FROM product")
    assert not res.ok and "readonly" in res.error
    assert execute(db, "SELECT count(*) FROM product").rows == [(3,)]


def test_select_only_restricts_sqlite_authorizer(db, tmp_path):
    query = "WITH p AS (SELECT price FROM product) SELECT COUNT(*) FROM p"
    assert execute(db, query, select_only=True).rows == [(3,)]
    other_db = tmp_path / "other.sqlite"
    for statement in (
        f"ATTACH DATABASE '{other_db}' AS other",
        "PRAGMA database_list",
        "WITH p AS (SELECT id FROM product) DELETE FROM product WHERE id IN p",
    ):
        assert not execute(db, statement, select_only=True).ok
    assert not other_db.exists()


def test_execute_times_out(db):
    endless = (
        "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT count(*) FROM c"
    )
    res = execute(db, endless, timeout=0.2)
    assert not res.ok and res.timed_out and res.elapsed < 5


def test_unlimited_sql_completes_when_a_finite_deadline_would_expire(db, monkeypatch):
    from types import SimpleNamespace

    from vitext2sql import executor

    clock = iter([0.0])
    monkeypatch.setattr(executor, "time", SimpleNamespace(monotonic=lambda: next(clock, 100.0)))
    query = (
        "WITH RECURSIVE c(x) AS (VALUES(1) UNION ALL SELECT x+1 FROM c WHERE x<10000) "
        "SELECT sum(x) FROM c"
    )
    bounded = execute(db, query, timeout=30.0)
    assert not bounded.ok and bounded.timed_out
    unlimited = execute(db, query, timeout=None)
    assert unlimited.ok and not unlimited.timed_out
    assert unlimited.rows == [(50005000,)]


def test_unlimited_sql_keeps_error_reporting_and_read_only_access(db):
    broken = execute(db, "SELECT absent_column FROM product", timeout=None)
    assert not broken.ok and not broken.timed_out
    assert "no such column" in broken.error
    denied = execute(db, "DELETE FROM product", timeout=None)
    assert not denied.ok and not denied.timed_out
    assert execute(db, "SELECT count(*) FROM product", timeout=None).rows == [(3,)]


def test_execute_max_rows_truncates(db):
    res = execute(db, "SELECT id FROM product ORDER BY id", max_rows=2)
    assert res.rows == [(1,), (2,)] and res.truncated


def test_score_ignores_row_order_but_not_values(db):
    ex = example(db, "SELECT name FROM product ORDER BY id")
    assert score(ex, "SELECT name FROM product ORDER BY id DESC")["correct"]
    assert not score(ex, "SELECT name FROM product WHERE id < 3")["correct"]


def test_score_handles_broken_and_empty_predictions(db):
    ex = example(db, "SELECT count(*) FROM product")
    broken = score(ex, "SELEC oops")
    assert not broken["correct"] and not broken["pred_executable"] and broken["pred_error"]
    assert not score(ex, "")["correct"]


def test_summarize_breaks_down_by_metadata(db):
    ex = example(db, "SELECT count(*) FROM product", difficulty="simple")
    m = summarize([ex], [score(ex, "SELECT 3")])
    assert m["ex"] == 100.0 and m["breakdown"]["difficulty"]["simple"] == {"n": 1, "ex": 100.0}


def test_schema_text_includes_ddl_and_sample_rows(db):
    assert "CREATE TABLE product" in schema_text(db)
    assert "'bút'" in schema_text(db, 2)


@pytest.mark.parametrize(
    "reply, expected",
    [
        ("```sql\nSELECT 1;\n```", "SELECT 1"),
        ("Here you go:\n```\nSELECT a\nFROM t\n```\nDone.", "SELECT a FROM t"),
        ("The answer is SELECT a FROM t; hope it helps", "SELECT a FROM t"),
        ("```sql\nSELECT 1\n```\nFixed:\n```sql\nSELECT 2\n```", "SELECT 2"),
        ("```sql\nWITH x AS (SELECT 1) SELECT * FROM x", "WITH x AS (SELECT 1) SELECT * FROM x"),
        ("I cannot answer that.", ""),
    ],
)
def test_extract_sql(reply, expected):
    assert extract_sql(reply) == expected


def test_split_by_db_holds_out_whole_databases_deterministically():
    from vitext2sql.data import split_by_db

    rows = [{"db_id": f"db{i % 7}"} for i in range(70)] + [{"db_id": "huge"}] * 50
    dbs = split_by_db(rows, target=25, max_db_size=20, seed=3)
    assert dbs == split_by_db(rows, target=25, max_db_size=20, seed=3)
    assert "huge" not in dbs  # larger than max_db_size
    assert len(dbs) == 3  # 10 examples each: stops once >= target


@pytest.mark.parametrize("split", ["train", "dev"])
@pytest.mark.parametrize(
    ("lang", "question", "evidence"),
    [
        (None, "câu hỏi", "kiến thức"),
        ("vi", "câu hỏi", "kiến thức"),
        ("en", "question", "knowledge"),
    ],
)
def test_load_vibird_examples(tmp_path, split, lang, question, evidence):
    import json

    from vitext2sql.data import DATASETS, load_examples

    assert set(DATASETS) == {"vibird"}
    (tmp_path / "vibird").mkdir()
    row = {
        "id": f"bird-{split}-00001",
        "db_id": "shop",
        "question": "question",
        "question_vi": "câu hỏi",
        "evidence": "knowledge",
        "evidence_vi": "kiến thức",
        "SQL": "SELECT 1",
        "sql_class": "SELECT",
        "difficulty": "simple" if split == "dev" else None,
        "translation_method": "human",
    }
    without_evidence = row | {
        "id": f"bird-{split}-00002",
        "evidence": None,
        "evidence_vi": "",
    }
    (tmp_path / "vibird" / f"vibird_{split}.json").write_text(
        json.dumps([row, without_evidence]), encoding="utf-8"
    )

    kwargs = {"lang": lang} if lang is not None else {}
    first, second = load_examples("vibird", split, data_dir=tmp_path, **kwargs)
    assert first.id == f"bird-{split}-00001"
    assert (first.dataset, first.split, first.db_id) == ("vibird", split, "shop")
    assert (first.question, first.evidence, first.gold_sql) == (question, evidence, "SELECT 1")
    assert first.db_path == tmp_path / "bird" / f"{split}_databases" / "shop" / "shop.sqlite"
    assert first.meta["sql_class"] == "SELECT"
    assert first.meta["translation_method"] == "human"
    if split == "dev":
        assert first.meta["difficulty"] == "simple"
    assert second.id == f"bird-{split}-00002"
    assert second.evidence == ""


@pytest.mark.parametrize(
    ("flags", "lang", "question", "evidence"),
    [
        ([], "vi", "câu hỏi tiếng Việt", "kiến thức tiếng Việt"),
        (["--lang", "en"], "en", "original English question", "original English evidence"),
    ],
)
def test_run_sends_requested_language_to_model(
    tmp_path, db, monkeypatch, flags, lang, question, evidence
):
    import json
    from dataclasses import replace
    from types import SimpleNamespace

    from vitext2sql import data, run
    from vitext2sql.llm import Reply

    folder = tmp_path / "vibird"
    folder.mkdir()
    (folder / "vibird_dev.json").write_text(
        json.dumps([{
            "id": "bird-dev-00001", "db_id": "shop", "SQL": "SELECT 1",
            "question": "original English question", "evidence": "original English evidence",
            "question_vi": "câu hỏi tiếng Việt", "evidence_vi": "kiến thức tiếng Việt",
        }]),
        encoding="utf-8",
    )
    sent = []

    def complete(messages):
        sent.append(messages)
        return Reply("```sql\nSELECT 1\n```", 10, 5, "stop", 0.1)

    def examples(config):
        return [
            replace(ex, db_path=db)
            for ex in data.load_examples(
                config["dataset"], config["split"], config["lang"], tmp_path
            )
        ]

    argv = [
        "--dataset", "vibird", "--model", "example", "--out", str(tmp_path), *flags
    ]
    monkeypatch.setattr("sys.argv", ["vits-run", *argv])
    monkeypatch.setattr(run, "select_examples", examples)
    monkeypatch.setattr(run, "LLM", lambda *a, **kw: SimpleNamespace(complete=complete))
    monkeypatch.setattr(run, "provenance", lambda _: {})
    monkeypatch.setattr(run, "evaluate_file", lambda *_: {})
    monkeypatch.setattr(run, "print_metrics", lambda _: None)
    run.main()

    assert len(sent) == 1
    assert question in sent[0][1]["content"]
    assert evidence in sent[0][1]["content"]
    out_dir = tmp_path / f"vibird-dev-{lang}" / "example" / "zero_shot"
    assert json.loads((out_dir / "run_config.json").read_text())["lang"] == lang


@pytest.mark.parametrize(("dataset", "split"), [("other", "dev"), ("vibird", "test")])
def test_data_rejects_invalid_dataset_or_split(tmp_path, dataset, split):
    from vitext2sql.data import db_path, load_examples

    with pytest.raises(ValueError):
        db_path(dataset, split, "shop", tmp_path)
    with pytest.raises(ValueError):
        load_examples(dataset, split, data_dir=tmp_path)


def test_select_examples_restricts_to_subset(tmp_path, monkeypatch):
    import json

    from vitext2sql import data

    (tmp_path / "vibird").mkdir()
    rows = [
        {
            "id": f"bird-train-{i:05d}",
            "db_id": "d",
            "SQL": "SELECT 1",
            "question": "q",
            "question_vi": "q",
            "evidence": "e",
            "evidence_vi": "e vi",
        }
        for i in range(5)
    ]
    (tmp_path / "vibird" / "vibird_train.json").write_text(
        json.dumps(rows), encoding="utf-8"
    )
    splits = tmp_path / "splits"
    splits.mkdir()
    (splits / "vibird_train.json").write_text(
        json.dumps({"subsets": {"tune": ["bird-train-00001", "bird-train-00003"]}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(data, "SPLITS_DIR", splits)
    monkeypatch.setattr(data, "DATA_DIR", tmp_path)
    monkeypatch.setattr(
        data.load_examples, "__defaults__", (*data.load_examples.__defaults__[:2], tmp_path)
    )
    run = {"dataset": "vibird", "split": "train", "lang": "vi", "subset": "tune"}
    selected = data.select_examples(run)
    assert [ex.id for ex in selected] == ["bird-train-00001", "bird-train-00003"]
    assert [ex.evidence for ex in selected] == ["e vi", "e vi"]
    assert [ex.id for ex in data.select_examples(run | {"limit": 1})] == ["bird-train-00001"]
    with pytest.raises(ValueError):
        data.select_examples(run | {"subset": "nope"})


def load_script(name):
    import importlib.util

    from vitext2sql.data import ROOT

    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("kwargs", "extra", "lang"),
    [
        ({}, (), "vi"),
        ({"lang": "en"}, (), "en"),
        ({}, ("--lang", "en"), "en"),
    ],
)
def test_selection_language_controls_command_and_output(monkeypatch, kwargs, extra, lang):
    from types import SimpleNamespace

    script = load_script("select_models")
    commands = []

    def invoke(command, **_):
        commands.append(command)
        return SimpleNamespace(returncode=1, stdout="", stderr="no server in test")

    monkeypatch.setattr(script.subprocess, "run", invoke)
    row = script.run_dataset("example", "vibird:train:tune", 1, extra=extra, **kwargs)
    cfg = script.parse_run_args(commands[0][1:])
    assert cfg.lang == row["lang"] == lang
    assert f"vibird-train.tune-{lang}" in row["out_dir"]


def test_selection_does_not_resume_historical_or_english_logs(tmp_path, monkeypatch):
    import json

    script = load_script("select_models")
    model = "qwen2.5-coder-7b"
    historical = json.dumps({"model": model}) + "\n"
    for filename in ("runs.jsonl", "runs-en.jsonl"):
        (tmp_path / filename).write_text(historical, encoding="utf-8")
    starts, calls = [], []

    def start(model, gpu, vllm, log_path):
        starts.append(log_path)
        return None, None, 0.1, None

    def run_dataset(model, target, workers, method, tag, extra, *, lang):
        calls.append((target, lang))
        return {"method": method, "lang": lang}

    monkeypatch.setattr(script, "OUT", tmp_path)
    monkeypatch.setattr(script, "start_server", start)
    monkeypatch.setattr(script, "stop_server", lambda *_: None)
    monkeypatch.setattr(script, "log_facts", lambda _: [])
    monkeypatch.setattr(script, "run_dataset", run_dataset)
    monkeypatch.setattr(
        "sys.argv", ["select_models.py", "--models", model, "--keep-weights"]
    )
    script.main()
    script.main()

    assert calls == [("vibird:train:tune", "vi")]
    assert starts == [tmp_path / "logs-vi" / f"{model}.log"]
    assert json.loads((tmp_path / "runs-vi.jsonl").read_text())["lang"] == "vi"
    for filename in ("runs.jsonl", "runs-en.jsonl"):
        assert (tmp_path / filename).read_text(encoding="utf-8") == historical


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        ([], ["vibird", "bird-dev"]),
        (["--only", "vibird", "bird", "--bird-train"], ["vibird", "bird-dev", "bird-train"]),
        (["--only", "vibird", "--bird-train"], ["vibird"]),
        (["--only", "bird"], ["bird-dev"]),
    ],
)
def test_download_routes_vibird_and_bird(tmp_path, monkeypatch, args, expected):
    import sys

    monkeypatch.setenv("VITS_DATA_DIR", str(tmp_path))
    script = load_script("download_data")
    assert script.DATA == tmp_path
    calls = []
    monkeypatch.setattr(
        script,
        "download_hf",
        lambda repo, files, dest: calls.append((repo, files, dest)),
    )
    monkeypatch.setattr(
        script, "download_bird", lambda split, url: calls.append((f"bird-{split}", url))
    )
    monkeypatch.setattr(sys, "argv", ["download_data.py", *args])
    script.main()
    assert [
        "vibird" if call[0] == "hoadm/vibird" else call[0] for call in calls
    ] == expected
    if "vibird" in expected:
        assert calls[0] == (
            "hoadm/vibird",
            ["vibird_train.json", "vibird_dev.json"],
            tmp_path / "vibird",
        )


def test_download_rejects_unknown_route(monkeypatch):
    import sys

    script = load_script("download_data")
    monkeypatch.setattr(sys, "argv", ["download_data.py", "--only", "other"])
    with pytest.raises(SystemExit):
        script.main()


def test_make_vibird_splits_keeps_selection_and_gold_filters(tmp_path, monkeypatch):
    import json

    script = load_script("make_splits")
    data_dir = tmp_path / "data"
    vibird_dir = data_dir / "vibird"
    vibird_dir.mkdir(parents=True)
    rows = [
        {
            "id": f"bird-train-small-{i}",
            "db_id": "small",
            "sql_class": "SELECT",
            "translation_method": "human",
        }
        for i in range(5)
    ] + [
        {
            "id": f"bird-train-large-{i}",
            "db_id": "large",
            "sql_class": "SELECT",
            "translation_method": "human",
        }
        for i in range(121)
    ]
    (vibird_dir / "vibird_train.json").write_text(json.dumps(rows), encoding="utf-8")
    gold_dir = tmp_path / "outputs" / "vibird-train-vi" / "none" / "gold"
    gold_dir.mkdir(parents=True)
    (gold_dir / "results.jsonl").write_text(
        "\n".join(
            json.dumps(row)
            for row in [
                {
                    "id": "bird-train-small-1",
                    "correct": False,
                    "gold_error": "timeout",
                    "pred_error": None,
                },
                {
                    "id": "bird-train-small-4",
                    "correct": False,
                    "gold_error": None,
                    "pred_error": "timeout",
                },
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    checks_dir = tmp_path / "outputs" / "gold_check"
    checks_dir.mkdir()
    (checks_dir / "vibird_train.jsonl").write_text(
        "\n".join(
            json.dumps(row)
            for row in [
                {
                    "id": "bird-train-small-2",
                    "unscorable": True,
                    "empty_tables": ["empty_table"],
                    "near_misses": [],
                },
                {
                    "id": "bird-train-small-3",
                    "unscorable": True,
                    "empty_tables": [],
                    "near_misses": [
                        {"literal": "abc", "stored": ["ABC"], "column": "items.name"}
                    ],
                },
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(script, "ROOT", tmp_path)
    monkeypatch.setattr(script, "DATA_DIR", data_dir)
    monkeypatch.setattr(script, "SPLITS_DIR", tmp_path / "splits")
    script.main()

    result = json.loads((tmp_path / "splits" / "vibird_train.json").read_text(encoding="utf-8"))
    assert (result["target"], result["max_db_size"], result["seed"]) == (500, 120, 0)
    assert result["tune_dbs"] == ["small"]
    assert result["counts"] == {"tune": 1, "fit": 121, "excluded": 4}
    assert result["gold_checked"] and result["gold_empty_checked"]
    assert result["excluded"] == {
        "bird-train-small-1": "timeout",
        "bird-train-small-2": "gold reads a table with no rows: empty_table",
        "bird-train-small-3": "gold value 'abc' is stored as 'ABC' in items.name",
        "bird-train-small-4": "unstable: gold re-run gave timeout",
    }
    assert result["subsets"]["tune"] == ["bird-train-small-0"]
    assert result["subsets"]["fit"] == [f"bird-train-large-{i}" for i in range(121)]


def test_llm_message_adapters():
    from vitext2sql.llm import merge_system

    msgs = [{"role": "system", "content": "S"}, {"role": "user", "content": "U"}]
    assert merge_system(msgs) == [{"role": "user", "content": "S\n\nU"}]
    assert msgs[1]["content"] == "U"  # input not modified


def test_extract_sql_handles_sqlite_fence():
    assert extract_sql("```sqlite\nSELECT 1;\n```") == "SELECT 1"
    assert extract_sql("```SQL\nSELECT a FROM t\n```") == "SELECT a FROM t"
    assert extract_sql("```\nSELECT 2\n```") == "SELECT 2"


def test_bird_train_download_preserves_original_questions(tmp_path, monkeypatch):
    import io
    import zipfile

    script = load_script("download_data")
    monkeypatch.setattr(script, "DATA", tmp_path)
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as archive:
        archive.writestr("train_databases/school/school.sqlite", b"database")
    tmp = tmp_path / "_tmp_bird_train"
    tmp.mkdir()
    with zipfile.ZipFile(tmp / "train.zip", "w") as archive:
        archive.writestr("train/train.json", b'[{"question":"Original"}]')
        archive.writestr("train/train_databases.zip", inner.getvalue())
    script.download_bird("train", "not-used")
    assert (tmp_path / "vibird/bird_train_original.json").read_bytes() == (
        b'[{"question":"Original"}]'
    )
    assert (tmp_path / "bird/train_databases/school/school.sqlite").read_bytes() == b"database"


def test_soft_f1_matches_bird_mini_dev_definition():
    from vitext2sql.evaluation import soft_f1

    assert soft_f1([], []) == 1.0
    assert soft_f1([(1,)], []) == 0.0
    assert soft_f1([(1, "a")], [(1, "a")]) == 1.0
    # Values match within a row whatever the column order; rows pair by position.
    assert soft_f1([("a", 1)], [(1, "a")]) == 1.0
    # Row 1 full match, row 2 half (2 matches, 'x' vs 'b'), one extra predicted row:
    # tp = 1.5, fp = 1.5, fn = 0.5 -> precision 0.5, recall 0.75, F1 0.6.
    pred = [("a", 1), (2, "x"), (3, "c")]
    assert abs(soft_f1(pred, [(1, "a"), (2, "b")]) - 0.6) < 1e-9
    # Duplicate rows are dropped before pairing.
    assert soft_f1([(1,), (1,), (2,)], [(1,), (2,)]) == 1.0
