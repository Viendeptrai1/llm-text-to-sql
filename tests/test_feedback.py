"""Tests for execution feedback. No model and no downloaded data needed."""

import sqlite3
from types import SimpleNamespace

import pytest

from vitext2sql.analyze import derive
from vitext2sql.data import Example
from vitext2sql.executor import execute, result_hash
from vitext2sql.feedback import (
    FeedbackConfig,
    build_feedback,
    diagnose,
    pick_final,
    should_trigger,
    value_hints,
)
from vitext2sql.llm import Reply
from vitext2sql.methods import exec_feedback
from vitext2sql.statistics import mcnemar, wilson


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "heroes.sqlite"
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE race (id INTEGER PRIMARY KEY, race TEXT);
        CREATE TABLE hero (id INTEGER PRIMARY KEY, name TEXT, race_id INTEGER, height INTEGER);
        INSERT INTO race VALUES (1, 'Human'), (2, 'Human / Clone'), (3, 'Android');
        INSERT INTO hero VALUES (1, 'Ana', 1, 185), (2, 'Bo', 3, NULL);
        """
    )
    conn.close()
    return path


class FakeLLM:
    """Replies with a fixed script and records what it was sent."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.seen = []

    def complete(self, messages, **_):
        self.seen.append([dict(m) for m in messages])
        return Reply(f"```sql\n{self.replies.pop(0)}\n```", 100, 10, "stop", 0.5)


def run(db, llm, **fb):
    cfg = SimpleNamespace(sample_rows=0, timeout=5.0, **{f"fb_{k}": v for k, v in fb.items()})
    ex = Example("x-1", "vibird", "dev", "heroes", "câu hỏi", "", "SELECT 1", db, {})
    return exec_feedback(ex, llm, cfg)


BAD_VALUE = "SELECT h.name FROM hero AS h JOIN race AS r ON h.race_id = r.id WHERE r.race = 'human'"
GOOD = BAD_VALUE.replace("'human'", "'Human'")


def test_diagnose(db):
    assert diagnose(execute(db, "SELECT nope FROM hero")) == "error"
    assert diagnose(execute(db, "SELECT name FROM hero WHERE id > 9")) == "empty"
    assert diagnose(execute(db, "SELECT height FROM hero WHERE id = 2")) == "null"
    assert diagnose(execute(db, "SELECT name FROM hero")) == "ok"


def test_diagnose_cannot_call_truncated_preview_all_null(db):
    preview = execute(db, "SELECT height FROM hero ORDER BY id DESC", max_rows=1)
    assert preview.rows == [(None,)] and preview.truncated
    assert diagnose(preview) == "ok"


def test_trigger_levels_are_nested():
    fired = {t: [s for s in ("error", "timeout", "empty", "null", "ok") if should_trigger(s, t)]
             for t in ("error", "empty", "always")}  # fmt: skip
    assert fired["error"] == ["error", "timeout"]
    assert fired["empty"] == ["error", "timeout", "empty", "null"]
    assert fired["always"] == ["error", "timeout", "empty", "null", "ok"]


def test_config_rejects_always_without_rows():
    with pytest.raises(ValueError):
        FeedbackConfig(trigger="always", show_rows=0)
    assert FeedbackConfig(trigger="always", show_rows=3).slug() == "always-hints-schema-rows3-r2"


def test_value_hints_resolve_alias_and_find_case_mismatch(db):
    (hint,) = value_hints(db, BAD_VALUE)
    assert hint.startswith("- race.race has no value 'human'.") and "'Human'" in hint


def test_value_hints_silent_when_literal_exists_or_is_a_pattern(db):
    assert value_hints(db, GOOD) == []
    assert value_hints(db, "SELECT * FROM race WHERE race LIKE '%uman%'") == []
    assert value_hints(db, "SELECT * FROM race WHERE nope = 'x'") == []


def test_value_hints_fall_back_to_close_and_example_values(db):
    (typo,) = value_hints(db, "SELECT * FROM race WHERE race = 'Andriod'")
    assert "'Android'" in typo
    (unrelated,) = value_hints(db, "SELECT * FROM race WHERE race = 'zzz'")
    assert "Stored values include" in unrelated


