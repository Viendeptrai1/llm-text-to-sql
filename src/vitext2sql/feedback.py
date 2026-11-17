"""Execution feedback: turn what happened when a query ran into a message for the model.

Everything here is deterministic and needs no model, so it can be unit-tested and
described exactly in the report. The repair loop that uses it is
`methods.exec_feedback`.

The design has four knobs (FeedbackConfig), each one an ablation axis:

    trigger      when the model gets feedback     error < empty < always
    value_hints  on an empty result, look up what the filtered columns really store
    show_rows    how many result rows the model is shown (0 = none)
    max_rounds   how many repair attempts are allowed

Nothing in this module may look at gold SQL: the only inputs are the database
and the model's own query.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from .executor import ExecResult, execute

TRIGGERS = ("error", "empty", "always")

# Outcome of one execution, from the feedback point of view.
ERROR, TIMEOUT, EMPTY, NULL, OK = "error", "timeout", "empty", "null", "ok"

PROBE_TIMEOUT = 5.0  # seconds per value lookup; hints are best-effort
MAX_LITERALS = 5  # literals checked per query
MAX_SUGGESTIONS = 5  # stored values listed per literal


@dataclass(frozen=True)
class FeedbackConfig:
    trigger: str = "empty"
    value_hints: bool = True
    show_rows: int = 0
    max_rounds: int = 2

    def __post_init__(self):
        if self.trigger not in TRIGGERS:
            raise ValueError(f"trigger must be one of {TRIGGERS}, got {self.trigger!r}")
        if self.trigger == "always" and self.show_rows < 1:
            raise ValueError("trigger='always' asks the model to check the result: set show_rows")
        if self.max_rounds < 0 or self.show_rows < 0:
            raise ValueError("max_rounds and show_rows must be >= 0")

    @classmethod
    def from_cfg(cls, cfg) -> FeedbackConfig:
        """Build from the run's argparse namespace (missing attributes keep the defaults)."""
        d = cls()
        return cls(
            trigger=getattr(cfg, "fb_trigger", d.trigger),
            value_hints=getattr(cfg, "fb_value_hints", d.value_hints),
            show_rows=getattr(cfg, "fb_rows", d.show_rows),
            max_rounds=getattr(cfg, "fb_rounds", d.max_rounds),
        )

    def slug(self) -> str:
        """Short name of this variant, used as the default output-folder tag."""
        hints = "hints" if self.value_hints else "nohints"
        return f"{self.trigger}-{hints}-rows{self.show_rows}-r{self.max_rounds}"


def diagnose(res: ExecResult) -> str:
    if res.timed_out:
        return TIMEOUT
    if not res.ok:
        return ERROR
    if not res.rows:
        return EMPTY
    if all(v is None for row in res.rows for v in row):
        return NULL
    return OK


def should_trigger(status: str, trigger: str) -> bool:
    """The trigger levels are nested: each one also fires on everything before it."""
    if status in (ERROR, TIMEOUT):
        return True
    if status in (EMPTY, NULL):
        return trigger in ("empty", "always")
    return trigger == "always"


# --------------------------------------------------------------------------
# Value hints
#
# When a query returns nothing, the usual cause on real databases is a string
# literal that does not match how the value is stored ('human' vs 'Human',
# 'Female' vs 'F'). We find `column = 'literal'` comparisons in the model's
# query with regexes (good enough for hints; no SQL parser dependency), check
# the literal against the column, and report near matches.
# --------------------------------------------------------------------------

_IDENT = r'(?:`[^`]+`|"[^"]+"|\[[^\]]+\]|\w+)'
_TABLE_REF = re.compile(rf"\b(?:FROM|JOIN)\s+({_IDENT})(?:\s+(?:AS\s+)?({_IDENT}))?", re.I)
_COMPARISON = re.compile(
    rf"(?:({_IDENT})\s*\.\s*)?({_IDENT})\s*(?:==?|!=|<>|\bLIKE\b|\bIN\s*\()\s*'((?:[^']|'')*)'",
    re.I,
)
_NOT_AN_ALIAS = {
    "where", "on", "join", "inner", "left", "right", "full", "cross", "outer", "natural",
    "group", "order", "limit", "having", "union", "intersect", "except", "using", "as",
}  # fmt: skip


def _unquote(ident: str) -> str:
    return ident[1:-1] if ident[0] in '`"[' else ident


def _q(ident: str) -> str:
    return '"' + ident.replace('"', '""') + '"'


