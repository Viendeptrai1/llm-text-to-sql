"""Text-to-SQL methods.

A method is a function

    method(example, llm, cfg) -> {"sql": str, ...extra fields to log}

where cfg is the run's argparse namespace. Register it in METHODS and it becomes
available as `--method <name>`. Feedback-based methods should call
vitext2sql.executor.execute() on example.db_path, never on gold SQL.
"""

from __future__ import annotations

from ..data import Example
from ..llm import LLM
from ..prompts import extract_sql, zero_shot_messages


def zero_shot(ex: Example, llm: LLM, cfg) -> dict:
    """Baseline: one LLM call, no examples, no execution feedback."""
    raw = llm.chat(zero_shot_messages(ex, cfg.sample_rows))
    return {"sql": extract_sql(raw), "raw": raw, "llm_calls": 1}


def gold(ex: Example, llm: LLM | None, cfg) -> dict:
    """Oracle that returns the gold SQL. Sanity check for the pipeline, needs no model."""
    return {"sql": ex.gold_sql, "llm_calls": 0}


METHODS = {"zero_shot": zero_shot, "gold": gold}
NO_LLM = {"gold"}
