"""Translation quality of the reporting sets, from the hand-labelled sample.

    uv run python scripts/report_translation.py

Reads outputs/translation_check/{sample,labels}.jsonl (scripts/translation_sample.py)
and, when it exists, review.jsonl from the "Rà nhãn" tab of the demo: the
reviewer's label replaces Claude's first-pass label for every reviewed example.

Quality labels: ok (same meaning), minor (awkward or a loose term, same answer),
meaning (a constraint is lost, added or changed: the right SQL differs), broken
(not a usable question). "Serious" = meaning + broken.

Reports, with Wilson 95% intervals:
    per set, on the random part of the sample: share of minor and serious
    per source: serious share among random, en_wins and vi_wins examples
    on the random part: zero-shot EX in Vietnamese and English for ok vs. not-ok
Writes outputs/translation_check/report.json.
"""

from __future__ import annotations

import json
from collections import Counter

from vitext2sql.analyze import wilson
from vitext2sql.data import ROOT
from vitext2sql.evaluate import read_jsonl

DIR = ROOT / "outputs" / "translation_check"
QUALITY = ("ok", "minor", "meaning", "broken")
SERIOUS = {"meaning", "broken"}
MODELS = ("qwen2.5-coder-7b", "gemma-4-e4b")


def key(row: dict) -> str:
    return f"{row['dataset']}-{row['split']}/{row['id']}"


def share(k: int, n: int) -> dict:
    return {"k": k, "n": n, "pct": round(100 * k / n, 1) if n else None, "ci95": wilson(k, n)}


def kappa(pairs: list[tuple[str, str]]) -> float | None:
    """Cohen's kappa for two raters over the same items."""
    n = len(pairs)
    if not n:
        return None
    observed = sum(a == b for a, b in pairs) / n
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    expected = sum(left[c] * right[c] for c in left) / (n * n)
    return round((observed - expected) / (1 - expected), 3) if expected < 1 else 1.0


def load() -> tuple[list[dict], dict]:
    sample = {key(r): r for r in read_jsonl(DIR / "sample.jsonl")}
    claude = {key(r): r for r in read_jsonl(DIR / "labels.jsonl")}
    labels = dict(claude)
    reviews = list(read_jsonl(DIR / "review.jsonl")) if (DIR / "review.jsonl").exists() else []
    for r in reviews:  # the reviewer's label is final
        labels[key(r)] = claude[key(r)] | {f: r[f] for f in ("quality", "evidence", "term")}
    blind = [(claude[key(r)]["quality"], r["blind"]["label"]) for r in reviews if r.get("blind")]
    source = {
        "reviewed": len(reviews),
        "claude_only": len(sample) - len(reviews),
        "blind": len(blind),
        "blind_agree": sum(a == b for a, b in blind),
        "blind_kappa": kappa(blind),
        "blind_serious_agree": sum((a in SERIOUS) == (b in SERIOUS) for a, b in blind),
    }
    rows = [sample[k] | {"label": labels[k]} for k in sample]
    return rows, source


def main() -> None:
    rows, source = load()
    report: dict = {"source": source, "per_set": {}, "per_source": {}, "ex_by_quality": {}}
    for name in sorted({f"{r['dataset']}-{r['split']}" for r in rows}):
        rand = [
            r for r in rows if f"{r['dataset']}-{r['split']}" == name and "random" in r["sources"]
        ]
        q = Counter(r["label"]["quality"] for r in rand)
        report["per_set"][name] = {
            "counts": {k: q.get(k, 0) for k in QUALITY},
            "minor": share(q["minor"], len(rand)),
            "serious": share(q["meaning"] + q["broken"], len(rand)),
            "term": share(sum(r["label"]["term"] for r in rand), len(rand)),
            "evidence": share(sum(r["label"]["evidence"] for r in rand), len(rand)),
        }
    for src in ("random", "en_wins", "vi_wins"):
        group = [r for r in rows if src in r["sources"]]
        bad = sum(r["label"]["quality"] in SERIOUS for r in group)
        report["per_source"][src] = share(bad, len(group))

    rand = [r for r in rows if "random" in r["sources"]]
    for status, group in (
        ("ok", [r for r in rand if r["label"]["quality"] == "ok"]),
        ("not_ok", [r for r in rand if r["label"]["quality"] != "ok"]),
    ):
        cell = {"n": len(group)}
        for model in MODELS:
            for lang in ("vi", "en"):
                k = sum(r["outcome"][model][lang] for r in group)
                cell[f"{model}/{lang}"] = round(100 * k / len(group), 1) if group else None
        report["ex_by_quality"][status] = cell

    (DIR / "report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(f"labels: {source}")
    print("\nrandom sample, per set: counts; minor / serious share (95% CI)")
    for name, s in report["per_set"].items():
        print(
            f"  {name:<14} {s['counts']}  minor {s['minor']['pct']}% {s['minor']['ci95']}"
            f"  serious {s['serious']['pct']}% {s['serious']['ci95']}"
            f"  term {s['term']['k']}  evidence {s['evidence']['k']}"
        )
    print("\nserious share by source (all sets)")
    for src, s in report["per_source"].items():
        print(f"  {src:<8} {s['k']}/{s['n']} = {s['pct']}% {s['ci95']}")
    print("\nzero-shot EX on the random sample, by translation quality")
    for status, cell in report["ex_by_quality"].items():
        print(f"  {status:<7} {cell}")
    print(f"\nwrote {(DIR / 'report.json').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
