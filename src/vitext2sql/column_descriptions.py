"""Load and select English descriptions for SQLite columns validated by the producer."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .data import Example

HEADING = "Column descriptions:"
_SOURCE_NOTE_PREFIX = "CSV value_description: "
_CAMEL_BOUNDARY = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
_WORD = re.compile(r"[^\W_]+")


def _tokens(text: str) -> tuple[str, ...]:
    return tuple(_WORD.findall(_CAMEL_BOUNDARY.sub(" ", text).casefold()))





@dataclass(frozen=True, slots=True)
class GroundedEvidence:
    rule_id: str
    text: str
    source: str
    triggers: tuple[tuple[str, ...], ...]

@dataclass(frozen=True, slots=True)
class _ColumnDescription:
    table: str
    column: str
    text: str
    evidence_rules: tuple[GroundedEvidence, ...]


ColumnDescriptionIndex = dict[tuple[str, str], tuple[_ColumnDescription, ...]]


def load_column_descriptions(path: Path) -> ColumnDescriptionIndex:
    """Load descriptions and explicitly verified CSV value notes for each database.

    Original column descriptions take precedence over value notes. For duplicates
    of the same kind, use the first normalized text in lexical order.
    """
    groups = {}
    fields = ("split", "db_id", "table", "column", "column_description")
    with path.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                if not isinstance(row, dict) or any(
                    not isinstance(row.get(key), str) for key in fields
                ):
                    raise ValueError(f"expected string fields: {', '.join(fields)}")
                split, db_id, table, column, text = (row[key] for key in fields)
                if not all(s.strip() for s in (split, db_id, table, column)):
                    raise ValueError("split, db_id, table and column must not be blank")
            except ValueError as exc:
                raise ValueError(f"{path}:{line_no}: {exc}") from exc
            text = " ".join(text.split())
            note = row.get("source_note", "")
            if not isinstance(note, str):
                raise ValueError(f"{path}:{line_no}: source_note must be a string")
            if not text and note.strip():
                text = _SOURCE_NOTE_PREFIX + " ".join(note.split())
            rules = row.get("evidence_rules", [])
            if not isinstance(rules, list):
                raise ValueError(f"{path}:{line_no}: evidence_rules must be a list")
            if not text and not rules:
                continue
            group = groups.setdefault((split, db_id), {})
            key = (table, column)
            previous_text, previous_rules = group.get(key, ("", {}))
            is_note = text.startswith(_SOURCE_NOTE_PREFIX)
            previous_is_note = previous_text.startswith(_SOURCE_NOTE_PREFIX)
            if text and (
                not previous_text or (previous_is_note and not is_note)
                or (previous_is_note == is_note and text < previous_text)
            ):
                previous_text = text
            for rule in rules:
                if (not isinstance(rule, dict) or
                        any(not isinstance(rule.get(k), str) or not rule[k].strip()
                            for k in ("id", "text", "source")) or
                        not isinstance(rule.get("triggers"), list) or
                        not rule["triggers"] or
                        any(not isinstance(t, str) or not _tokens(t) for t in rule["triggers"])):
                    raise ValueError(f"{path}:{line_no}: invalid evidence rule")
                evidence = GroundedEvidence(
                    rule["id"], " ".join(rule["text"].split()), rule["source"],
                    tuple(_tokens(trigger) for trigger in rule["triggers"]),
                )
                if (
                    evidence.rule_id in previous_rules
                    and previous_rules[evidence.rule_id] != evidence
                ):
                    raise ValueError(
                        f"{path}:{line_no}: conflicting evidence rule {evidence.rule_id}"
                    )
                previous_rules[evidence.rule_id] = evidence
            if previous_text or previous_rules:
                group[key] = (previous_text, previous_rules)

    index = {}
    for key, group in groups.items():
        entries = []
        for (table, column), (text, rules) in sorted(group.items()):
            entries.append(
                _ColumnDescription(table, column, text, tuple(rules[k] for k in sorted(rules)))
            )
        index[key] = tuple(entries)
    return index


def _identifier_match(tokens: tuple[str, ...], text: tuple[str, ...]) -> bool:
    return bool(tokens) and any(
        text[i] == tokens[0] and text[i : i + len(tokens)] == tokens
        for i in range(len(text) - len(tokens) + 1)
    )




def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def select_column_descriptions(ex: Example, descriptions: ColumnDescriptionIndex) -> list[str]:
    """Render all available descriptions for the example's database and split."""
    return [
        f"- {_quote(entry.table)}.{_quote(entry.column)}: {entry.text}"
        for entry in descriptions.get((ex.split, ex.db_id), ())
        if entry.text
    ]


def select_grounded_evidence(
    ex: Example, descriptions: ColumnDescriptionIndex
) -> list[GroundedEvidence]:
    """Select approved source facts by question alone, never using the SQL answer."""
    if ex.evidence or ex.meta.get("evidence_source") == "missing":
        return []
    words = _tokens(ex.question)
    found = {}
    for entry in descriptions.get((ex.split, ex.db_id), ()):
        for rule in entry.evidence_rules:
            if any(_identifier_match(trigger, words) for trigger in rule.triggers):
                found[rule.rule_id] = rule
    return [found[key] for key in sorted(found)]