def test_build_feedback_messages(db):
    cfg = FeedbackConfig(trigger="always", show_rows=1)
    error = build_feedback(execute(db, "SELECT nope FROM hero"), cfg)
    assert "no such column: nope" in error and "Fix the query" in error
    empty = build_feedback(execute(db, BAD_VALUE), cfg, ["- race.race has no value 'human'."])
    assert "returned 0 rows" in empty and "race.race has no value" in empty
    assert "return the same query unchanged" in empty
    ok = build_feedback(execute(db, "SELECT id, name FROM hero ORDER BY id", max_rows=1), cfg)
    assert "First 1 rows:\nid | name\n1 | Ana" in ok and "Check whether this result" in ok


def test_loop_repairs_empty_result_using_hints(db):
    llm = FakeLLM(BAD_VALUE, GOOD)
    out = run(db, llm)
    assert out["sql"] == GOOD and out["sql_initial"] == BAD_VALUE
    assert out["llm_calls"] == 2 and out["stop"] == "accepted"
    assert [s["status"] for s in out["trace"]] == ["empty", "ok"]
    assert "'Human'" in llm.seen[1][-1]["content"]  # the hint reached the model


def test_loop_does_not_touch_a_query_that_runs(db):
    out = run(db, FakeLLM(GOOD))
    assert out["llm_calls"] == 1 and out["stop"] == "accepted" and "feedback" not in out["trace"][0]


def test_trigger_error_ignores_empty_results(db):
    assert run(db, FakeLLM(BAD_VALUE), trigger="error")["llm_calls"] == 1


def test_loop_stops_when_model_keeps_its_query(db):
    out = run(db, FakeLLM(BAD_VALUE, BAD_VALUE, GOOD))
    assert out["stop"] == "unchanged" and out["llm_calls"] == 2 and out["sql"] == BAD_VALUE


def test_loop_respects_max_rounds(db):
    out = run(db, FakeLLM("SELECT a FROM hero", "SELECT b FROM hero", "SELECT c FROM hero"))
    assert out["stop"] == "max_rounds" and out["llm_calls"] == 3 and len(out["trace"]) == 3
    assert run(db, FakeLLM(BAD_VALUE), rounds=0)["llm_calls"] == 1


def test_broken_repair_falls_back_to_last_runnable_attempt(db):
    out = run(db, FakeLLM(BAD_VALUE, "SELECT nope FROM hero"), rounds=1)
    assert out["sql"] == BAD_VALUE and out["chosen_attempt"] == 0
    assert pick_final([{"status": "error"}, {"status": "error"}]) == 1


def test_always_trigger_shows_rows_and_accepts_confirmation(db):
    llm = FakeLLM(GOOD, GOOD)
    out = run(db, llm, trigger="always", rows=3)
    assert out["stop"] == "unchanged" and out["sql"] == GOOD
    assert "All 1 rows:\nname\nAna" in llm.seen[1][-1]["content"]


def test_failing_outcomes_get_the_same_message_whatever_show_rows_is(db):
    # This is what makes an `always` run contain the `empty` and `error` variants.
    for sql in ("SELECT nope FROM hero", BAD_VALUE, "SELECT height FROM hero WHERE id = 2"):
        res = execute(db, sql)
        plain = build_feedback(res, FeedbackConfig(trigger="empty"))
        assert plain == build_feedback(res, FeedbackConfig(trigger="always", show_rows=5))


def test_loop_logs_every_call_and_attempt(db):
    out = run(db, FakeLLM(BAD_VALUE, BAD_VALUE))
    assert len(out["calls"]) == 2 and len(out["trace"]) == 1  # the repeat adds no attempt
    assert out["calls"][0]["prompt_tokens"] == 100 and out["calls"][0]["finish_reason"] == "stop"
    step = out["trace"][0]
    assert step["n_rows"] == 0 and step["columns"] == ["name"] and step["hints"]
    assert step["result_hash"] and out["prompt_sha"]


def test_result_hash_ignores_order_and_duplicates():
    assert result_hash([(1, "a"), (2, "b"), (1, "a")]) == result_hash([(2, "b"), (1, "a")])
    assert result_hash([(1,)]) != result_hash([(2,)]) and result_hash(None) is None


