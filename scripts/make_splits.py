"""Write the fixed subsets of the train splits to splits/<dataset>_train.json.

    uv run python scripts/make_splits.py

Each train split is divided into two subsets of whole databases:

    tune   held out for developing methods (execution-feedback design, prompts)
           and for picking models; never used to train or as few-shot examples
    fit    everything else: fine-tuning data, few-shot pools

Which databases go to `tune`: `split_by_db` draws whole databases in a seeded
random order. A random draw of ~10 databases can be skewed (e.g. far fewer
JOIN queries than the rest of train), so seeds 0..N_SEEDS-1 are tried and the
one whose sql_class mix is closest to the whole train split (total variation
distance) is kept. translation_method is not balanced: train mixes human, GPT
and open-source-model translations (15/25/60%) with a roughly fixed number of
human and GPT questions per database (ViSpider ~9 + ~20, ViBIRD ~21 + ~39), so
its mix follows database size and cannot be matched with a few small databases.
Dev and test are 100% open-source-model translations; analyses can restrict to
those with the translation_method field. Only train labels are used to choose;
dev and test play no part.

Examples whose gold SQL fails on its database (an error, or the 30 s timeout),
and examples whose gold answer is empty for the wrong reason (it reads a table
with no rows, or filters on a value the database stores in another form; see
scripts/check_gold.py), are left out of both and listed under "excluded" with
the reason. They are read
from the gold run `vits-run --dataset <d> --split train --method gold`; when
that run is missing, nothing is excluded and the file says so. Re-running this
script after the gold run keeps the same databases in `tune`, since the choice
of databases does not depend on the exclusions.

Dev and test are never filtered: they are reported in full.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vitext2sql.data import DATA_DIR, SPLITS_DIR, split_by_db  # noqa: E402

N_SEEDS = 200
# target examples in `tune`, and the largest database allowed in it
PLAN = {
    "vispider": {"target": 500, "max_db_size": 100},
    "vibird": {"target": 500, "max_db_size": 120},
}


BALANCE = ("sql_class",)  # metadata whose mix `tune` should share with train
REPORT = ("sql_class", "translation_method")


def mix(rows: list[dict], key: str) -> dict[str, float]:
    c = Counter(r.get(key) for r in rows)
    return {k: v / len(rows) for k, v in c.items()}


def tv_distance(a: dict[str, float], b: dict[str, float]) -> float:
    return sum(abs(a.get(k, 0) - b.get(k, 0)) for k in a.keys() | b.keys()) / 2


def choose_tune_dbs(rows: list[dict], target: int, max_db_size: int) -> tuple[int, set, float]:
    """(seed, db_ids, distance) for the most representative draw over N_SEEDS seeds."""
    full = {key: mix(rows, key) for key in BALANCE}
    best = None
    for seed in range(N_SEEDS):
        dbs = set(split_by_db(rows, target, max_db_size, seed))
        sub = [r for r in rows if r["db_id"] in dbs]
        d = sum(tv_distance(mix(sub, key), full[key]) for key in BALANCE)
        if best is None or d < best[2]:
            best = (seed, dbs, d)
    return best


def gold_failures(dataset: str) -> dict[str, str] | None:
    path = ROOT / "outputs" / f"{dataset}-train-vi" / "none" / "gold" / "results.jsonl"
    if not path.exists():
        return None
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    # Without a gold error, the gold query ran once but not when run again as the
    # "prediction": it sits near the timeout, so its score would depend on load.
    return {
        r["id"]: r["gold_error"] or f"unstable: gold re-run gave {r['pred_error']}"
        for r in rows
        if not r["correct"]
    }


def unscorable(dataset: str) -> dict[str, str] | None:
    """Gold answers that are empty for the wrong reason (scripts/check_gold.py)."""
    path = ROOT / "outputs" / "gold_check" / f"{dataset}_train.jsonl"
    if not path.exists():
        return None
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if not r.get("unscorable"):
            continue
        if r["empty_tables"]:
            out[r["id"]] = "gold reads a table with no rows: " + ", ".join(r["empty_tables"])
        else:
            m = r["near_misses"][0]
            out[r["id"]] = (
                f"gold value {m['literal']!r} is stored as {m['stored'][0]!r} in {m['column']}"
            )
    return out


def share(rows: list[dict], key: str) -> dict[str, float]:
    c = Counter(r.get(key) for r in rows)
    return {k: round(100 * v / len(rows), 1) for k, v in sorted(c.items(), key=str)}


def main() -> None:
    SPLITS_DIR.mkdir(exist_ok=True)
    for dataset, plan in PLAN.items():
        rows = json.loads((DATA_DIR / dataset / f"{dataset}_train.json").read_text("utf-8"))
        seed, tune_dbs, distance = choose_tune_dbs(rows, plan["target"], plan["max_db_size"])
        bad = gold_failures(dataset)
        empty_for_wrong_reason = unscorable(dataset)
        excluded = (empty_for_wrong_reason or {}) | (bad or {})
        tune = [r for r in rows if r["db_id"] in tune_dbs and r["id"] not in excluded]
        fit = [r for r in rows if r["db_id"] not in tune_dbs and r["id"] not in excluded]

        out = {
            "dataset": dataset,
            "split": "train",
            **plan,
            "seed": seed,
            "tv_distance": round(distance, 4),
            "gold_checked": bad is not None,
            "gold_empty_checked": empty_for_wrong_reason is not None,
            "tune_dbs": sorted(tune_dbs),
            "counts": {"tune": len(tune), "fit": len(fit), "excluded": len(excluded)},
            "excluded": dict(sorted(excluded.items())),
            "subsets": {"tune": [r["id"] for r in tune], "fit": [r["id"] for r in fit]},
        }
        path = SPLITS_DIR / f"{dataset}_train.json"
        path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

        print(
            f"{path.relative_to(ROOT)}: tune {len(tune)} ({len(tune_dbs)} dbs, seed {seed}, "
            f"TV {100 * distance:.1f}%), fit {len(fit)}, excluded {len(excluded)}"
        )
        if bad is None:
            print(f"  WARNING: no gold run for {dataset} train, gold errors not excluded")
        if empty_for_wrong_reason is None:
            print(f"  WARNING: no scripts/check_gold.py output for {dataset} train")
        for key in REPORT:
            t, f = share(tune, key), share(fit, key)
            print(
                f"  {key}: "
                + ", ".join(f"{k} {t.get(k, 0)}/{f.get(k, 0)}" for k in f)
                + "   (% tune/fit)"
            )


if __name__ == "__main__":
    main()