def _lit(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


@cache
def _text_columns(db_path: Path) -> dict[str, tuple[str, dict[str, str]]]:
    """lower(table) -> (table, {lower(column): column}) for every table in the database."""
    out = {}
    tables = execute(
        db_path, "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    )
    for (table,) in tables.rows or []:
        info = execute(db_path, f"PRAGMA table_info({_q(table)})")
        out[table.lower()] = (table, {row[1].lower(): row[1] for row in info.rows or []})
    return out


def _candidate_columns(db_path: Path, sql: str, qualifier: str | None, column: str):
    """(table, column) pairs the comparison may refer to, most specific first."""
    schema = _text_columns(db_path)
    aliases, referenced = {}, []
    for table, alias in _TABLE_REF.findall(sql):
        name = _unquote(table).lower()
        if name not in schema:
            continue
        referenced.append(name)
        if alias and _unquote(alias).lower() not in _NOT_AN_ALIAS:
            aliases[_unquote(alias).lower()] = name

    col = column.lower()
    if qualifier:
        q = qualifier.lower()
        names = [aliases.get(q, q)]
    else:
        names = referenced or list(schema)
    return [(schema[n][0], schema[n][1][col]) for n in names if n in schema and col in schema[n][1]]


def _similar_values(db_path: Path, table: str, column: str, literal: str) -> list[str] | None:
    """None if the literal is stored as is; otherwise near matches (possibly empty)."""
    t, c, v = _q(table), _q(column), _lit(literal)

    def probe(where: str, limit: int = MAX_SUGGESTIONS) -> list[str]:
        res = execute(
            db_path,
            f"SELECT DISTINCT {c} FROM {t} WHERE {where} LIMIT {limit}",
            timeout=PROBE_TIMEOUT,
        )
        return [row[0] for row in res.rows or [] if isinstance(row[0], str)]

    if execute(db_path, f"SELECT 1 FROM {t} WHERE {c} = {v} LIMIT 1", timeout=PROBE_TIMEOUT).rows:
        return None
    found = probe(f"TRIM({c}) = {v} COLLATE NOCASE")  # case or padding differs
    if not found:
        found = probe(f"{c} LIKE {_lit('%' + literal + '%')}")  # literal is a substring
    if not found:  # typos, abbreviations: compare against a sample of the column
        sample = probe(f"typeof({c}) = 'text'", limit=1000)
        by_lower = {s.lower(): s for s in sample}
        close = difflib.get_close_matches(literal.lower(), list(by_lower), MAX_SUGGESTIONS, 0.6)
        found = [by_lower[s] for s in close] or sample[:MAX_SUGGESTIONS]
    return found


def value_hints(db_path: Path, sql: str) -> list[str]:
    """One line per string literal in `sql` that the compared column does not contain."""
    hints, seen = [], set()
    for qualifier, column, literal in _COMPARISON.findall(sql):
        literal = literal.replace("''", "'")
        key = (qualifier.lower(), column.lower(), literal)
        if key in seen or not literal or "%" in literal or "_" in literal:
            continue  # wildcards: a LIKE pattern, not a stored value
        seen.add(key)
        if len(seen) > MAX_LITERALS:
            break
        candidates = _candidate_columns(
            db_path, sql, _unquote(qualifier) if qualifier else None, _unquote(column)
        )
        results = [(t, c, _similar_values(db_path, t, c, literal)) for t, c in candidates]
        if not results or any(similar is None for _, _, similar in results):
            continue  # unknown column, or the literal exists somewhere it may refer to
        for table, col, similar in results:
            line = f"- {table}.{col} has no value {_lit(literal)}."
            if similar:
                line += " Stored values include: " + ", ".join(_lit(s) for s in similar) + "."
            elif not execute(db_path, f"SELECT 1 FROM {_q(table)} LIMIT 1", PROBE_TIMEOUT).rows:
                # Some databases ship tables without data; an empty result is then expected.
                line = f"- Table {table} has no rows at all, so no filter on it can match."
            hints.append(line)
    return hints


# --------------------------------------------------------------------------
# Feedback message
# --------------------------------------------------------------------------


def _cell(value) -> str:
    text = "NULL" if value is None else str(value)
    return text if len(text) <= 60 else text[:57] + "..."


def result_preview(res: ExecResult, show_rows: int) -> str:
    rows = res.rows[:show_rows]
    lines = [" | ".join(res.columns)] + [" | ".join(_cell(v) for v in row) for row in rows]
    more = len(res.rows) > show_rows or res.truncated
    header = f"First {len(rows)} rows:" if more else f"All {len(rows)} rows:"
    return header + "\n" + "\n".join(lines)


_REPLY_FORMAT = "Return only the SQL query inside a ```sql code block."


def build_feedback(
    res: ExecResult, cfg: FeedbackConfig, hints: list[str] | None = None, timeout: float = 30.0
) -> str:
    """The user message sent back to the model after its query was executed."""
    status = diagnose(res)
    parts = []
    if status == ERROR:
        parts.append(f"I executed your query on the database and it failed:\n{res.error}")
    elif status == TIMEOUT:
        parts.append(
            f"I executed your query on the database and it did not finish within "
            f"{timeout:g} seconds. Write a more efficient query."
        )
    elif status == EMPTY:
        parts.append("I executed your query on the database. It ran but returned 0 rows.")
    elif status == NULL:
        parts.append("I executed your query on the database. It ran but returned only NULL.")
    else:
        parts.append("I executed your query on the database.")

    # Only for OK: messages for the failing outcomes must not depend on show_rows, so
    # that an `always` run contains the exact trajectory of the `error`/`empty` variants.
    if status == OK and cfg.show_rows > 0:
        parts.append(result_preview(res, cfg.show_rows))
    if hints:
        parts.append(
            "Literals in your query that do not match the stored values:\n" + "\n".join(hints)
        )

    if status in (ERROR, TIMEOUT):
        parts.append(f"Fix the query so that it answers the question. {_REPLY_FORMAT}")
    elif status in (EMPTY, NULL):
        parts.append(
            "Check the filter values and the joins, and fix the query so that it answers the "
            "question. If you are sure this result is the correct answer, return the same "
            f"query unchanged. {_REPLY_FORMAT}"
        )
    else:
        parts.append(
            "Check whether this result answers the question: the right columns, in the right "
            "order, from the right rows. If it does, return the same query unchanged. "
            f"If it does not, return a corrected query. {_REPLY_FORMAT}"
        )
    return "\n\n".join(parts)


def pick_final(trace: list[dict], answer: int | None = None) -> int:
    """Index of the attempt to submit.

    `answer` is the attempt the model ended on: the last one, unless it went back
    to an earlier query. It is submitted unless it fails to run while another
    attempt did run (a repair must not leave us worse off than before it).
    """
    answer = len(trace) - 1 if answer is None else answer
    if trace[answer]["status"] in (ERROR, TIMEOUT):
        for i in range(len(trace) - 1, -1, -1):
            if trace[i]["status"] not in (ERROR, TIMEOUT):
                return i
    return answer
