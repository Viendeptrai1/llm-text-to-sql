"""Everything there is to know about an exec_feedback run, from its predictions.jsonl.

    uv run vits-analyze outputs/<...>/exec_feedback-<variant>/predictions.jsonl

Scores every attempted query (not only the submitted one), then reports:

  * the ablation grid: EX, fixed / broken counts and cost for every weaker
    trigger and every smaller number of rounds, derived from this one run
  * where feedback helps: first-attempt outcome x final correctness
  * loop behaviour, value-hint coverage, token and time cost
  * the oracle bound (some attempt was correct) and significance of the gain

No model is called. Writes attempts.jsonl and analysis.json next to the input.

Deriving a weaker variant is exact as long as decoding is deterministic: the
trigger levels are nested and feedback messages for failing outcomes do not
depend on the other settings, so the weaker variant follows the same
trajectory and simply stops earlier. Confirm with one real run before relying on it.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal

from tqdm import tqdm

from .data import Example, select_examples
from .evaluate import read_jsonl
from .evaluation import TIMEOUT, parse_timeout, score
from .feedback import EMPTY, NULL, TRIGGERS, allows_fallback, pick_final, should_trigger


def derive(pred: dict, trigger: str, rounds: int, content: str = "full") -> dict:
    """What the run would have submitted with a weaker trigger and/or fewer rounds.

    `content` is the run's FeedbackConfig.content; it decides whether the derived
    variant may pick the submitted attempt by whether it runs (self-review on every
    example may not, the same messages sent only to failing queries may).
    """
    fallback = allows_fallback(trigger, content)
    trace, last = pred["trace"], len(pred["trace"]) - 1
    for i, step in enumerate(trace):
        if not should_trigger(step["status"], trigger):
            stop = "accepted"
            break
        if i == rounds:
            stop = "max_rounds"
            break
        if i == last:  # the real run ended here too, for its own reason
            stop = pred["stop"]
            break
    # A reply that repeated a query cost a call but produced no new attempt.
    if stop in ("unchanged", "repeated"):
        return {
            "chosen": pick_final(trace, pred.get("answer_attempt"), fallback),
            "stop": stop,
            "n_calls": i + 2,
        }
    return {"chosen": pick_final(trace[: i + 1], None, fallback), "stop": stop, "n_calls": i + 1}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% confidence interval of a proportion, in percent."""
    if n == 0:
        return 0.0, 0.0
    p, d = k / n, 1 + z * z / n
    mid, half = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return round(100 * (mid - half) / d, 2), round(100 * (mid + half) / d, 2)


def mcnemar(fixed: int, broken: int) -> float:
    """Exact two-sided McNemar p-value: could fixed vs broken be a coin flip?"""
    n = fixed + broken
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(min(fixed, broken) + 1)) / 2**n
    return round(min(1.0, 2 * tail), 4)


def _tokens(calls: list[dict]) -> tuple[int, int]:
    return (
        sum(c.get("prompt_tokens") or 0 for c in calls),
        sum(c.get("completion_tokens") or 0 for c in calls),
    )


def variant_row(
    examples: list[Example],
    preds: dict,
    correct: dict,
    trigger: str,
    rounds: int,
    content: str = "full",
):
    """One line of the ablation grid. Examples without a prediction count as wrong."""
    n = len(examples)
    ex_final = ex_initial = fixed = broken = calls = p_tok = c_tok = seconds = 0
    for ex in examples:
        pred = preds.get(ex.id)
        if pred is None:
            continue
        d = derive(pred, trigger, rounds, content)
        before, after = correct[ex.id][0], correct[ex.id][d["chosen"]]
        ex_initial += before
        ex_final += after
        fixed += after and not before
        broken += before and not after
        used = pred["calls"][: d["n_calls"]]
        calls += len(used)
        p, c = _tokens(used)
        p_tok, c_tok = p_tok + p, c_tok + c
        seconds += sum(call.get("seconds") or 0 for call in used)
    net = fixed - broken
    return {
        "trigger": trigger,
        "rounds": rounds,
        "ex": round(100 * ex_final / n, 2),
        "ex_ci95": wilson(ex_final, n),
        "ex_initial": round(100 * ex_initial / n, 2),
        "fixed": fixed,
        "broken": broken,
        "p_value": mcnemar(fixed, broken),
        "calls_per_example": round(calls / n, 3),
        "prompt_tokens_per_example": round(p_tok / n, 1),
        "completion_tokens_per_example": round(c_tok / n, 1),
        "llm_seconds_per_example": round(seconds / n, 2),
        "tokens_per_net_fix": round((p_tok + c_tok) / net) if net > 0 else None,
    }


