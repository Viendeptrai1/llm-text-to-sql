"""Draw the sample for the translation-quality check of the reporting sets.

    uv run python scripts/translation_sample.py

Three sources per set (ViSpider dev, ViSpider test, ViBIRD dev):

    random    100 questions drawn uniformly: estimates the share of badly
              translated questions in the set
    en_wins   up to 25 questions both models answer right in English and wrong in
              Vietnamese (zero-shot): where the Vietnamese wording is suspect
    vi_wins   up to 10 questions both models answer right in Vietnamese and wrong
              in English: the contrast group for en_wins

An example drawn by several sources appears once, listing them all. The outcome
of each model in each language is stored for the analysis but not shown while
labelling. Writes outputs/translation_check/sample.jsonl; the labels go in
labels.jsonl (Claude's first pass) and review.jsonl (the reviewer, via the demo).
"""

from __future__ import annotations

import json
import random

from vitext2sql.data import ROOT, select_examples
from vitext2sql.evaluate import read_jsonl

MODELS = ("qwen2.5-coder-7b", "gemma-4-e4b")
SETS = (("vispider", "dev"), ("vispider", "test"), ("vibird", "dev"))
SIZES = {"random": 100, "en_wins": 25, "vi_wins": 10}
SEED = 20261120
OUT = ROOT / "outputs" / "translation_check" / "sample.jsonl"


def outcomes(dataset: str, split: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for model in MODELS:
        for lang in ("vi", "en"):
            path = ROOT / "outputs" / f"{dataset}-{split}-{lang}" / model / "zero_shot"
            for r in read_jsonl(path / "results.jsonl"):
                out.setdefault(r["id"], {}).setdefault(model, {})[lang] = r["correct"]
    return out


def only(outcome: dict, won: str, lost: str) -> bool:
    """Every model is right in language `won` and wrong in `lost`."""
    return all(o[won] and not o[lost] for o in outcome.values())


def main() -> None:
    rows = []
    for dataset, split in SETS:
        cfg = {"dataset": dataset, "split": split, "subset": None}
        vi = {e.id: e for e in select_examples(cfg | {"lang": "vi"})}
        en = {e.id: e for e in select_examples(cfg | {"lang": "en"})}
        outcome = outcomes(dataset, split)
        ids = sorted(vi)
        pools = {
            "random": ids,
            "en_wins": [i for i in ids if only(outcome[i], "en", "vi")],
            "vi_wins": [i for i in ids if only(outcome[i], "vi", "en")],
        }
        picked: dict[str, list[str]] = {}
        for source, pool in pools.items():
            rng = random.Random(f"{SEED}:{dataset}:{split}:{source}")
            for i in rng.sample(pool, min(SIZES[source], len(pool))):
                picked.setdefault(i, []).append(source)
        for i in sorted(picked):
            rows.append(
                {
                    "id": i,
                    "dataset": dataset,
                    "split": split,
                    "db_id": vi[i].db_id,
                    "sources": picked[i],
                    "pool_sizes": {s: len(p) for s, p in pools.items()},
                    "question_vi": vi[i].question,
                    "question_en": en[i].question,
                    "evidence_vi": vi[i].evidence,
                    "evidence_en": en[i].evidence,
                    "gold_sql": vi[i].gold_sql,
                    "outcome": outcome[i],
                }
            )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} examples to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
