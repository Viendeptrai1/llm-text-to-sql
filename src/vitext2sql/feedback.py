"""Execution feedback: turn what happened when a query ran into a message for the model.

Everything here is deterministic and needs no model, so it can be unit-tested and
described exactly in the report. The repair loop that uses it is
`methods.exec_feedback`.

The design has five knobs (FeedbackConfig), each one an ablation axis:

    trigger       when the model gets feedback     error < empty < always
    value_hints   on an empty result, look up what the filtered columns really store
    schema_hints  on an unknown/ambiguous column or table, say where it really is
    show_rows     how many result rows the model is shown (0 = none)
    max_rounds    how many repair attempts are allowed

Design version 3 adds two knobs (`diagnostics.py`):

    diagnostics   say why a query failed, timed out, returned nothing or only NULL
                  (which join or filter removes every row, the SQLite form of a
                  foreign function, a division by 0, ...)
    suspect       also send feedback on results that ran but look wrong (a single 0,
                  a Vietnamese string the column does not store, an integer division)

A further knob, `content`, exists for control experiments: how much of the
execution the model is told about. "full" is the method; "signal" says only that
something looks wrong (one bit, from execution); "none" is self-review: the model
is asked to check its query and learns nothing from execution. With trigger
"always", "none" uses execution for nothing at all.

Nothing in this module may look at gold SQL: the only inputs are the database
and the model's own query.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from .diagnostics import (
    SUSPECTS,
    diagnose_error,
    explain_empty,
    explain_null,
    explain_timeout,
    suspicions,
)
from .executor import ExecResult, execute

TRIGGERS = ("error", "empty", "always")
CONTENTS = ("full", "signal", "none")  # what the model learns from execution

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
    schema_hints: bool = True  # added in design version 2; off reproduces version 1.1
    content: str = "full"  # control experiments: "signal" or "none" (self-review)
    diagnostics: bool = False  # design version 3; off reproduces version 2
    suspect: tuple[str, ...] = ()  # version 3: suspect checks on results that ran

    def __post_init__(self):
        unknown = set(self.suspect) - set(SUSPECTS)
        if unknown:
            raise ValueError(f"suspect checks must be among {SUSPECTS}, got {sorted(unknown)}")
        if self.suspect and (self.trigger != "empty" or self.content != "full"):
            raise ValueError("suspect checks extend trigger='empty' of the full method")
        if self.trigger not in TRIGGERS:
            raise ValueError(f"trigger must be one of {TRIGGERS}, got {self.trigger!r}")
        if self.content not in CONTENTS:
            raise ValueError(f"content must be one of {CONTENTS}, got {self.content!r}")
        if self.max_rounds < 0 or self.show_rows < 0:
            raise ValueError("max_rounds and show_rows must be >= 0")
        if self.content == "full" and self.trigger == "always" and self.show_rows < 1:
            raise ValueError("trigger='always' asks the model to check the result: set show_rows")
        if self.content != "full" and self.show_rows:
            raise ValueError(f"content={self.content!r} shows no result rows: set show_rows to 0")
        if self.content == "signal" and self.trigger == "always":
            raise ValueError("content='signal' with trigger='always' would tell the model nothing")

    @property
    def uses_hints(self) -> bool:
        """Value and schema hints are execution detail: only the full method sends them."""
        return self.content == "full"

    @property
    def fallback(self) -> bool:
        return allows_fallback(self.trigger, self.content)

    @classmethod
    def from_cfg(cls, cfg) -> FeedbackConfig:
        """Build from the run's argparse namespace (missing attributes keep the defaults)."""
        d = cls()
        return cls(
            trigger=getattr(cfg, "fb_trigger", d.trigger),
            value_hints=getattr(cfg, "fb_value_hints", d.value_hints),
            show_rows=getattr(cfg, "fb_rows", d.show_rows),
            max_rounds=getattr(cfg, "fb_rounds", d.max_rounds),
            schema_hints=getattr(cfg, "fb_schema_hints", d.schema_hints),
            content=getattr(cfg, "fb_content", d.content),
            diagnostics=getattr(cfg, "fb_diagnostics", d.diagnostics),
            suspect=parse_suspect(getattr(cfg, "fb_suspect", d.suspect)),
        )

    def slug(self) -> str:
        """Short name of this variant, used as the default output-folder tag."""
        if self.content != "full":  # no hints, no rows: only trigger and rounds matter
            name = "review" if self.content == "none" else "signal"
            return f"{self.trigger}-{name}-r{self.max_rounds}"
        hints = "hints" if self.value_hints else "nohints"
        schema = "-schema" if self.schema_hints else ""  # version-1 names stay valid
        diag = "-diag" if self.diagnostics else ""  # version-2 names stay valid
        sus = ("-sus-" + "+".join(SUSPECT_SLUGS[c] for c in SUSPECTS if c in self.suspect)
               if self.suspect else "")  # fmt: skip
        return f"{self.trigger}-{hints}{schema}{diag}{sus}-rows{self.show_rows}-r{self.max_rounds}"


