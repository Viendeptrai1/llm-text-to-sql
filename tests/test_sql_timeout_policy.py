"""SQL timeout policies through real dataset, runner and report consumers."""

import itertools
import json
import sqlite3
from types import SimpleNamespace

import pytest

from vitext2sql import data, executor, run
from vitext2sql.analyze import analyze
from vitext2sql.evaluate import evaluate_file, read_jsonl
from vitext2sql.evaluation import parse_timeout

BOUNDED_SQL = (
    "WITH RECURSIVE numbers(n) AS (SELECT 1 UNION ALL "
    "SELECT n + 1 FROM numbers WHERE n < 10000) SELECT SUM(n) FROM numbers"
)


@pytest.mark.parametrize("value", ["nan", "inf", "0", "-1", "invalid"])
def test_finite_timeout_rejects_nonfinite_or_nonpositive_budget(value):
    with pytest.raises(ValueError):
        parse_timeout(value)


@pytest.fixture
def dataset(tmp_path, monkeypatch):
    root = tmp_path / "data"
    db = root / "bird" / "train_databases" / "tiny" / "tiny.sqlite"
    db.parent.mkdir(parents=True)
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE items(value INTEGER)")
        conn.execute("INSERT INTO items VALUES (50005000)")
    conn.close()
    qa = root / "vibird" / "vibird_train.json"
    qa.parent.mkdir()
    qa.write_text(
        json.dumps(
            [
                {
                    "id": "bird-train-00000",
                    "db_id": "tiny",
                    "question": "What is the sum?",
                    "question_vi": "Tổng là bao nhiêu?",
                    "SQL": "SELECT value FROM items",
                }
            ]
        ),
        encoding="utf-8",
    )
    # Redirect the real loader's default data root, not the consumer or SQL executor.
    monkeypatch.setattr(
        data.load_examples, "__defaults__", (*data.load_examples.__defaults__[:2], root)
    )
    return root


@pytest.fixture
def advancing_clock(monkeypatch):
    # Every clock read advances past any finite policy in these tests. SQLite still
    # executes the bounded query and invokes its actual progress handler.
    clock = itertools.count(step=100.0)
    monkeypatch.setattr(executor, "time", SimpleNamespace(monotonic=lambda: next(clock)))


def write_run(tmp_path, policy, sql=BOUNDED_SQL, **extra):
    folder = tmp_path / "report"
    folder.mkdir()
    config = {
        "dataset": "vibird",
        "split": "train",
        "lang": "vi",
        "method": "zero_shot",
        **policy,
        **extra,
    }
    (folder / "run_config.json").write_text(json.dumps(config), encoding="utf-8")
    pred = folder / "predictions.jsonl"
    pred.write_text(json.dumps({"id": "bird-train-00000", "sql": sql}) + "\n", encoding="utf-8")
    return pred


@pytest.mark.parametrize(
    ("policy", "effective", "correct"),
    [
        ({"sql_timeout_s": None}, None, True),
        ({"sql_timeout_s": 7.0}, 7.0, False),
        ({"timeout": 9.0}, 9.0, False),
        ({}, 30.0, False),
        ({"sql_timeout_s": None, "timeout": 9.0}, None, True),
    ],
)
def test_evaluate_inherits_policy_and_preserves_run(
    tmp_path, dataset, advancing_clock, policy, effective, correct
):
    pred = write_run(tmp_path, policy)
    config_path = pred.parent / "run_config.json"
    original = config_path.read_bytes()

    metrics = evaluate_file(pred, workers=1)

    assert metrics["sql_timeout_s"] == effective
    assert metrics["ex"] == (100.0 if correct else 0.0)
    assert metrics["timeouts"] == (0 if correct else 1)
    result = read_jsonl(pred.parent / "results.jsonl")[0]
    assert result["correct"] is correct
    assert metrics["timeout_rate"] == (None if effective is None else 1.0)
    assert config_path.read_bytes() == original


@pytest.mark.parametrize("stored", [None, 7.0])
def test_explicit_rescore_policy_overrides_without_rewriting_run(
    tmp_path, dataset, advancing_clock, stored
):
    pred = write_run(tmp_path, {"sql_timeout_s": stored})
    config = pred.parent / "run_config.json"
    original = config.read_bytes()

    unlimited = evaluate_file(pred, timeout=None, workers=1)
    assert unlimited["ex"] == 100.0
    assert unlimited["sql_timeout_s"] is None
    finite = evaluate_file(pred, timeout=7.0, workers=1)
    assert finite["ex"] == 0.0
    assert finite["timeouts"] == 1
    assert finite["sql_timeout_s"] == 7.0
    assert finite["timeout_rate"] == 1.0
    assert unlimited["timeout_rate"] is None
    assert config.read_bytes() == original


