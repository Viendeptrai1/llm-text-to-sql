"""Every official-fit omission has a traceable reason."""

import pytest

from vitext2sql.preparation.vietnamese_exclusions import _fit_omissions


def test_fit_omissions_preserves_stage_reason_and_refuses_unexplained_drop():
    raw = {
        name: {"id": name, "db_id": "school", "question_vi": f"Câu {name}"}
        for name in ("a", "b", "c", "d")
    }
    train = {"a": {"id": "a"}}
    vi_reviews = {"b": {"reason": "old_literal_in_input_evidence"}}
    english = {"c": {"status": "rejected", "reason": "SQL thiếu bảng/cột"}}
    rows = _fit_omissions({"a", "b", "c"}, train, raw, vi_reviews, english)
    assert [(row["id"], row["stage"], row["status"], row["reason"]) for row in rows] == [
        ("b", "vietnamese", "review", "old_literal_in_input_evidence"),
        ("c", "english_quality", "rejected", "SQL thiếu bảng/cột"),
    ]
    with pytest.raises(ValueError, match="No accountable reason"):
        _fit_omissions({"a", "d"}, train, raw, vi_reviews, english)
