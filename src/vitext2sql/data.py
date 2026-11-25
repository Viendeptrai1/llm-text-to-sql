"""Load ViBIRD into the common Example shape."""

from __future__ import annotations

import json
import os
import random
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# VITS_DATA_DIR points at the data when it does not live in the repo, e.g. on a
# Kaggle host where the databases come from mounted datasets.
DATA_DIR = Path(os.environ.get("VITS_DATA_DIR") or ROOT / "data")
# Fixed subsets of the train splits (tune / fit), made by scripts/make_splits.py.
SPLITS_DIR = ROOT / "splits"

DATASETS = {
    "vibird": {"splits": ("train", "dev"), "sql_field": "SQL"},
}

# Reviewed translations are tied to their original text so source changes cannot
# silently reuse an out-of-date translation.
VI_EVIDENCE_TRANSLATIONS = {
    "bird-train-03548": (
        "paper ID of 15 refers to PaperId = 15",
        "ID bài báo là 15 tương ứng với PaperId = 15.",
    ),
    "bird-train-05523": (
        "total dish count for uuid of '510d47e4-2958-a3d9-e040-e00a18064a99' = "
        "SUM(dish_count WHERE uuid = '510d47e4-2958-a3d9-e040-e00a18064a99'); "
        "total dish count for uuid of '510d47e4-295a-a3d9-e040-e00a18064a99 = "
        "SUM(dish_count WHERE uuid = '510d47e4-295a-a3d9-e040-e00a18064a99');",
        "Tổng số món cho uuid '510d47e4-2958-a3d9-e040-e00a18064a99' = "
        "SUM(dish_count WHERE uuid = '510d47e4-2958-a3d9-e040-e00a18064a99'); "
        "tổng số món cho uuid '510d47e4-295a-a3d9-e040-e00a18064a99' = "
        "SUM(dish_count WHERE uuid = '510d47e4-295a-a3d9-e040-e00a18064a99').",
    ),
    "bird-train-06161": (
        "establishment's name refers to dba_name; employee name refers to first_name, "
        "last_name; inspection ID 44256 refers to inspection_id = 44256; "
        "on May 5, 2010 refers to inspection_date = '2010-05-05'",
        "Tên cơ sở tương ứng với dba_name; tên nhân viên tương ứng với first_name, "
        "last_name; ID kiểm tra 44256 tương ứng với inspection_id = 44256; "
        "ngày 5/5/2010 tương ứng với inspection_date = '2010-05-05'.",
    ),
    "bird-train-07958": (
        "art category refers to category = 'arts'",
        "Danh mục nghệ thuật tương ứng với category = 'arts'.",
    ),
    "bird-train-08288": (
        "Bermuda is one of countries",
        "Bermuda là một trong các quốc gia.",
    ),
}


