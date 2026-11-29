"""Text-to-SQL methods.

A method is a function

    method(example, llm, cfg) -> {"sql": str, ...extra fields to log}

where cfg is the run's argparse namespace. Register it in METHODS and it becomes
available as `--method <name>`. Feedback-based methods should call
vitext2sql.executor.execute() on example.db_path, never on gold SQL.
"""

from __future__ import annotations

import hashlib
import json

from ..data import Example
from ..executor import ExecResult, execute, result_hash
from ..feedback import (
    EMPTY,
    ERROR,
    NULL,
    OK,
    FeedbackConfig,
    build_feedback,
    diagnose,
    diagnosis,
    pick_final,
    schema_hints,
    should_trigger,
    suspect_check,
    value_hints,
)
from ..fewshot import shots_for
from ..llm import LLM
from ..prompts import extract_sql, few_shot_messages, zero_shot_messages


def zero_shot(ex: Example, llm: LLM, cfg) -> dict:
    """Baseline: one LLM call, no examples, no execution feedback."""
    messages = zero_shot_messages(
        ex, cfg.sample_rows, descriptions=getattr(cfg, "descriptions", None)
    )
    reply = llm.complete(messages)
    return {"sql": extract_sql(reply.text), "llm_calls": 1, "calls": [reply.log()]}


def few_shot(ex: Example, llm: LLM, cfg) -> dict:
    """One LLM call with solved examples from the `fit` pool (--shots, --shot-select)."""
    shots = shots_for(ex, cfg)
    messages = few_shot_messages(
        ex, shots, cfg.sample_rows, descriptions=getattr(cfg, "descriptions", None)
    )
    reply = llm.complete(messages)
    return {
        "sql": extract_sql(reply.text),
        "llm_calls": 1,
        "shot_ids": [s.id for s in shots],
        "prompt_sha": _prompt_sha(messages),
        "calls": [reply.log()],
    }


def gold(ex: Example, llm: LLM | None, cfg) -> dict:
    """Oracle that returns the gold SQL. Sanity check for the pipeline, needs no model."""
    return {"sql": ex.gold_sql, "llm_calls": 0}


def _prompt_sha(messages: list[dict]) -> str:
    text = json.dumps(messages, ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def exec_feedback(ex: Example, llm: LLM, cfg, *, run_query=execute) -> dict:
    """Zero-shot, then repair rounds driven by executing the model's own SQL.

    Each round: run the current query, decide from the outcome whether the model
    should see feedback (FeedbackConfig.trigger), send it, take the new query.
    Stops when the outcome needs no feedback ("accepted"), the model returns the
    same query ("unchanged") or one it already tried ("repeated"), or the rounds
    run out ("max_rounds").

    Everything is logged raw so that no statistic needs a second model run:
      trace  one entry per attempted query: what it was, what happened when it
             ran (status, error, row count, result fingerprint, time), and the
             hints and feedback sent in response
      calls  one entry per model call: reply text, token counts, finish reason,
             latency. calls[i] produced trace[i]; a final call whose reply
             repeated the previous query has no trace entry.
    `vits-analyze` scores every attempt and derives the smaller variants (fewer
    rounds, weaker trigger) from one run.

    `run_query` lets an interactive caller bound and retain the displayed rows.

    The control variants (FeedbackConfig.content "signal" / "none") run the same
    loop with a message that hides the execution detail; with content "none" and
    trigger "always" (self-review) queries are still executed, but only to log
    their status for the analysis: nothing the model sees or what gets submitted
    depends on it.
    """
    fb = FeedbackConfig.from_cfg(cfg)
    shots = shots_for(ex, cfg)  # none unless --shots: then the first attempt is few-shot
    messages = few_shot_messages(
        ex, shots, cfg.sample_rows, descriptions=getattr(cfg, "descriptions", None)
    )
    prompt_sha = _prompt_sha(messages)
    reply = llm.complete(messages)
    sql = extract_sql(reply.text)
    calls, trace, stop = [reply.log()], [], "max_rounds"
    answer = None  # attempt the model ended on; None = the last one

    for rnd in range(fb.max_rounds + 1):
        if sql:
            res = run_query(ex.db_path, sql, cfg.timeout)
        else:
            res = ExecResult(ok=False, error="No SQL query found in your reply.")
        status = diagnose(res)
        step = {
            "sql": sql,
            "status": status,
            "error": res.error,
            "n_rows": len(res.rows) if res.ok else None,
            "columns": res.columns,
            "result_hash": result_hash(res.rows),
            "exec_seconds": round(res.elapsed, 3),
        }
        trace.append(step)
        # Version 3: a result that ran may still be flagged by a suspect check.
        suspect = (
            suspect_check(ex.db_path, sql, res, fb.suspect) if fb.suspect and status == OK else None
        )
        if suspect:
            step["suspect"] = suspect.code

        if not should_trigger(status, fb.trigger) and not suspect:
            stop = "accepted"
            break
        if rnd == fb.max_rounds:
            break

        use_hints = fb.uses_hints and fb.value_hints and status in (EMPTY, NULL)
        step["hints"] = value_hints(ex.db_path, sql) if use_hints else []
        use_schema = fb.uses_hints and fb.schema_hints and status == ERROR
        step["schema_hints"] = schema_hints(ex.db_path, sql, res.error) if use_schema else []
        evidence = suspect.lines if suspect else []
        if fb.diagnostics and fb.uses_hints and not suspect:
            found = diagnosis(ex.db_path, sql, res, status)
            if found:
                step["diagnosis"] = found.code
                evidence = found.lines
        step["evidence"] = evidence
        step["feedback"] = build_feedback(
            res,
            fb,
            step["hints"],
            cfg.timeout,
            schema=step["schema_hints"],
            evidence=evidence,
            suspect=bool(suspect),
        )
        messages += [
            {"role": "assistant", "content": reply.text},
            {"role": "user", "content": step["feedback"]},
        ]
        reply = llm.complete(messages)
        calls.append(reply.log())
        new_sql = extract_sql(reply.text)
        tried = [s["sql"] for s in trace]
        if new_sql in tried:
            # Same query again = the model confirms it. An older one = it is going
            # in circles; more rounds would only replay the same exchange.
            stop = "unchanged" if new_sql == sql else "repeated"
            answer = tried.index(new_sql)
            break
        sql = new_sql

    chosen = pick_final(trace, answer, fb.fallback)
    return {
        "sql": trace[chosen]["sql"],
        "sql_initial": trace[0]["sql"],
        "llm_calls": len(calls),
        "stop": stop,
        "chosen_attempt": chosen,
        "answer_attempt": len(trace) - 1 if answer is None else answer,
        "prompt_sha": prompt_sha,
        "shot_ids": [s.id for s in shots],
        "trace": trace,
        "calls": calls,
    }


METHODS = {
    "zero_shot": zero_shot,
    "few_shot": few_shot,
    "exec_feedback": exec_feedback,
    "gold": gold,
}
NO_LLM = {"gold"}