def test_derive_weaker_variants_from_an_always_run(db):
    wrong_column = GOOD.replace("h.name", "h.id")
    out = run(db, FakeLLM(BAD_VALUE, wrong_column, GOOD, GOOD), trigger="always", rows=3, rounds=4)
    assert [s["status"] for s in out["trace"]] == ["empty", "ok", "ok"] and out[
        "stop"
    ] == "unchanged"
    assert derive(out, "always", 4) == {"chosen": 2, "stop": "unchanged", "n_calls": 4}
    assert derive(out, "always", 1) == {"chosen": 1, "stop": "max_rounds", "n_calls": 2}
    assert derive(out, "empty", 4) == {"chosen": 1, "stop": "accepted", "n_calls": 2}
    assert derive(out, "error", 4) == {"chosen": 0, "stop": "accepted", "n_calls": 1}
    assert derive(out, "empty", 0) == {"chosen": 0, "stop": "max_rounds", "n_calls": 1}
    # ...and the derived `empty` variant is what a real `empty` run produces.
    real = run(db, FakeLLM(BAD_VALUE, wrong_column), trigger="empty", rounds=4)
    assert real["sql"] == out["trace"][1]["sql"] and real["llm_calls"] == 2


def test_statistics_helpers():
    assert mcnemar(0, 0) == 1.0 and mcnemar(5, 5) == 1.0 and mcnemar(10, 0) < 0.01
    low, high = wilson(50, 100)
    assert 39 < low < 41 and 59 < high < 61


def test_loop_stops_when_model_goes_back_to_an_earlier_query(db):
    broken = "SELECT nope FROM hero"
    out = run(db, FakeLLM(broken, GOOD, broken, GOOD), trigger="always", rows=3, rounds=4)
    assert out["stop"] == "repeated" and out["llm_calls"] == 3 and len(out["trace"]) == 2
    assert out["answer_attempt"] == 0 and out["sql"] == GOOD  # its answer fails: keep the fix
    assert derive(out, "always", 4) == {"chosen": 1, "stop": "repeated", "n_calls": 3}
    # Going back to an earlier query that runs is the model's answer.
    other = GOOD.replace("h.name", "h.id")
    out = run(db, FakeLLM(GOOD, other, GOOD), trigger="always", rows=3, rounds=4)
    assert out["stop"] == "repeated" and out["sql"] == GOOD and out["chosen_attempt"] == 0


def test_value_hint_says_when_the_table_is_empty(db):
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE venue (id INTEGER, name TEXT)")
    conn.close()
    assert value_hints(db, "SELECT * FROM venue WHERE name = 'NIPS'") == [
        "- Table venue has no rows at all, so no filter on it can match."
    ]


# ---------------------------------------------------------------- schema hints


