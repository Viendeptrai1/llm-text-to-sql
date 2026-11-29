"""Vietnamese evidence fallback and question-only grounded facts."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from vitext2sql.column_descriptions import load_column_descriptions, select_grounded_evidence
from vitext2sql.data import Example, load_examples, vietnamese_evidence


@pytest.mark.parametrize("value", ["FALSE", "This is not.", "(no evidence)",
                                    "Không có bằng chứng", "Đây không phải", "Không", "", None])
def test_placeholder_falls_back_or_is_missing(value):
    assert vietnamese_evidence({"evidence_vi": value, "evidence": "  Original fact.  "}) == (
        "  Original fact.  ", "en_fallback"
    )
    for english in (None, "", "FALSE;", "This is not", "(no evidence)"):
        assert vietnamese_evidence({"evidence_vi": value, "evidence": english}) == ("", "missing")


def test_meaningful_vietnamese_is_preserved():
    assert vietnamese_evidence({"evidence_vi": "  Không có học sinh nào nghỉ.  ",
                                "evidence": "No students were absent."}) == (
        "  Không có học sinh nào nghỉ.  ", "vi"
    )
    assert vietnamese_evidence({"evidence_vi": "Điểm B là 3", "evidence": ""}) == (
        "Điểm B là 3", "vi"
    )


def test_reviewed_translation_requires_matching_english_source():
    row = {"id": "bird-train-07958", "evidence_vi": "",
           "evidence": "art category refers to category = 'arts'"}
    assert vietnamese_evidence(row) == (
        "Danh mục nghệ thuật tương ứng với category = 'arts'.", "vi_translated_en"
    )
    with pytest.raises(ValueError, match="English evidence changed"):
        vietnamese_evidence({**row, "evidence": "A different fact."})


def test_load_examples_provenance_and_unchanged_english(tmp_path):
    folder = tmp_path / "vibird"
    folder.mkdir()
    rows = [
        {"id": "1", "db_id": "db", "question": "English?", "question_vi": "Việt?",
         "SQL": "SELECT 1", "evidence": "  Original fact.  ", "evidence_vi": "Không"},
        {"id": "2", "db_id": "db", "question": "English?", "question_vi": "Việt?",
         "SQL": "SELECT 1", "evidence": "FALSE", "evidence_vi": "Thông tin"},
        {"id": "3", "db_id": "db", "question": "English?", "question_vi": "Việt?",
         "SQL": "SELECT 1", "evidence": "", "evidence_vi": ""},
    ]
    (folder / "vibird_train.json").write_text(
        json.dumps(rows, ensure_ascii=False), encoding="utf-8"
    )
    vi = load_examples("vibird", "train", "vi", tmp_path)
    assert [(ex.evidence, ex.meta["evidence_source"]) for ex in vi] == [
        ("  Original fact.  ", "en_fallback"), ("Thông tin", "vi"), ("", "missing")
    ]
    en = load_examples("vibird", "train", "en", tmp_path)
    assert [ex.evidence for ex in en] == ["Original fact.", "", ""]
    assert all("evidence_source" not in ex.meta for ex in en)


@pytest.mark.parametrize(("rule_id", "question"), [
    ("cs_semester_registration_grade", "Ai có điểm grade là B?"),
    ("cs_semester_registration_grade", "Ai có điểm B?"),
    ("cs_semester_registration_grade", "Ai có điểm D?"),
    ("cs_semester_registration_grade", "Who has a grade of B?"),
    ("cs_semester_registration_grade", "Who has a grade of D?"),
    ("movielens_revenue_order", "Ai có doanh thu trung bình cao nhất?"),
    ("movielens_revenue_order", "Who has the highest level of average revenue?"),
    ("simpson_credit_flags", "Ai được ghi công?"),
    ("simpson_credit_flags", "Who was given credit?"),
    ("legislator_term_party", "Có bao nhiêu nhiệm kỳ trong đảng?"),
    ("legislator_term_party", "The party during how many terms?"),
    ("olympics_height_units", "Chiều cao của vận động viên?"),
    ("olympics_height_units", "What is the height?"),
    ("olympics_weight_units", "Cân nặng của vận động viên?"),
    ("olympics_weight_units", "What is the weight?"),
    ("food_inspection_salary_units", "Lương của nhân viên?"),
    ("food_inspection_salary_units", "What is the salary?"),
])
def test_grounded_rule_uses_question_not_gold_or_id(tmp_path, rule_id, question):
    root = Path(__file__).resolve().parents[1]
    rules = json.loads((root / "notebooks/data_preparation/verified_evidence_rules.json")
                       .read_text(encoding="utf-8"))["rules"]
    rule = next(item for item in rules if item["id"] == rule_id)
    record = {"split": rule["split"], "db_id": rule["db_id"], "table": rule["table"],
              "column": rule["column"], "column_description": "",
              "evidence_rules": [{"id": rule_id, "text": rule["text"],
                                  "source": rule["csv"], "triggers": rule["triggers"]}]}
    path = tmp_path / "metadata.jsonl"
    path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    index = load_column_descriptions(path)
    ex = Example("one", "vibird", rule["split"], rule["db_id"], question, "",
                 "SELECT secret_answer", tmp_path / "unused.sqlite")
    selected = select_grounded_evidence(ex, index)
    assert [fact.rule_id for fact in selected] == [rule_id]
    assert select_grounded_evidence(replace(ex, id="other", gold_sql="SELECT 1"), index) == selected
    assert select_grounded_evidence(replace(ex, question="A different question?"), index) == []
    assert select_grounded_evidence(replace(ex, evidence="Existing fact"), index) == []