SUSPECT_SLUGS = {"zero_result": "zero", "vi_literal": "vi", "int_division": "intdiv"}


def parse_suspect(value) -> tuple[str, ...]:
    """'zero_result,vi_literal' (CLI) or a sequence -> tuple in SUSPECTS order."""
    items = [v.strip() for v in value.split(",")] if isinstance(value, str) else list(value)
    return tuple(c for c in SUSPECTS if c in items) + tuple(
        sorted(set(i for i in items if i) - set(SUSPECTS))
    )  # unknown names are kept so that __post_init__ rejects them


def diagnosis(db_path: Path, sql: str | None, res: ExecResult, status: str):
    """Version-3 explanation of a failing outcome (diagnostics.Diagnosis or None)."""
    if status == ERROR:
        return diagnose_error(db_path, sql, res.error or "")
    if status == TIMEOUT:
        return explain_timeout(db_path, sql)
    if status == EMPTY:
        return explain_empty(db_path, sql)
    if status == NULL:
        return explain_null(db_path, sql)
    return None


def suspect_check(db_path: Path, sql: str, res: ExecResult, checks: tuple[str, ...]):
    return suspicions(db_path, sql, res, checks, value_hints)


def diagnose(res: ExecResult) -> str:
    if res.timed_out:
        return TIMEOUT
    if not res.ok:
        return ERROR
    if not res.rows:
        return EMPTY
    if not res.truncated and all(v is None for row in res.rows for v in row):
        return NULL
    return OK


def allows_fallback(trigger: str, content: str) -> bool:
    """May the submitted attempt be chosen by whether it runs (pick_final)?

    Not for self-review on every example: that control must use execution for nothing.
    """
    return not (content == "none" and trigger == "always")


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
_KEYWORD = (
    r"(?:ON|JOIN|INNER|LEFT|RIGHT|FULL|CROSS|NATURAL|OUTER|WHERE|GROUP|ORDER|LIMIT|HAVING"
    r"|UNION|INTERSECT|EXCEPT|USING)\b"
)
# The alias group must not swallow the next keyword: in "FROM a JOIN b" it would
# read JOIN as a's alias and never see table b.
_TABLE_REF = re.compile(
    rf"\b(?:FROM|JOIN)\s+({_IDENT})(?:\s+(?:AS\s+)?(?!{_KEYWORD})({_IDENT}))?", re.I
)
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
# Schema hints
#
# The commonest error left after a repair round is "no such column": the model
# attaches a column to the wrong table (T2.stars when `stars` is in Vote) and,
# told only the SQLite message, guesses other names round after round. These
# hints say where the name really is, from the database alone.
# --------------------------------------------------------------------------

_NO_COLUMN = re.compile(r"no such column: (.+)$", re.I)
_NO_TABLE = re.compile(r"no such table: (.+)$", re.I)
_AMBIGUOUS = re.compile(r"ambiguous column name: (.+)$", re.I)
MAX_COLUMNS_LISTED = 30


def _aliases(db_path: Path, sql: str) -> dict[str, str]:
    """lower(alias or table name) -> lower(table) for the tables the query uses."""
    schema = _text_columns(db_path)
    out = {}
    for table, alias in _TABLE_REF.findall(sql):
        name = _unquote(table).lower()
        if name in schema:
            out[name] = name
            if alias and _unquote(alias).lower() not in _NOT_AN_ALIAS:
                out[_unquote(alias).lower()] = name
    return out


def _tables_with(schema: dict, column: str) -> list[str]:
    return [t for t, cols in schema.values() if column.lower() in cols]


def _close(word: str, options: list[str], n: int = 3) -> list[str]:
    by_lower = {o.lower(): o for o in options}
    return [by_lower[m] for m in difflib.get_close_matches(word.lower(), list(by_lower), n, 0.6)]


def _columns_of(schema: dict, table: str) -> str:
    cols = list(schema[table][1].values())
    more = f", ... ({len(cols)} columns)" if len(cols) > MAX_COLUMNS_LISTED else ""
    return ", ".join(cols[:MAX_COLUMNS_LISTED]) + more


