"""Compile the final dev/test runs into one report (no model calls, no new SQL runs).

    uv run python scripts/report_final.py [--models qwen2.5-coder-7b gemma-4-e4b]

Reads outputs/<set>-<lang>/<model>/<method>/ for the reporting sets (ViSpider dev
and test, ViBIRD dev), Vietnamese and English questions, zero-shot and the
frozen execution-feedback configuration, plus outputs/gold_check/ and the
analysis.json written by vits-analyze. Writes outputs/final/report.json and
prints the tables. Everything is computed from logged files, so the report can
be rebuilt at any time.

Sections:
  main          EX with 95% Wilson CI, executable rate, cost per example
  paired        exact McNemar: feedback vs zero-shot, model vs model, vi vs en
  breakdowns    ViBIRD difficulty, ViSpider sql_class (dev), an approximate
                Spider-style hardness computed from the gold SQL (all sets),
                per database
  feedback      derived variants (error-only trigger, 1 round), first-attempt
                transitions, hints used, stop reasons, oracle EX
  errors        error types of the first attempt and of the submitted query
  noisy gold    EX without gold answers that are empty for the wrong reason
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vitext2sql.analyze import mcnemar, wilson  # noqa: E402
from vitext2sql.data import load_examples  # noqa: E402

SETS = [("vispider", "dev"), ("vispider", "test"), ("vibird", "dev")]
METHODS = {"zero_shot": "zero_shot", "feedback": "exec_feedback-empty-hints-schema-rows0-r2"}
LANGS = ("vi", "en")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x]


def run_dir(ds, split, lang, model, method) -> Path:
    return ROOT / "outputs" / f"{ds}-{split}-{lang}" / model / METHODS[method]


def load_run(ds, split, lang, model, method) -> dict | None:
    d = run_dir(ds, split, lang, model, method)
    if not (d / "results.jsonl").exists():
        return None
    preds = {p["id"]: p for p in read_jsonl(d / "predictions.jsonl")}
    return {
        "dir": d,
        "results": {r["id"]: r for r in read_jsonl(d / "results.jsonl")},
        "preds": preds,
        "metrics": json.loads((d / "metrics.json").read_text()),
        "config": json.loads((d / "run_config.json").read_text()),
        "analysis": json.loads((d / "analysis.json").read_text())
        if (d / "analysis.json").exists()
        else None,
    }


# ---------------------------------------------------------------- hardness


def hardness(sql: str) -> str:
    """Approximation of Spider's hardness rules from the SQL text (no parser).

    comp1: WHERE, GROUP BY, ORDER BY, LIMIT, JOIN, OR, LIKE
    comp2: nested SELECT, UNION / INTERSECT / EXCEPT
    others: >1 aggregate, >1 selected column, >1 WHERE condition, >1 GROUP BY column
    """
    s = " " + re.sub(r"\s+", " ", sql.upper()) + " "
    s_nostr = re.sub(r"'[^']*'|\"[^\"]*\"", "''", s)
    comp1 = sum(
        bool(re.search(p, s_nostr))
        for p in (
            r" WHERE ",
            r" GROUP BY ",
            r" ORDER BY ",
            r" LIMIT ",
            r" JOIN ",
            r" OR ",
            r" LIKE ",
        )
    )
    comp2 = max(0, s_nostr.count("SELECT ") - 1) + len(
        re.findall(r" (UNION|INTERSECT|EXCEPT) ", s_nostr)
    )
    aggs = len(re.findall(r"\b(COUNT|SUM|AVG|MIN|MAX)\s*\(", s_nostr))
    m = re.search(r"SELECT (.*?) FROM ", s_nostr)
    n_cols = len(m.group(1).split(",")) if m else 1
    w = re.search(r" WHERE (.*?)( GROUP BY | ORDER BY | LIMIT |$)", s_nostr)
    n_conds = 1 + len(re.findall(r" AND | OR ", w.group(1))) if w else 0
    g = re.search(r" GROUP BY (.*?)( HAVING | ORDER BY | LIMIT |$)", s_nostr)
    n_group = len(g.group(1).split(",")) if g else 0
    others = (aggs > 1) + (n_cols > 1) + (n_conds > 1) + (n_group > 1)
    if comp1 <= 1 and others == 0 and comp2 == 0:
        return "easy"
    if (others <= 2 and comp1 <= 1 and comp2 == 0) or (comp1 <= 2 and others < 2 and comp2 == 0):
        return "medium"
    if (
        (others > 2 and comp1 <= 2 and comp2 == 0)
        or (2 < comp1 <= 3 and others <= 2 and comp2 == 0)
        or (comp1 <= 1 and others == 0 and comp2 <= 1)
    ):
        return "hard"
    return "extra"


# ---------------------------------------------------------------- helpers


def ex_block(results: dict, ids=None) -> dict:
    ids = list(results) if ids is None else [i for i in ids if i in results]
    k = sum(results[i]["correct"] for i in ids)
    lo, hi = wilson(k, len(ids))
    return {"n": len(ids), "correct": k, "ex": round(100 * k / len(ids), 2) if ids else None,
            "ci95": [lo, hi]}  # fmt: skip


def paired(a: dict, b: dict) -> dict:
    ids = [i for i in a if i in b]
    only_a = sum(a[i]["correct"] and not b[i]["correct"] for i in ids)
    only_b = sum(b[i]["correct"] and not a[i]["correct"] for i in ids)
    return {"n": len(ids), "only_a": only_a, "only_b": only_b, "p": mcnemar(only_a, only_b),
            "delta_ex": round(100 * (only_a - only_b) / len(ids), 2)}  # fmt: skip


def error_kind(err: str | None) -> str:
    if not err:
        return "ok"
    if err == "timeout":
        return "timeout"
    e = err.split(": ", 1)[-1]
    for k in ("no such column", "no such table", "ambiguous column", "no such function",
              "syntax error", "misuse of aggregate", "incomplete input"):  # fmt: skip
        if k in e:
            return k
    return "other"


def cost(run: dict) -> dict:
    calls = [c for p in run["preds"].values() for c in p.get("calls", [])]
    n = len(run["preds"]) or 1
    inv = run["config"]["invocations"][-1]
    return {
        "calls_per_example": round(len(calls) / n, 3),
        "prompt_tokens_per_example": round(sum(c["prompt_tokens"] or 0 for c in calls) / n, 1),
        "completion_tokens_per_example": round(
            sum(c["completion_tokens"] or 0 for c in calls) / n, 1
        ),
        "llm_seconds_per_example": round(sum(c["seconds"] for c in calls) / n, 2),
        "truncated_replies": sum(c.get("finish_reason") == "length" for c in calls),
        "generate_seconds": inv.get("generate_seconds"),
        "evaluate_seconds": inv.get("evaluate_seconds"),
        "git_commit": inv.get("git_commit"),
        "served_model": inv.get("served_model"),
        "revision": inv.get("revision"),
    }


def unscorable_ids(ds: str, split: str) -> set[str]:
    path = ROOT / "outputs" / "gold_check" / f"{ds}_{split}.jsonl"
    if not path.exists():
        return set()
    return {r["id"] for r in read_jsonl(path) if r.get("unscorable")}


# ---------------------------------------------------------------- main


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--models", nargs="+", default=["qwen2.5-coder-7b", "gemma-4-e4b"])
    args = ap.parse_args()

    report = {"main": [], "paired": [], "breakdowns": {}, "feedback": [], "errors": [],
              "noisy_gold": []}  # fmt: skip
    runs = {}
    for ds, split in SETS:
        examples = {e.id: e for e in load_examples(ds, split)}
        hard = {i: hardness(e.gold_sql) for i, e in examples.items()}
        noisy = unscorable_ids(ds, split)
        for lang in LANGS:
            for model in args.models:
                for method in METHODS:
                    run = load_run(ds, split, lang, model, method)
                    if run is None:
                        continue
                    runs[(ds, split, lang, model, method)] = run
                    res = run["results"]
                    m = run["metrics"]
                    key = {"dataset": ds, "split": split, "lang": lang, "model": model,
                           "method": method}  # fmt: skip
                    report["main"].append(key | ex_block(res) | {
                        "executable": m["executable"], "pred_timeouts": m["timeouts"],
                        "gold_errors": m["gold_errors"],
                        "missing_predictions": m.get("missing_predictions", 0),
                    } | cost(run))  # fmt: skip

                    # breakdowns
                    groups = defaultdict(lambda: defaultdict(list))
                    for i, e in examples.items():
                        for name in ("difficulty", "sql_class"):
                            if name in e.meta:
                                groups[name][e.meta[name]].append(i)
                        groups["hardness_approx"][hard[i]].append(i)
                        groups["db"][e.db_id].append(i)
                    report["breakdowns"]["|".join(key.values())] = {
                        name: {g: ex_block(res, ids) for g, ids in sorted(gs.items())}
                        for name, gs in groups.items()
                    }

                    # errors of the first attempt vs the submitted query
                    first = Counter()
                    for p in run["preds"].values():
                        tr = p.get("trace")
                        first[error_kind(tr[0]["error"]) if tr else error_kind(None)] += 0
                        if tr:
                            first[error_kind(tr[0]["error"]) if tr[0]["status"] in (
                                "error", "timeout") else tr[0]["status"]] += 1  # fmt: skip
                    final = Counter(error_kind(r["pred_error"]) for r in res.values())
                    report["errors"].append(key | {"submitted": dict(final),
                                                   "first_attempt": dict(+first)})  # fmt: skip

                    # noisy gold
                    if noisy:
                        clean = [i for i in res if i not in noisy]
                        report["noisy_gold"].append(key | {
                            "unscorable": len(noisy & set(res)),
                            "ex_all": ex_block(res)["ex"],
                            "ex_without_unscorable": ex_block(res, clean)["ex"],
                        })  # fmt: skip

                    # feedback analysis
                    a = run["analysis"]
                    if method == "feedback" and a:
                        report["feedback"].append(key | {
                            "grid": [g for g in a["grid"] if g["rounds"] in (0, 1, 2)],
                            "oracle_ex": a.get("oracle_ex"),
                            "transitions": a.get("transitions_by_first_status"),
                            "first_attempt_empty": a.get("first_attempt_empty"),
                            "stop_reasons": a.get("stop_reasons"),
                            "fallback_used": a.get("fallback_used"),
                            "schema_hint_steps": sum(
                                bool(s.get("schema_hints")) for p in run["preds"].values()
                                for s in p.get("trace", [])
                            ),
                            "value_hint_steps": sum(
                                bool(s.get("hints")) for p in run["preds"].values()
                                for s in p.get("trace", [])
                            ),
                        })  # fmt: skip

    # paired comparisons
    for ds, split in SETS:
        for lang in LANGS:
            for model in args.models:
                z, f = (
                    runs.get((ds, split, lang, model, "zero_shot")),
                    runs.get((ds, split, lang, model, "feedback")),
                )
                if z and f:
                    report["paired"].append({"what": "feedback vs zero_shot", "dataset": ds,
                        "split": split, "lang": lang, "model": model}
                        | paired(f["results"], z["results"]))  # fmt: skip
            if len(args.models) == 2:
                for method in METHODS:
                    a = runs.get((ds, split, lang, args.models[0], method))
                    b = runs.get((ds, split, lang, args.models[1], method))
                    if a and b:
                        report["paired"].append({"what": f"{args.models[0]} vs {args.models[1]}",
                            "dataset": ds, "split": split, "lang": lang, "method": method}
                            | paired(a["results"], b["results"]))  # fmt: skip
        for model in args.models:
            for method in METHODS:
                v, e = (
                    runs.get((ds, split, "vi", model, method)),
                    runs.get((ds, split, "en", model, method)),
                )
                if v and e:
                    report["paired"].append({"what": "en vs vi", "dataset": ds, "split": split,
                        "model": model, "method": method}
                        | paired(e["results"], v["results"]))  # fmt: skip

    out = ROOT / "outputs" / "final" / "report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    print("MAIN")
    for r in report["main"]:
        print(f"  {r['dataset']:8s} {r['split']:4s} {r['lang']} {r['model']:17s} {r['method']:9s} "
              f"EX={r['ex']:6.2f} [{r['ci95'][0]:.1f},{r['ci95'][1]:.1f}] exec={r['executable']:6.2f} "  # noqa: E501
              f"calls={r['calls_per_example']} tok_in={r['prompt_tokens_per_example']} "
              f"tok_out={r['completion_tokens_per_example']} trunc={r['truncated_replies']}")  # fmt: skip  # noqa: E501
    print("PAIRED")
    for r in report["paired"]:
        tail = r.get("method") or r.get("model")
        print(f"  {r['what']:36s} {r['dataset']:8s} {r['split']:4s} {r.get('lang', ''):2s} {tail:17s} "  # noqa: E501
              f"{r['only_a']:4d}/{r['only_b']:4d} dEX={r['delta_ex']:+.2f} p={r['p']}")  # fmt: skip
    print("NOISY GOLD")
    for r in report["noisy_gold"]:
        print(
            f"  {r['dataset']} {r['split']} {r['lang']} {r['model']:17s} {r['method']:9s} "
            f"unscorable={r['unscorable']} EX {r['ex_all']} -> {r['ex_without_unscorable']}"
        )
    print(f"-> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