def evidence_status(value) -> str:
    """Distinguish blank English evidence from unusable placeholder strings."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return "missing"
    if not isinstance(value, str):
        return "invalid"
    marker = value.strip().casefold().rstrip(";.").strip()
    if marker in {"false", "this is not", "(no evidence)", "no evidence", "none", "null", "nan"}:
        return "invalid"
    if not marker:
        return "invalid"
    return "present"


def normalize_english_evidence(value) -> str:
    """Return usable English evidence only; never invent or translate it."""
    return value.strip() if evidence_status(value) == "present" else ""


def vietnamese_evidence(row: dict) -> tuple[str, str]:
    """Choose usable Vietnamese evidence, falling back to the original English."""
    value = row.get("evidence_vi")
    marker = value.strip().casefold().rstrip(";.").strip() if isinstance(value, str) else ""
    vi_placeholders = {"không có bằng chứng", "đây không phải", "không"}
    if evidence_status(value) == "present" and marker not in vi_placeholders:
        return value, "vi"
    english = row.get("evidence")
    translation = VI_EVIDENCE_TRANSLATIONS.get(row.get("id"))
    if translation is not None:
        if english != translation[0]:
            raise ValueError(f"English evidence changed for {row['id']}")
        return translation[1], "vi_translated_en"
    if evidence_status(english) == "present":
        return english, "en_fallback"
    return "", "missing"


@dataclass(frozen=True)
class Example:
    id: str
    dataset: str
    split: str
    db_id: str
    question: str  # in the requested language
    evidence: str  # BIRD external knowledge
    gold_sql: str
    db_path: Path
    meta: dict = field(default_factory=dict)  # sql_class, difficulty, translation_method


def db_path(dataset: str, split: str, db_id: str, data_dir: Path = DATA_DIR) -> Path:
    if dataset not in DATASETS:
        raise ValueError(f"unknown dataset {dataset!r}; choose from {sorted(DATASETS)}")
    if split not in DATASETS[dataset]["splits"]:
        raise ValueError(
            f"{dataset} has no split {split!r}; choose from {DATASETS[dataset]['splits']}"
        )
    return data_dir / "bird" / f"{split}_databases" / db_id / f"{db_id}.sqlite"


def load_examples(
    dataset: str, split: str = "dev", lang: str = "vi", data_dir: Path = DATA_DIR
) -> list[Example]:
    """Use Vietnamese fields by default, or original English with lang='en'."""
    if dataset not in DATASETS:
        raise ValueError(f"unknown dataset {dataset!r}; choose from {sorted(DATASETS)}")
    spec = DATASETS[dataset]
    if split not in spec["splits"]:
        raise ValueError(f"{dataset} has no split {split!r}; choose from {spec['splits']}")
    if lang not in ("vi", "en"):
        raise ValueError("lang must be 'vi' or 'en'")

    path = data_dir / dataset / f"{dataset}_{split}.json"
    if not path.exists():
        raise FileNotFoundError(f"{path} missing. Run: uv run python scripts/download_data.py")
    suffix = "_vi" if lang == "vi" else ""
    examples = []
    for row in json.loads(path.read_text(encoding="utf-8")):
        evidence, source = (
            vietnamese_evidence(row) if lang == "vi"
            else (normalize_english_evidence(row.get("evidence")), None)
        )
        examples.append(
            Example(
                id=row["id"],
                dataset=dataset,
                split=split,
                db_id=row["db_id"],
                question=row[f"question{suffix}"],
                evidence=evidence,
                gold_sql=row[spec["sql_field"]],
                db_path=db_path(dataset, split, row["db_id"], data_dir),
                meta={
                    k: row[k]
                    for k in ("sql_class", "difficulty", "translation_method")
                    if row.get(k) is not None
                } | ({"evidence_source": source} if lang == "vi" else {}),
            )
        )
    return examples


def split_by_db(rows: list[dict], target: int, max_db_size: int, seed: int) -> list[str]:
    """db_ids for a held-out subset of whole databases.

    Databases are taken in a seeded random order, skipping those with more than
    `max_db_size` examples (one huge database would dominate the subset), until
    the subset has at least `target` examples. Whole databases are held out so
    the subset is unseen-schema, like dev and test.
    """
    sizes: dict[str, int] = {}
    for row in rows:
        sizes[row["db_id"]] = sizes.get(row["db_id"], 0) + 1
    order = sorted(sizes)
    random.Random(seed).shuffle(order)
    chosen, total = [], 0
    for db in order:
        if total >= target:
            break
        if sizes[db] <= max_db_size:
            chosen.append(db)
            total += sizes[db]
    return sorted(chosen)


def subset_ids(dataset: str, split: str, name: str) -> set[str]:
    path = SPLITS_DIR / f"{dataset}_{split}.json"
    if not path.exists():
        raise FileNotFoundError(f"{path} missing. Run: uv run python scripts/make_splits.py")
    subsets = json.loads(path.read_text(encoding="utf-8"))["subsets"]
    if name not in subsets:
        raise ValueError(f"{path.name} has no subset {name!r}; choose from {sorted(subsets)}")
    return set(subsets[name])


def select_examples(run: dict) -> list[Example]:
    """The examples a run covers, from its run_config: the split, restricted to a
    --subset if given, optionally shuffled with a fixed seed, then cut by --limit.
    Runner, evaluator and analysis all use this, so they always agree on the
    denominator."""
    examples = load_examples(run["dataset"], run["split"], run["lang"])
    if run.get("subset"):
        keep = subset_ids(run["dataset"], run["split"], run["subset"])
        examples = [ex for ex in examples if ex.id in keep]
    if run.get("shuffle") is not None:
        random.Random(run["shuffle"]).shuffle(examples)
    if run.get("limit"):
        examples = examples[: run["limit"]]
    return examples
