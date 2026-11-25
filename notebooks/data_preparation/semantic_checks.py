"""Conservative input/SQL checks used only to quarantine uncertain samples."""

import hashlib
import json
import re

from sqlglot import exp, parse_one
from sqlglot.errors import SqlglotError


def sample_fingerprint(row):
    values = [row["question"], row.get("evidence"), row["SQL"]]
    body = json.dumps(values, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(body).hexdigest()


def load_semantic_reviews(path, source_sha256, candidates):
    report = json.loads(path.read_bytes())
    if report["source_sha256"] != source_sha256:
        raise ValueError("Danh sách rà soát không cùng nguồn Train hiện tại.")
    indexed = {row["id"]: row for row in candidates}
    for qid, entry in report["reviews"].items():
        if qid not in indexed or sample_fingerprint(indexed[qid]) != entry["basis_sha256"]:
            raise ValueError(f"Mẫu cần rà soát đã thay đổi hoặc không thuộc fit: {qid}")
    return report["reviews"]


def _normalize(value):
    return re.sub(r"[^\w]+", " ", value.casefold()).strip()


def ungrounded_literals(row):
    """Find equality strings absent from question/evidence; flags are not correctness labels."""
    try:
        tree = parse_one(row["SQL"], read="sqlite")
    except (SqlglotError, ValueError, RecursionError):
        return None
    text = _normalize(row["question"] + " " + (row.get("evidence") or ""))
    missing = set()
    for eq in tree.find_all(exp.EQ):
        left, right = eq.this, eq.expression
        if isinstance(left, exp.Column) and isinstance(right, exp.Literal) and right.is_string:
            value = right.this
        elif isinstance(right, exp.Column) and isinstance(left, exp.Literal) and left.is_string:
            value = left.this
        else:
            continue
        normalized = _normalize(value)
        if normalized and not re.search(r"(?<!\w)" + re.escape(normalized) + r"(?!\w)", text):
            missing.add(value)
    return sorted(missing)