def test_unlimited_empty_broken_and_missing_predictions_stay_wrong(
    tmp_path, dataset, advancing_clock
):
    qa = dataset / "vibird" / "vibird_train.json"
    row = json.loads(qa.read_text(encoding="utf-8"))[0]
    qa.write_text(json.dumps([row | {"id": str(i)} for i in range(3)]), encoding="utf-8")
    pred = write_run(tmp_path, {"sql_timeout_s": None})
    pred.write_text(
        "\n".join(
            json.dumps({"id": str(i), "sql": sql})
            for i, sql in enumerate(["", "SELECT missing_column FROM items"])
        )
        + "\n",
        encoding="utf-8",
    )

    metrics = evaluate_file(pred, workers=1)

    assert metrics["n"] == 3
    assert metrics["ex"] == 0.0
    assert metrics["timeouts"] == 0
    assert metrics["missing_predictions"] == 1
    results = read_jsonl(pred.parent / "results.jsonl")
    assert all(not result["correct"] for result in results)
    assert all(result["pred_error"] != "timeout" for result in results)
    assert results[1]["pred_error"]
    assert metrics["timeout_rate"] is None


@pytest.mark.parametrize(
    ("policy", "requested"),
    [
        ({"sql_timeout_s": None}, "7"),
        ({"sql_timeout_s": 7}, "none"),
        ({"timeout": 7}, "none"),
        ({}, "none"),
    ],
)
def test_resume_policy_change_refused_before_any_side_effect(
    tmp_path, monkeypatch, policy, requested
):
    argv = [
        "--dataset",
        "vibird",
        "--split",
        "train",
        "--method",
        "gold",
        "--out",
        str(tmp_path),
        "--timeout",
        requested,
    ]
    folder = run.output_dir(run.parse_args(argv))
    folder.mkdir(parents=True)
    config = folder / "run_config.json"
    config.write_text(json.dumps(policy), encoding="utf-8")
    pred = folder / "predictions.jsonl"
    pred.write_text('{"id":"preserve","sql":"SELECT 1"}\n', encoding="utf-8")
    before = {p.name: p.read_bytes() for p in folder.iterdir()}
    monkeypatch.setattr("sys.argv", ["vits-run", *argv])

    # No dataset is provided: refusal must precede even loading generation inputs.
    with pytest.raises(SystemExit, match="--tag"):
        run.main()

    assert {p.name: p.read_bytes() for p in folder.iterdir()} == before


@pytest.mark.parametrize("policy", [{"sql_timeout_s": None}, {"timeout": 7.0}, {}])
def test_analyze_inherits_and_overrides_policy_without_mutating_run(
    tmp_path, dataset, advancing_clock, policy
):
    pred = write_run(
        tmp_path,
        policy,
        method="exec_feedback",
        fb_trigger="error",
        fb_rounds=0,
        fb_value_hints=True,
        fb_rows=3,
    )
    prediction = {
        "id": "bird-train-00000",
        "sql": BOUNDED_SQL,
        "trace": [{"sql": BOUNDED_SQL, "status": "ok", "result_hash": "sum"}],
        "chosen_attempt": 0,
        "stop": "accepted",
        "calls": [],
    }
    pred.write_text(json.dumps(prediction) + "\n", encoding="utf-8")
    config = pred.parent / "run_config.json"
    original = config.read_bytes()
    effective = policy.get("sql_timeout_s", policy.get("timeout", 30.0))

    report = analyze(pred, workers=1)

    assert report["sql_timeout_s"] == effective
    assert report["timeout_rate"] == (None if effective is None else 1.0)
    assert report["grid"][0]["ex"] == (100.0 if effective is None else 0.0)
    attempt = read_jsonl(pred.parent / "attempts.jsonl")[0]
    assert attempt["correct"] is (effective is None)
    assert analyze(pred, timeout=None, workers=1)["grid"][0]["ex"] == 100.0
    assert analyze(pred, timeout=7.0, workers=1)["grid"][0]["ex"] == 0.0
    assert config.read_bytes() == original
