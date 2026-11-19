"""Load ViSpider / ViBIRD into one common Example shape."""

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
    "vispider": {"splits": ("train", "dev", "test"), "sql_field": "query"},
    "vibird": {"splits": ("train", "dev"), "sql_field": "SQL"},
}


@dataclass(frozen=True)
class Example:
    id: str
    dataset: str
    split: str
    db_id: str
    question: str  # in the requested language
    evidence: str  # BIRD external knowledge; "" for ViSpider
    gold_sql: str
    db_path: Path
    meta: dict = field(default_factory=dict)  # sql_class, difficulty, translation_method


def db_path(dataset: str, split: str, db_id: str, data_dir: Path = DATA_DIR) -> Path:
    if dataset == "vispider":
        folder = "test_database" if split == "test" else "database"
        return data_dir / "spider" / folder / db_id / f"{db_id}.sqlite"
    return data_dir / "bird" / f"{split}_databases" / db_id / f"{db_id}.sqlite"


def load_examples(
    dataset: str, split: str = "dev", lang: str = "vi", data_dir: Path = DATA_DIR
) -> list[Example]:
    """lang="vi" uses the Vietnamese fields; lang="en" uses the original English ones."""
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
        examples.append(
            Example(
                id=row["id"],
                dataset=dataset,
                split=split,
                db_id=row["db_id"],
                question=row[f"question{suffix}"],
                evidence=row.get(f"evidence{suffix}") or "",
                gold_sql=row[spec["sql_field"]],
                db_path=db_path(dataset, split, row["db_id"], data_dir),
                meta={
                    k: row[k]
                    for k in ("sql_class", "difficulty", "translation_method")
                    if row.get(k) is not None
                },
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
