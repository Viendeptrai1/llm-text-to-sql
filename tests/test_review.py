"""Label-review store of the demo: blind labels, validation, hidden fields."""

import json

import pytest

from demo.review import Task


@pytest.fixture
def task(tmp_path):
    sample, labels = [], []
    for split in ("dev", "test"):
        for i in range(20):
            row = {"id": f"q{i}", "dataset": "vispider", "split": split}
            sample.append(row | {"question_vi": "?", "outcome": {"m": {"vi": False}}})
            labels.append(row | {"quality": "ok", "term": False, "evidence": False, "note": ""})
    for name, rows in (("sample", sample), ("labels", labels)):
        (tmp_path / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return Task(
        name="t",
        title="T",
        folder=tmp_path,
        field="quality",
        choices={"ok": "", "minor": "", "meaning": ""},
        flags={"term": "", "evidence": ""},
        strata=("dataset", "split"),
        hidden=("outcome",),
    )


def label(key, value="minor", blind=False):
    return {
        "key": key,
        "label": value,
        "term": True,
        "evidence": False,
        "note": " x ",
        "blind": blind,
    }


def test_blind_subset_fixed_and_hidden_fields_dropped(task):
    items = task.state()["items"]
    assert len(items) == 40 and all("outcome" not in i for i in items)
    blind = [i["key"] for i in items if i["blind_subset"]]
    assert len(blind) == 30
    assert sum(k.startswith("vispider/dev/") for k in blind) == 15  # balanced over strata
    del task.items  # rebuild from disk: same subset
    assert blind == [i["key"] for i in task.state()["items"] if i["blind_subset"]]


def test_blind_label_kept_after_revision(task):
    key = next(i["key"] for i in task.state()["items"] if i["blind_subset"])
    task.save(label(key, "meaning", blind=True))
    out = task.save(label(key, "minor"))
    review = out["review"]
    assert (review["label"], review["quality"], review["note"]) == ("minor", "minor", "x")
    assert review["blind"]["label"] == "meaning"
    assert out["summary"] == {"total": 40, "reviewed": 1, "blind_total": 30, "blind_done": 1,
                              "blind_agree": 0, "changed": 1}  # fmt: skip
    saved = [json.loads(x) for x in task.review.read_text().splitlines()]
    assert [(r["key"], r["dataset"], r["split"]) for r in saved] == [(key, "vispider", key[9:12])]


def test_invalid_reviews_rejected(task):
    open_key = next(i["key"] for i in task.state()["items"] if not i["blind_subset"])
    for bad in (
        label("nope/none"),
        label(open_key, "made-up"),
        label(open_key, blind=True),  # not in the blind subset
        label(open_key) | {"term": "yes"},
        label(open_key) | {"note": "x" * 2000},
    ):
        with pytest.raises(ValueError):
            task.save(bad)
    assert not task.review.exists()
