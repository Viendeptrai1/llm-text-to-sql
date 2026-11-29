"""Audit the original 545 missing-evidence samples against the official BIRD source."""

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from vitext2sql.data import evidence_status

from .vibird_prep import SFT_DIR, read_after_report

SNAPSHOT = Path("notebooks/EDA/02_xu_ly/evidence_review_snapshot.json")
ORIGINAL = Path("vibird/bird_train_original.json")
REVIEW_FILE = "evidence_review.jsonl"
SUMMARY_FILE = "evidence_review_summary.json"


def _sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def review_records(ids, train, official, decisions):
    """Match on database and question only; never use SQL to select evidence."""
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate IDs in the evidence review snapshot.")
    raw = {row["id"]: row for row in train}
    by_question = defaultdict(list)
    for row in official:
        by_question[(row["db_id"], row["question"].strip())].append(row)
    by_id = {item["sample"]["id"]: item for item in decisions}
    if len(by_id) != len(decisions):
        raise ValueError("Duplicate IDs in prepared dataset decisions.")
    results = []
    for qid in ids:
        if qid not in raw or qid not in by_id:
            raise ValueError(f"Evidence review sample is missing: {qid}")
        source, item = raw[qid], by_id[qid]
        if (
            item["sample"]["db_id"] != source["db_id"]
            or item["sample"]["question"].strip() != source["question"].strip()
        ):
            raise ValueError(f"Prepared sample does not match its source question: {qid}")
        candidates = by_question[(source["db_id"], source["question"].strip())]
        if len(candidates) != 1:
            raise ValueError(f"Cannot uniquely match the original BIRD question: {qid}")
        original_status = evidence_status(candidates[0].get("evidence"))
        if original_status == "present":
            raise ValueError(f"Original BIRD has evidence that needs individual review: {qid}")
        status = item["status"]
        if status == "clean":
            if item.get("supplementary_evidence"):
                if evidence_status(item["sample"].get("evidence")) != "present":
                    raise ValueError(f"Supplemented evidence is missing or invalid: {qid}")
                result = "supplemented"
            elif evidence_status(item["sample"].get("evidence")) == "missing":
                result = "no_evidence"
            else:
                raise ValueError(f"Unexpected evidence without provenance: {qid}")
        else:
            result = status
        record = {
            "id": qid,
            "db_id": source["db_id"],
            "question": source["question"],
            "original_evidence_status": original_status,
            "result": result,
        }
        if result == "supplemented":
            record["evidence"] = item["sample"]["evidence"]
            record["sources"] = item["supplementary_evidence"]
        elif status != "clean":
            record["reason"] = item["reason"]
            if "semantic_review" in item:
                record["detail"] = item["semantic_review"]["reason"]
        else:
            record["reason"] = "No verified supplemental rule matched; it may not be needed."
        results.append(record)
    return results


def build_evidence_review(root, data_dir):
    root, data_dir = Path(root), Path(data_dir)
    report = read_after_report(root, data_dir)
    if report is None:
        raise FileNotFoundError("Build the English SFT dataset first.")
    snapshot_path, original_path = root / SNAPSHOT, data_dir / ORIGINAL
    snapshot = json.loads(snapshot_path.read_bytes())
    if report["source_sha256"] != snapshot["source_sha256"]:
        raise ValueError("Evidence review snapshot uses a different ViBIRD source.")
    if _sha256(original_path) != snapshot["original_bird_sha256"]:
        raise ValueError("Original BIRD train.json does not match the reviewed source.")
    original = json.loads(original_path.read_bytes())
    train = json.loads((data_dir / "vibird/vibird_train.json").read_bytes())
    out = data_dir / SFT_DIR
    decisions = []
    for name in ("clean", "review", "rejected"):
        with (out / f"{name}.jsonl").open(encoding="utf-8") as stream:
            decisions.extend(json.loads(line) for line in stream if line.strip())
    rows = review_records(snapshot["ids"], train, original, decisions)
    counts = Counter(row["result"] for row in rows)
    source_counts = Counter(row["original_evidence_status"] for row in rows)
    destination = out / REVIEW_FILE
    temporary = destination.with_suffix(".jsonl.tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    temporary.replace(destination)
    summary = {
        "source_url": snapshot["original_bird_source"],
        "original_bird_sha256": snapshot["original_bird_sha256"],
        "snapshot_sha256": _sha256(snapshot_path),
        "dataset_output_sha256": report["output_sha256"],
        "review_sha256": _sha256(destination),
        "samples": len(rows),
        "original_status": dict(source_counts),
        "result": dict(counts),
    }
    summary_path = out / SUMMARY_FILE
    temporary = summary_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(summary_path)
    return summary


def read_evidence_review(root, data_dir):
    root, data_dir = Path(root), Path(data_dir)
    report = read_after_report(root, data_dir)
    if report is None:
        raise FileNotFoundError("Build the English SFT dataset first.")
    out = data_dir / SFT_DIR
    summary = json.loads((out / SUMMARY_FILE).read_bytes())
    if (
        summary["snapshot_sha256"] != _sha256(root / SNAPSHOT)
        or summary["original_bird_sha256"] != _sha256(data_dir / ORIGINAL)
        or summary["dataset_output_sha256"] != report["output_sha256"]
        or summary["review_sha256"] != _sha256(out / REVIEW_FILE)
    ):
        raise ValueError("Evidence review is stale; rerun notebook 02.")
    return summary
