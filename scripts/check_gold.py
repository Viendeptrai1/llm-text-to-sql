"""Find gold queries that filter on a value the database does not store.

    uv run python scripts/check_gold.py --dataset vibird [--split train] [--workers 12]

Writes outputs/gold_check/<dataset>_<split>.jsonl, one line per example: the
status of the gold result (feedback.diagnose: ok / empty / null / error /
timeout), its row count, and for an empty or all-NULL result:

    empty_tables   tables the gold reads that have no rows at all (Spider ships
                   the train_others databases, e.g. geo and scholar, mostly
                   empty): every query that returns nothing "matches" it
    near_misses    string literals the column does not store, but stores in a
                   slightly different form: other case, spacing, punctuation or
                   accents, or inside a longer value ('Little Mermaid' vs 'The
                   Little Mermaid', 'Noviomagus' vs 'NOVIOMAGUS', 'CAFÉ' vs
                   'CAFE'). An annotation error: the intended answer is not empty
    hints          the value hints for the gold query, for inspection

`unscorable` is set when either of the first two applies; scripts/make_splits.py
excludes those examples from the train subsets. A literal that is simply absent
(a question about an entity the database does not have) is NOT flagged: the
empty answer is right. Dev and test are never filtered.

Spider gold queries quote strings with double quotes; they are rewritten to
single quotes before the check, since the hint finder only reads SQL string
literals.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vitext2sql.data import load_examples  # noqa: E402
from vitext2sql.executor import execute  # noqa: E402
from vitext2sql.feedback import (  # noqa: E402
    _COMPARISON,
    _TABLE_REF,
    EMPTY,
    NULL,
    _candidate_columns,
    _lit,
    _q,
    _text_columns,
    _unquote,
    diagnose,
    value_hints,
)

_DOUBLE_QUOTED_VALUE = re.compile(r'(=|!=|<>|\bLIKE\b|\bIN\s*\(|,)\s*"([^"]*)"', re.I)


def as_single_quoted(sql: str) -> str:
    return _DOUBLE_QUOTED_VALUE.sub(
        lambda m: f"{m.group(1)} '" + m.group(2).replace("'", "''") + "'", sql
    )


def empty_tables(db, sql: str) -> list[str]:
    schema = _text_columns(db)
    names = {_unquote(t).lower() for t, _ in _TABLE_REF.findall(sql)}
    return sorted(
        schema[n][0]
        for n in names
        if n in schema and not execute(db, f"SELECT 1 FROM {_q(schema[n][0])} LIMIT 1").rows
    )


def normalize(text: str) -> str:
    """Lowercase letters and digits only, accents removed: 'ART'S CAFÉ' -> 'artscafe'."""
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text.lower() if ch.isalnum() and not unicodedata.combining(ch))


def near_misses(db, sql: str) -> list[dict]:
    """Literals not stored as written but stored in another case/spacing or in a longer value."""
    out = []
    for qualifier, column, literal in _COMPARISON.findall(sql):
        literal = literal.replace("''", "'")
        if not literal or "%" in literal:
            continue
        cols = _candidate_columns(
            db, sql, _unquote(qualifier) if qualifier else None, _unquote(column)
        )
        for table, col in cols:
            t, c, v = _q(table), _q(col), _lit(literal)
            if execute(db, f"SELECT 1 FROM {t} WHERE {c} = {v} LIMIT 1", timeout=5).rows:
                break  # stored as written in one of the candidate columns
            squash = f"REPLACE(REPLACE(LOWER({c}), ' ', ''), ',', '')"
            target = _lit(literal.lower().replace(" ", "").replace(",", ""))
            found = execute(
                db,
                f"SELECT DISTINCT {c} FROM {t} WHERE {squash} = {target} "
                f"OR LOWER({c}) LIKE {_lit('%' + literal.lower() + '%')} LIMIT 3",
                timeout=5,
            ).rows
            if not found:  # punctuation or accents: compare normalized forms in Python
                key = normalize(literal)
                sample = execute(
                    db, f"SELECT DISTINCT {c} FROM {t} WHERE typeof({c}) = 'text' LIMIT 20000",
                    timeout=10,
                ).rows or []  # fmt: skip
                found = [r for r in sample if key and normalize(r[0]) == key][:3]
            if found:
                out.append({"column": f"{table}.{col}", "literal": literal,
                            "stored": [r[0] for r in found]})  # fmt: skip
                break
    return out


def check(ex) -> dict:
    res = execute(ex.db_path, ex.gold_sql, timeout=30)
    status = diagnose(res)
    row = {
        "id": ex.id,
        "db_id": ex.db_id,
        "status": status,
        "n_rows": len(res.rows) if res.rows is not None else None,
    }
    if status in (EMPTY, NULL):
        sql = as_single_quoted(ex.gold_sql)
        row |= {
            "empty_tables": empty_tables(ex.db_path, sql),
            "near_misses": near_misses(ex.db_path, sql),
            "hints": value_hints(ex.db_path, sql),
        }
        row["unscorable"] = bool(row["empty_tables"] or row["near_misses"])
    return row


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--split", default="train")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    examples = load_examples(args.dataset, args.split)
    out = ROOT / "outputs" / "gold_check" / f"{args.dataset}_{args.split}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with Pool(args.workers) as pool, open(out, "w", encoding="utf-8") as f:
        rows = pool.map(check, examples, chunksize=8)
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    empty = [r for r in rows if r["status"] in (EMPTY, NULL)]
    print(
        f"{args.dataset} {args.split}: {len(rows)} examples, gold empty/null {len(empty)}: "
        f"reads an empty table {sum(bool(r['empty_tables']) for r in empty)}, "
        f"value stored in another form {sum(bool(r['near_misses']) for r in empty)}, "
        f"unscorable {sum(r['unscorable'] for r in empty)} -> {out.relative_to(ROOT)}"
    )


if __name__ == "__main__":
    main()