def schema_hints(db_path: Path, sql: str, error: str | None) -> list[str]:
    """Lines explaining an unknown or ambiguous column/table named in `error`."""
    if not error:
        return []
    schema = _text_columns(db_path)
    aliases = _aliases(db_path, sql)
    message = error.split(": ", 1)[1] if error.startswith("OperationalError") else error

    if m := _NO_TABLE.search(message):
        name = _unquote(m.group(1).strip())
        close = _close(name, [t for t, _ in schema.values()])
        line = f"- There is no table {name}."
        return [line + (" Tables with similar names: " + ", ".join(close) + "." if close else "")]

    if m := _AMBIGUOUS.search(message):
        column = _unquote(m.group(1).strip())
        used = [
            schema[t][0] for t in dict.fromkeys(aliases.values()) if column.lower() in schema[t][1]
        ]
        return [f"- Column {column} exists in several tables of the query ({', '.join(used)}): "
                "prefix it with the table name or alias."]  # fmt: skip

    if m := _NO_COLUMN.search(message):
        ref = m.group(1).strip()
        qualifier, _, column = ref.rpartition(".")
        column = _unquote(column)
        holders = _tables_with(schema, column)
        lines = []
        if qualifier and qualifier.lower() in aliases:
            table = aliases[qualifier.lower()]
            label = schema[table][0] + (
                f" (alias {qualifier})" if qualifier.lower() != table else ""
            )
            line = f"- Table {label} has no column {column}."
            if holders:
                line += " Tables that have it: " + ", ".join(holders) + "."
            lines.append(line)
            lines.append(f"- Columns of {schema[table][0]}: {_columns_of(schema, table)}.")
        elif holders:
            lines.append(
                f"- Column {column} is in table(s) {', '.join(holders)}; make sure that "
                "table is joined and the column is prefixed with it."
            )
        if not holders:
            every = sorted({c for _, cols in schema.values() for c in cols.values()})
            where = [f"{c} ({', '.join(_tables_with(schema, c))})" for c in _close(column, every)]
            similar = " Similar names: " + "; ".join(where) + "." if where else ""
            lines.append(f"- No table has a column named {column}.{similar}")
        return lines
    return []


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

# Control messages. Same text whatever happened when the query ran.
REVIEW_MESSAGE = (
    "Review your query against the question and the database schema: the tables and "
    "columns it uses, the joins, the filter values, and the columns it returns. If the "
    "query is correct, return the same query unchanged. If it is not, return a corrected "
    f"query. {_REPLY_FORMAT}"
)
SIGNAL_MESSAGE = (
    "I executed your query on the database, and the outcome suggests that it does not "
    "answer the question. Check the query and fix it so that it answers the question. If "
    f"you are sure it is correct, return the same query unchanged. {_REPLY_FORMAT}"
)


def build_feedback(
    res: ExecResult,
    cfg: FeedbackConfig,
    hints: list[str] | None = None,
    timeout: float = 30.0,
    schema: list[str] | None = None,
    evidence: list[str] | None = None,
    suspect: bool = False,
) -> str:
    """The user message sent back to the model after its query was executed.

    `evidence` holds the version-3 diagnosis lines; `suspect` marks a result that ran
    and returned rows but failed a suspect check (its lines are in `evidence`)."""
    if cfg.content == "none":
        return REVIEW_MESSAGE
    if cfg.content == "signal":
        return SIGNAL_MESSAGE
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
    elif suspect:
        parts.append("I executed your query on the database. It ran, but the result looks wrong.")
    else:
        parts.append("I executed your query on the database.")

    # Only for OK: messages for the failing outcomes must not depend on show_rows, so
    # that an `always` run contains the exact trajectory of the `error`/`empty` variants.
    if status == OK and cfg.show_rows > 0:
        parts.append(result_preview(res, cfg.show_rows))
    if schema:
        parts.append(
            "About the names in the error, from the database schema:\n" + "\n".join(schema)
        )
    if evidence:
        parts.append("What the database shows:\n" + "\n".join(evidence))
    if hints:
        parts.append(
            "Literals in your query that do not match the stored values:\n" + "\n".join(hints)
        )

    if status in (ERROR, TIMEOUT):
        parts.append(f"Fix the query so that it answers the question. {_REPLY_FORMAT}")
    elif status in (EMPTY, NULL) or suspect:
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


def pick_final(trace: list[dict], answer: int | None = None, fallback: bool = True) -> int:
    """Index of the attempt to submit.

    `answer` is the attempt the model ended on: the last one, unless it went back
    to an earlier query. It is submitted unless it fails to run while another
    attempt did run (a repair must not leave us worse off than before it).
    `fallback=False` always submits `answer` (self-review uses no execution).
    """
    answer = len(trace) - 1 if answer is None else answer
    if fallback and trace[answer]["status"] in (ERROR, TIMEOUT):
        for i in range(len(trace) - 1, -1, -1):
            if trace[i]["status"] not in (ERROR, TIMEOUT):
                return i
    return answer
