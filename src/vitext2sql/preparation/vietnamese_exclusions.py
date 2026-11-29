"""Explain every official-fit ID omitted from the Vietnamese SFT package."""

import hashlib
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from .vietnamese_sft import ENGLISH_DIR, OUTPUT_DIR, peek_vietnamese_sft_manifest

FILES = ("fit_exclusions.jsonl", "clean_outside_fit.jsonl")
SUMMARY = "fit_exclusions_summary.json"


def _sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _digest(value):
    body = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def _jsonl(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def _index(rows, key, label):
    result = {}
    for row in rows:
        value = key(row)
        if value in result:
            raise ValueError(f"Duplicate {label} ID: {value}")
        result[value] = row
    return result


def _fit_omissions(fit, train, raw, vi_reviews, english_rows):
    excluded = []
    for qid in sorted(fit - train.keys()):
        source = raw[qid]
        if qid in vi_reviews:
            decision = vi_reviews[qid]
            stage, status, reason = "vietnamese", "review", decision["reason"]
        elif qid in english_rows and english_rows[qid]["status"] in {"review", "rejected"}:
            decision = english_rows[qid]
            stage, status, reason = "english_quality", decision["status"], decision["reason"]
        else:
            raise ValueError(f"No accountable reason for omitted fit record: {qid}")
        excluded.append(
            {
                "id": qid,
                "db_id": source["db_id"],
                "question_vi": source["question_vi"],
                "stage": stage,
                "status": status,
                "reason": reason,
            }
        )
    return excluded


def build_vietnamese_exclusions(root, data_dir):
    """Write fit omissions and recovered-but-not-fit rows, with their source reasons."""
    root, data_dir = Path(root), Path(data_dir)
    out = data_dir / OUTPUT_DIR
    english = data_dir / ENGLISH_DIR
    manifest = peek_vietnamese_sft_manifest(data_dir)
    source_paths = {
        "split": root / "splits/vibird_train.json",
        "train": data_dir / "vibird/vibird_train.json",
        "english_report": english / "report.json",
    }
    keys = {
        "split": "root/splits/vibird_train.json",
        "train": "data/vibird/vibird_train.json",
        "english_report": "data/processed/vibird_sft_en/report.json",
    }
    for name, path in source_paths.items():
        if _sha256(path) != manifest["source_sha256"][keys[name]]:
            raise ValueError(f"Vietnamese source changed: {name}")
    for name in ("train_index.jsonl", "review.jsonl"):
        if _sha256(out / name) != manifest["output_sha256"][name]:
            raise ValueError(f"Vietnamese output changed: {name}")
    report = json.loads(source_paths["english_report"].read_bytes())
    english_hashes = {}
    for status in ("clean", "review", "rejected"):
        filename = f"{status}.jsonl"
        english_hashes[filename] = _sha256(english / filename)
        if english_hashes[filename] != report["output_sha256"][filename]:
            raise ValueError(f"English preparation output changed: {filename}")
    raw = _index(json.loads(source_paths["train"].read_bytes()), lambda row: row["id"], "raw train")
    split = json.loads(source_paths["split"].read_bytes())
    fit, tune = set(split["subsets"]["fit"]), set(split["subsets"]["tune"])
    train = _index(_jsonl(out / "train_index.jsonl"), lambda row: row["id"], "Vietnamese train")
    vi_reviews = _index(
        [row for row in _jsonl(out / "review.jsonl") if row["split"] == "train"],
        lambda row: row["id"],
        "Vietnamese review",
    )
    english_rows = {}
    for status in ("clean", "review", "rejected"):
        for row in _jsonl(english / f"{status}.jsonl"):
            qid = row["sample"]["id"]
            if qid in english_rows:
                raise ValueError(f"Duplicate English decision: {qid}")
            english_rows[qid] = row
    if not train.keys() <= fit or not fit <= raw.keys() or fit & tune:
        raise ValueError("Official split or Vietnamese train contains inconsistent IDs")
    excluded = _fit_omissions(fit, train, raw, vi_reviews, english_rows)
    outside = []
    tune_dbs = set(split["tune_dbs"])
    for qid, item in sorted(english_rows.items()):
        if item["status"] != "clean" or qid in fit:
            continue
        if qid in tune or item["sample"]["db_id"] in tune_dbs:
            raise ValueError(f"Recovered clean record belongs to tune: {qid}")
        source = raw[qid]
        outside.append(
            {
                "id": qid,
                "db_id": source["db_id"],
                "question_vi": source["question_vi"],
                "reason": "clean_but_not_in_official_fit",
                "prior_exclusion": item.get("prior_exclusion"),
            }
        )
    if len(outside) != manifest["counts"]["excluded_clean_outside_fit"]:
        raise ValueError("Recovered outside-fit count differs from dataset manifest")
    reasons = Counter((row["stage"], row["status"], row["reason"]) for row in excluded)
    with TemporaryDirectory(prefix=".exclusions-", dir=out) as directory:
        stage = Path(directory)
        for filename, rows in zip(FILES, (excluded, outside), strict=True):
            with (stage / filename).open("w", encoding="utf-8", newline="\n") as stream:
                for row in rows:
                    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        summary = {
            "dataset_manifest_sha256": _sha256(out / "manifest.json"),
            "english_report_sha256": _sha256(source_paths["english_report"]),
            "english_decision_sha256": english_hashes,
            "output_sha256": {name: _sha256(stage / name) for name in FILES},
            "fit_official": len(fit),
            "train": len(train),
            "fit_excluded": len(excluded),
            "clean_outside_fit": len(outside),
            "reasons": [
                {"stage": stage_name, "status": status, "reason": reason, "count": n}
                for (stage_name, status, reason), n in sorted(reasons.items())
            ],
        }
        summary["summary_sha256"] = _digest(summary)
        (stage / SUMMARY).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        for name in (*FILES, SUMMARY):
            (stage / name).replace(out / name)
    return summary


def read_vietnamese_exclusions(root, data_dir):
    root, data_dir = Path(root), Path(data_dir)
    out, english = data_dir / OUTPUT_DIR, data_dir / ENGLISH_DIR
    summary = json.loads((out / SUMMARY).read_bytes())
    if summary.get("summary_sha256") != _digest(
        {k: v for k, v in summary.items() if k != "summary_sha256"}
    ):
        raise ValueError("Vietnamese exclusion summary changed")
    if (
        summary["dataset_manifest_sha256"] != _sha256(out / "manifest.json")
        or summary["english_report_sha256"] != _sha256(english / "report.json")
        or any(_sha256(out / name) != value for name, value in summary["output_sha256"].items())
        or any(
            _sha256(english / name) != value
            for name, value in summary["english_decision_sha256"].items()
        )
    ):
        raise ValueError("Vietnamese exclusion report is stale; rebuild it on cloud")
    return summary
