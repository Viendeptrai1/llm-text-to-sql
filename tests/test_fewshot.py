"""Few-shot selection and prompts. No model and no downloaded data needed."""

import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

from vitext2sql.data import Example
from vitext2sql.fewshot import Retriever, choose_shots
from vitext2sql.prompts import few_shot_messages, zero_shot_messages


def ex(i, q, sql="SELECT 1", evidence="", db=Path("x.sqlite")):
    return Example(f"p-{i}", "vibird", "train", "db", q, evidence, sql, db, {})


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "singers.sqlite"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE singer (id INTEGER, name TEXT, country TEXT)")
    conn.close()
    return path


POOL = [
    ex(1, "Có bao nhiêu ca sĩ?", "SELECT count(*)  FROM singer"),
    ex(2, "Liệt kê tên các bài hát của ca sĩ trẻ nhất.", "SELECT song FROM singer"),
    ex(3, "Tổng doanh thu của cửa hàng năm 2020 là bao nhiêu?", "SELECT sum(x) FROM sales"),
    ex(4, "Trung bình tuổi của các ca sĩ là bao nhiêu?", "SELECT avg(age) FROM singer"),
]


def test_similar_returns_closest_last_and_skips_the_question_itself():
    target = ex(9, "Có bao nhiêu ca sĩ đến từ Pháp?")
    shots = Retriever(POOL).top(target.question, 2)
    assert [s.id for s in shots][-1] == "p-1"  # most similar sits next to the task
    assert "p-3" not in {s.id for s in shots}
    assert all(s.id != "p-1" for s in Retriever(POOL).top(POOL[0].question, 3, exclude="p-1"))


def test_similar_fills_up_when_nothing_matches():
    assert len(Retriever(POOL).top("zzz qqq", 3)) == 3


def test_random_is_reproducible_per_question_and_excludes_it():
    a = choose_shots(POOL[0], 2, "random", POOL)
    assert a == choose_shots(POOL[0], 2, "random", POOL) and POOL[0] not in a
    assert choose_shots(POOL[0], 0, "similar", POOL) == []


def test_few_shot_prompt_shows_examples_but_not_the_target_gold(db):
    target = ex(9, "Có bao nhiêu ca sĩ đến từ Pháp?", sql="SELECT secret FROM gold", db=db)
    shots = [POOL[0], ex(5, "Câu hỏi?", "SELECT a  FROM t", evidence="a là b")]
    msgs = few_shot_messages(target, shots)
    user = msgs[-1]["content"]
    assert "SQL: SELECT count(*) FROM singer" in user  # whitespace normalised
    assert "External knowledge: a là b" in user and "secret" not in user
    assert user.index("Câu hỏi?") < user.index("Có bao nhiêu ca sĩ đến từ Pháp?")
    # The schema comes first, as in zero-shot: prompts on one database share a prefix.
    zero = zero_shot_messages(target)[-1]["content"]
    assert user.startswith(zero.split("\n\nExternal knowledge:")[0])
    assert msgs[0] == zero_shot_messages(target)[0]  # same system message
    assert few_shot_messages(target, []) == zero_shot_messages(target)


def test_exec_feedback_starts_from_the_few_shot_prompt(monkeypatch, db):
    import vitext2sql.methods as methods

    seen = []

    class OneReply:
        def complete(self, messages, **_):
            from vitext2sql.llm import Reply

            seen.append(messages)
            return Reply("```sql\nSELECT 1\n```", 1, 1, "stop", 0.1)

    monkeypatch.setattr(methods, "shots_for", lambda e, cfg: POOL[:1])
    cfg = SimpleNamespace(sample_rows=0, timeout=5.0)
    out = methods.exec_feedback(ex(9, "Có bao nhiêu ca sĩ?", db=db), OneReply(), cfg)
    assert out["shot_ids"] == ["p-1"] and "Examples of questions" in seen[0][-1]["content"]
