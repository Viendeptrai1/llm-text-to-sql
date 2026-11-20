"""Tally the manual error analysis.

    uv run python scripts/report_error_analysis.py

Reads outputs/error_analysis/labels.jsonl (one hand label per sampled example,
see scripts/error_sample.py for the sample and docs/phan-tich-loi.md for the
categories) and writes outputs/error_analysis/report.json: counts per category,
overall and per dataset and model, plus three flags:

    acceptable   a reader would accept the predicted answer (gold wrong or too
                 strict, or only column order / output format differs)
    vietnamese   the error involves the Vietnamese question (translation loses
                 a constraint, an ambiguous word) or a Vietnamese answer value
    count_zero   the query is a COUNT that returned 0: the result is not empty,
                 so feedback is not triggered, though it is often a value mismatch

Claude made the first-pass labels. When outputs/error_analysis/review.jsonl exists
(the "Rà nhãn" tab of the demo, `python -m demo --review-only`), the
reviewer's label replaces Claude's for every reviewed example, and agreement on
the blind subset is reported: raw agreement and Cohen's kappa for the category,
raw agreement for each flag. count_zero is computed, never reviewed.
"""

from __future__ import annotations

import json
from collections import Counter

from vitext2sql.data import ROOT
from vitext2sql.evaluate import read_jsonl

DIR = ROOT / "outputs" / "error_analysis"
CATEGORIES = (
    "schema", "filter", "join", "aggregation", "structure", "order_limit",
    "output", "evidence", "question", "gold",
)  # fmt: skip
FLAGS = ("acceptable", "vietnamese", "count_zero")


def tally(labels: list[dict]) -> dict:
    cats = Counter(x["category"] for x in labels)
    return {
        "n": len(labels),
        "categories": {c: cats.get(c, 0) for c in CATEGORIES},
        **{f: sum(x[f] for x in labels) for f in FLAGS},
    }


def kappa(pairs: list[tuple[str, str]]) -> float | None:
    """Cohen's kappa for two raters over the same items."""
    n = len(pairs)
    if not n:
        return None
    observed = sum(a == b for a, b in pairs) / n
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    expected = sum(left[c] * right[c] for c in left) / (n * n)
    return round((observed - expected) / (1 - expected), 3) if expected < 1 else 1.0


def agreement(claude: dict[str, dict], reviews: list[dict]) -> dict:
    blind = [r for r in reviews if r.get("blind")]
    pairs = [(claude[r["key"]]["category"], r["blind"]["label"]) for r in blind]
    out = {
        "n_blind": len(blind),
        "category_agree": sum(a == b for a, b in pairs),
        "category_kappa": kappa(pairs),
    }
    for flag in ("acceptable", "vietnamese"):
        out[f"{flag}_agree"] = sum(claude[r["key"]][flag] == r["blind"][flag] for r in blind)
    out["final_changed"] = sum(claude[r["key"]]["category"] != r["category"] for r in reviews)
    return out


def main() -> None:
    labels = list(read_jsonl(DIR / "labels.jsonl"))
    claude = {f"{x['model']}/{x['id']}": x for x in labels}
    reviews = list(read_jsonl(DIR / "review.jsonl")) if (DIR / "review.jsonl").exists() else []
    for r in reviews:  # keyed like labels.jsonl, independent of the demo's key format
        r["key"] = f"{r['model']}/{r['id']}"
    for r in reviews:  # the reviewer's label is final; count_zero stays computed
        claude_label = claude[r["key"]]
        labels[labels.index(claude_label)] = claude_label | {
            "category": r["category"],
            "acceptable": r["acceptable"],
            "vietnamese": r["vietnamese"],
            "note": r["note"] or claude_label["note"],
        }
    unknown = {x["category"] for x in labels} - set(CATEGORIES)
    if unknown:
        raise SystemExit(f"unknown categories: {unknown}")
    groups = {"all": labels}
    for key in ("dataset", "model"):
        for value in sorted({x[key] for x in labels}):
            groups[value] = [x for x in labels if x[key] == value]
    report = {name: tally(xs) for name, xs in groups.items()}
    report["source"] = {"reviewed": len(reviews), "claude_only": len(labels) - len(reviews)}
    report["agreement"] = agreement(claude, reviews)
    report["acceptable_by_category"] = dict(
        Counter(x["category"] for x in labels if x["acceptable"]).most_common()
    )
    (DIR / "report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")

    names = [g for g in groups]
    print(f"{'category':<12}" + "".join(f"{g[:10]:>12}" for g in names))
    for c in CATEGORIES:
        print(f"{c:<12}" + "".join(f"{report[g]['categories'][c]:>12}" for g in names))
    for f in ("n", *FLAGS):
        print(f"{f:<12}" + "".join(f"{report[g][f]:>12}" for g in names))
    print(f"\nacceptable by category: {report['acceptable_by_category']}")
    print(f"labels: {report['source']}; blind agreement: {report['agreement']}")
    print(f"wrote {(DIR / 'report.json').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