@pytest.fixture
def credits_db(tmp_path):
    path = tmp_path / "law.sqlite"
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE Credit (episode_id TEXT, person_id TEXT, role TEXT);
        CREATE TABLE Vote (episode_id TEXT, stars INTEGER, votes INTEGER);
        CREATE TABLE Person (person_id TEXT, name TEXT);
        """
    )
    conn.close()
    return path


def test_schema_hint_column_on_wrong_alias(credits_db):
    from vitext2sql.feedback import schema_hints

    sql = "SELECT AVG(T2.stars) FROM Person AS T1 JOIN Credit AS T2 ON T1.person_id = T2.person_id"
    lines = schema_hints(credits_db, sql, "OperationalError: no such column: T2.stars")
    assert lines[0] == "- Table Credit (alias T2) has no column stars. Tables that have it: Vote."
    assert lines[1].startswith("- Columns of Credit: episode_id, person_id, role")


def test_schema_hint_unknown_column_suggests_close_names(credits_db):
    from vitext2sql.feedback import schema_hints

    lines = schema_hints(
        credits_db, "SELECT star FROM Vote", "OperationalError: no such column: star"
    )
    assert lines == ["- No table has a column named star. Similar names: stars (Vote)."]


def test_schema_hint_table_and_ambiguous(credits_db):
    from vitext2sql.feedback import schema_hints

    assert schema_hints(
        credits_db, "SELECT 1 FROM Votes", "OperationalError: no such table: Votes"
    ) == ["- There is no table Votes. Tables with similar names: Vote."]
    sql = "SELECT episode_id FROM Credit JOIN Vote ON Credit.episode_id = Vote.episode_id"
    lines = schema_hints(credits_db, sql, "OperationalError: ambiguous column name: episode_id")
    assert "(Credit, Vote)" in lines[0]
    assert schema_hints(credits_db, sql, None) == []


def test_slug_marks_schema_hints_and_keeps_v1_names():
    assert FeedbackConfig().slug() == "empty-hints-schema-rows0-r2"
    assert FeedbackConfig(schema_hints=False).slug() == "empty-hints-rows0-r2"


# ---------------------------------------------------------------- control variants


def test_control_configs_are_validated_and_named():
    assert FeedbackConfig(trigger="always", content="none").slug() == "always-review-r2"
    assert FeedbackConfig(content="signal", max_rounds=1).slug() == "empty-signal-r1"
    with pytest.raises(ValueError):
        FeedbackConfig(trigger="always", content="none", show_rows=3)  # rows are execution
    with pytest.raises(ValueError):
        FeedbackConfig(trigger="always", content="signal")  # would say nothing
    with pytest.raises(ValueError):
        FeedbackConfig(content="maybe")


def test_control_messages_hide_the_execution(db):
    review = FeedbackConfig(trigger="always", content="none")
    signal = FeedbackConfig(content="signal")
    outcomes = [execute(db, q) for q in ("SELECT nope FROM hero", BAD_VALUE, GOOD)]
    hint = ["- race.race has no value 'human'. Stored values include: 'Human'."]
    for cfg in (review, signal):
        messages = {build_feedback(res, cfg, hint, schema=["- x"]) for res in outcomes}
        assert len(messages) == 1  # the same text whatever happened
        (text,) = messages
        assert "nope" not in text and "Human" not in text and "0 rows" not in text
    assert "executed" not in build_feedback(outcomes[0], review)


def test_self_review_checks_every_query_and_uses_no_execution(db):
    llm = FakeLLM(GOOD, GOOD)
    out = run(db, llm, trigger="always", content="none")
    assert out["llm_calls"] == 2 and out["stop"] == "unchanged" and out["sql"] == GOOD
    assert "Review your query" in llm.seen[1][-1]["content"]
    assert out["trace"][0]["hints"] == [] and out["trace"][0]["schema_hints"] == []
    # A review that breaks a working query is submitted as is: no fallback on execution.
    broken = "SELECT nope FROM hero"
    out = run(db, FakeLLM(GOOD, broken), trigger="always", content="none", rounds=1)
    assert out["sql"] == broken and out["chosen_attempt"] == 1


def test_signal_tells_only_that_something_is_wrong(db):
    llm = FakeLLM(BAD_VALUE, GOOD)
    out = run(db, llm, content="signal")
    assert out["sql"] == GOOD and out["trace"][0]["hints"] == []
    sent = llm.seen[1][-1]["content"]
    assert "does not answer the question" in sent and "Human" not in sent
    # Execution chose when to ask, so the fallback to a runnable attempt still applies.
    out = run(db, FakeLLM(BAD_VALUE, "SELECT nope FROM hero"), content="signal", rounds=1)
    assert out["sql"] == BAD_VALUE


def test_derive_review_only_on_failing_queries_from_a_self_review_run(db):
    broken = "SELECT nope FROM hero"
    review = run(db, FakeLLM(BAD_VALUE, GOOD, broken), trigger="always", content="none", rounds=2)
    assert [s["status"] for s in review["trace"]] == ["empty", "ok", "error"]
    assert review["sql"] == broken  # self-review on every example: no fallback
    assert derive(review, "always", 2, "none") == {"chosen": 2, "stop": "max_rounds", "n_calls": 3}
    # Reviewing only queries that fail stops at the first one that runs with rows...
    assert derive(review, "empty", 2, "none") == {"chosen": 1, "stop": "accepted", "n_calls": 2}
    # ...which is what a real run with that configuration does.
    real = run(db, FakeLLM(BAD_VALUE, GOOD), trigger="empty", content="none", rounds=2)
    assert real["sql"] == GOOD and real["llm_calls"] == 2