def analyze(
    pred_path: Path, timeout: float | None | Literal["run"] = "run", workers: int = 8
) -> dict:
    """Score attempts with the run's SQL policy unless explicitly overridden.

    timeout_rate is the fraction of scored attempts whose prediction timed out,
    or None (not applicable) when SQL deadlines are disabled.
    """
    run = json.loads((pred_path.parent / "run_config.json").read_text(encoding="utf-8"))
    timeout = parse_timeout(
        run.get("sql_timeout_s", run.get("timeout", TIMEOUT)) if timeout == "run" else timeout
    )
    if run["method"] != "exec_feedback":
        raise SystemExit("vits-analyze needs an exec_feedback run (it reads the attempt trace)")
    examples = select_examples(run)
    by_id = {ex.id: ex for ex in examples}
    preds = {p["id"]: p for p in read_jsonl(pred_path) if p["id"] in by_id}

    # Score every attempt of every example.
    jobs = [(i, k, s["sql"]) for i, p in preds.items() for k, s in enumerate(p["trace"])]
    with ThreadPoolExecutor(workers) as pool:
        scored = list(
            tqdm(
                pool.map(lambda j: score(by_id[j[0]], j[2], timeout), jobs),
                total=len(jobs),
                desc="score attempts",
            )
        )
    correct = defaultdict(dict)
    with open(pred_path.parent / "attempts.jsonl", "w", encoding="utf-8") as f:
        for (ex_id, k, _), result in zip(jobs, scored, strict=True):
            correct[ex_id][k] = result["correct"]
            step = preds[ex_id]["trace"][k]
            row = {"id": ex_id, "attempt": k, "status": step["status"], **result}
            f.write(json.dumps(row) + "\n")

    n = len(examples)
    content = run.get("fb_content", "full")  # runs from before the control variants
    levels = TRIGGERS[: TRIGGERS.index(run["fb_trigger"]) + 1]
    grid = [
        variant_row(examples, preds, correct, t, r, content)
        for t in levels
        for r in range(run["fb_rounds"] + 1)
    ]

    # The run as configured: where did feedback help, and how did the loop behave?
    transitions = defaultdict(Counter)  # first status -> wrong>right, right>wrong, ...
    hint = {True: Counter(), False: Counter()}  # empty first attempt, with / without a hint
    by_meta = defaultdict(lambda: defaultdict(Counter))
    stops, fallbacks, truncated, oracle, changed_same_result = Counter(), 0, 0, 0, 0
    for ex_id, pred in preds.items():
        trace, ok = pred["trace"], correct[ex_id]
        before, after = ok[0], ok[pred["chosen_attempt"]]
        label = ("right" if before else "wrong") + ">" + ("right" if after else "wrong")
        transitions[trace[0]["status"]][label] += 1
        stops[pred["stop"]] += 1
        fallbacks += pred["chosen_attempt"] != len(trace) - 1
        truncated += any(c.get("finish_reason") == "length" for c in pred["calls"])
        oracle += any(ok.values())
        changed_same_result += any(
            a["result_hash"] and a["result_hash"] == b["result_hash"]
            for a, b in zip(trace, trace[1:], strict=False)
        )
        if trace[0]["status"] in (EMPTY, NULL) and "hints" in trace[0]:
            hint[bool(trace[0]["hints"])]["final_right" if after else "final_wrong"] += 1
        for key, value in by_id[ex_id].meta.items():
            if value:
                by_meta[key][value]["n"] += 1
                by_meta[key][value]["initial"] += before
                by_meta[key][value]["final"] += after

    out = {
        "n": n,
        "sql_timeout_s": timeout,
        "timeout_rate": (
            None if timeout is None else
            sum(s["pred_error"] == "timeout" for s in scored) / len(scored) if scored else 0.0
        ),
        "missing_predictions": n - len(preds),
        "run": {k: run[k] for k in ("fb_trigger", "fb_value_hints", "fb_rows", "fb_rounds")}
        | {"fb_content": content},
        "grid": grid,
        "oracle_ex": round(100 * oracle / n, 2),
        "transitions_by_first_status": {k: dict(v) for k, v in sorted(transitions.items())},
        "first_attempt_empty": {
            "with_hint": dict(hint[True]),
            "without_hint": dict(hint[False]),
        },
        "stop_reasons": dict(stops),
        "fallback_used": fallbacks,
        "replies_truncated": truncated,
        "repair_changed_sql_but_not_result": changed_same_result,
        "max_prompt_tokens": max(
            (c.get("prompt_tokens") or 0 for p in preds.values() for c in p["calls"]), default=0
        ),
        "by_metadata": {k: {g: dict(c) for g, c in sorted(v.items())} for k, v in by_meta.items()},
    }
    (pred_path.parent / "analysis.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return out


def print_report(a: dict) -> None:
    print(f"\nn = {a['n']}  missing predictions = {a['missing_predictions']}  run = {a['run']}")
    if "sql_timeout_s" in a:
        policy = "none (unlimited)" if a["sql_timeout_s"] is None else f"{a['sql_timeout_s']:g}s"
        print(f"SQL timeout: {policy}")
    if "timeout_rate" in a:
        rate = "N/A (disabled)" if a["timeout_rate"] is None else f"{a['timeout_rate']:.2%}"
        print(f"SQL timeout rate (attempts): {rate}")
    print("\nAblation grid (derived from this run; last row of the last trigger = the run itself)")
    head = f"{'trigger':<8}{'rounds':>6}{'EX%':>8}{'95% CI':>16}{'fixed':>7}{'broken':>7}"
    print(head + f"{'p':>8}{'calls':>7}{'tok in':>9}{'tok out':>8}{'sec':>7}")
    for g in a["grid"]:
        ci = f"[{g['ex_ci95'][0]:.1f}, {g['ex_ci95'][1]:.1f}]"
        print(
            f"{g['trigger']:<8}{g['rounds']:>6}{g['ex']:>8.2f}{ci:>16}{g['fixed']:>7}"
            f"{g['broken']:>7}{g['p_value']:>8.3f}{g['calls_per_example']:>7.2f}"
            f"{g['prompt_tokens_per_example']:>9.0f}{g['completion_tokens_per_example']:>8.0f}"
            f"{g['llm_seconds_per_example']:>7.1f}"
        )
    print(f"\nOracle (any attempt correct): {a['oracle_ex']:.2f}%")
    print("\nFirst-attempt outcome -> zero-shot>final correctness")
    for status, counts in a["transitions_by_first_status"].items():
        print(f"  {status:<8} " + "  ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    e = a["first_attempt_empty"]
    print(f"\nEmpty first attempt: with hint {e['with_hint']}  without hint {e['without_hint']}")
    print(
        f"Stop reasons: {a['stop_reasons']}  fallback used: {a['fallback_used']}  "
        f"truncated replies: {a['replies_truncated']}  "
        f"new SQL, same result: {a['repair_changed_sql_but_not_result']}  "
        f"largest prompt: {a['max_prompt_tokens']} tokens"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("predictions", type=Path)
    ap.add_argument(
        "--timeout", type=parse_timeout, default=argparse.SUPPRESS, metavar="SECONDS|none",
        help="positive seconds per SQL execution, or none; omitted: inherit run policy "
        "(30 seconds for historical runs without metadata)",
    )
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    print_report(analyze(args.predictions, getattr(args, "timeout", "run"), args.workers))


if __name__ == "__main__":
    main()
