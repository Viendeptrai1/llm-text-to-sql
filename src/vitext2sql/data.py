"""Load ViSpider / ViBIRD into one common Example shape."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"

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
