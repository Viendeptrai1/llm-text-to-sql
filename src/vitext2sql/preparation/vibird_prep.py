"""Build a conservative, reproducible ViBIRD SFT set without changing the benchmark."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from sqlite3 import Error as SQLiteError
from tempfile import TemporaryDirectory

from vitext2sql.analysis.vibird import gold_status
from vitext2sql.column_descriptions import (
    load_column_descriptions,
    select_column_descriptions,
    select_grounded_evidence,
)
from vitext2sql.data import Example, db_path, evidence_status, normalize_english_evidence
from vitext2sql.executor import execute
from vitext2sql.feedback import diagnose
from vitext2sql.prompts import zero_shot_messages

from .evidence_rules import attach_verified_rules
from .schema_metadata import inspect_metadata
from .semantic_checks import load_semantic_reviews, ungrounded_literals
from .verified_column_notes import attach_verified_column_notes

POLICY = "bird-english-sft-verified-v4"
SFT_DIR = Path("processed/vibird_sft_en")
REPAIRS_FILE = "notebooks/data_preparation/curated_repairs.json"
REVIEWS_FILE = "notebooks/data_preparation/semantic_review.json"
EVIDENCE_RULES_FILE = "notebooks/data_preparation/verified_evidence_rules.json"
COLUMN_NOTES_FILE = "notebooks/data_preparation/verified_column_notes.json"
TIMEOUT = 30.0
RETRY_ROW_LIMIT = 5_000
STATUSES = ("clean", "review", "rejected")
FILES = (*[f"{status}.jsonl" for status in STATUSES], "sft.jsonl", "column_descriptions.jsonl")
MISSING_SCHEMA = re.compile(r"\b(?:no such (?:table|column)|has no column named)\b", re.I)


def _sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def _jsonl(source):
    with source.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def _index(rows):
    indexed = {row["id"]: row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError("Nguồn dữ liệu có id trùng.")
    return indexed


def _read_inputs(root, data_dir):
    source = data_dir / "vibird" / "vibird_train.json"
    manifest = root / "splits" / "vibird_train.json"
    source_bytes = source.read_bytes()
    split_bytes = manifest.read_bytes()
    rows = json.loads(source_bytes)
    split = json.loads(split_bytes)
    ids = set(_index(rows))
    fit = set(split["subsets"]["fit"])
    tune = set(split["subsets"]["tune"])
    excluded = set(split["excluded"])
    tune_dbs = set(split["tune_dbs"])
    if (fit | tune | excluded) != ids or sum(map(len, (fit, tune, excluded))) != len(ids):
        raise ValueError("Danh sách fit/tune/excluded không khớp Train gốc.")
    if any(
        (r["id"] in fit and r["db_id"] in tune_dbs)
        or (r["id"] in tune and r["db_id"] not in tune_dbs)
        for r in rows
    ):
        raise ValueError("Danh sách split không giữ ranh giới database fit/tune.")
    hashes = {
        "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "split_sha256": hashlib.sha256(split_bytes).hexdigest(),
        "dev_sha256": _sha256(data_dir / "vibird" / "vibird_dev.json"),
    }
    return rows, split, hashes


def _issue(reason):
    if reason.startswith("unstable:"):
        return "Thực thi không ổn định"
    if reason.startswith("gold reads a table"):
        return "SQL đọc bảng rỗng"
    if reason.startswith("gold value"):
        return "Giá trị cần xác minh"
    if reason == "timeout":
        return "Timeout"
    if MISSING_SCHEMA.search(reason):
        return "SQL thiếu bảng/cột"
    return "Lỗi thực thi khác"


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def evidence_counts(rows):
    counts = Counter(evidence_status(row.get("evidence")) for row in rows)
    return {key: counts[key] for key in ("present", "missing", "invalid")}


def _baseline(root, rows, split, hashes, metadata):
    tune_dbs = set(split["tune_dbs"])
    excluded = split["excluded"]
    issues = Counter(
        (row["db_id"], _issue(excluded[row["id"]])) for row in rows if row["id"] in excluded
    )
    evidence = evidence_counts(rows)
    gold = gold_status({"train": rows}, root / "outputs" / "gold_check")
    tune_candidates = sum(r["db_id"] in tune_dbs for r in rows)
    return {
        **hashes,
        "training_counts": {
            "train": len(rows),
            "fit": len(split["subsets"]["fit"]),
            "tune": len(split["subsets"]["tune"]),
            "excluded": len(excluded),
            "fit_database_candidates": len(rows) - tune_candidates,
            "tune_database_candidates": tune_candidates,
        },
        "issue_counts": dict(sorted(Counter(map(_issue, excluded.values())).items())),
        "issues_by_database": _counts_by(issues, "db_id", "reason"),
        "evidence_counts": evidence,
        "gold_counts": gold["status"].value_counts().to_dict(),
        "metadata": metadata,
    }


def _counts_by(counts, first, second):
    return [
        {first: a, second: b, "count": n}
        for (a, b), n in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]


def before_report(root, data_dir):
    root, data_dir = Path(root), Path(data_dir)
    rows, split, hashes = _read_inputs(root, data_dir)
    metadata, _ = inspect_metadata(data_dir, rows)
    return _baseline(root, rows, split, hashes, metadata)


def _quoted(value, quote):
    return quote + value.replace(quote, quote * 2) + quote


def _apply_curated_repair(row, repair):
    updated = row.copy()
    if "sql_literal" in repair:
        old, new = (repair["sql_literal"][key] for key in ("old", "new"))
        if old == new or old.strip().casefold() != new.strip().casefold():
            raise ValueError(f"Sửa giá trị ngoài phạm vi hoa thường/khoảng trắng: {row['id']}")
        before, after = _quoted(old, "'"), _quoted(new, "'")
        if before not in row["SQL"]:
            raise ValueError(f"Không tìm thấy giá trị trong SQL nguồn: {row['id']}")
        updated["SQL"] = row["SQL"].replace(before, after)
        updated["evidence"] = _text(row.get("evidence")).replace(before, after)
    else:
        if repair["evidence"] != "" or evidence_status(row.get("evidence")) != "invalid":
            raise ValueError(f"Không được bỏ gợi ý có nội dung: {row['id']}")
        updated["evidence"] = ""
    return updated


def _verify_literal(data_dir, row, literal):
    table, column = (_quoted(literal[key], '"') for key in ("table", "column"))
    old = _quoted(literal["old"], "'")
    sql = (
        f"SELECT DISTINCT {column} COLLATE BINARY FROM {table} "
        f"WHERE lower(trim({column})) = lower(trim({old}))"
    )
    path = db_path("vibird", "train", row["db_id"], data_dir)
    try:
        result = execute(path, sql, timeout=TIMEOUT, max_rows=2, select_only=True)
    except (FileNotFoundError, SQLiteError) as error:
        return "literal_unconfirmed", str(error)
    if not result.ok or result.truncated or result.rows != [(literal["new"],)]:
        return "literal_unconfirmed", result.error
    return None


def _shape(row):
    return (
        row["db_id"],
        _text(row["question"]),
        normalize_english_evidence(row.get("evidence")),
        _text(row["SQL"]),
    )


def _verify_candidate(data_dir, row, retry):
    path = db_path("vibird", "train", row["db_id"], data_dir)
    try:
        prepared = execute(
            path, "EXPLAIN " + row["SQL"], timeout=TIMEOUT, max_rows=0, select_only=True
        )
        if not prepared.ok:
            state = "schema_error" if MISSING_SCHEMA.search(prepared.error or "") else "error"
            return state, prepared.error
        if not retry:
            return "schema_ok", None
        previous = None
        for _ in range(2):
            result = execute(
                path, row["SQL"], timeout=TIMEOUT, max_rows=RETRY_ROW_LIMIT, select_only=True
            )
            if result.timed_out or result.elapsed > TIMEOUT:
                return "timeout", result.error
            if result.truncated:
                return "result_too_large", None
            state = diagnose(result)
            if state != "ok":
                return state, result.error
            current = result.columns, set(result.rows)
            if previous is not None and previous != current:
                return "unstable", None
            previous = current
        return "stable", None
    except FileNotFoundError:
        return "missing_db", None
    except SQLiteError as error:
        return "sqlite_unavailable", str(error)


def _decide(row, *, exclusion, evidence, cached, verification):
    if verification and verification[0] == "schema_error":
        return "rejected", "SQL thiếu bảng/cột trên SQLite hiện tại"
    if not _text(row.get("question")):
        return "review", "Thiếu câu hỏi tiếng Anh"
    if evidence == "invalid":
        return "review", "Evidence tiếng Anh không hợp lệ"
    if exclusion and _issue(exclusion) not in {"Timeout", "Thực thi không ổn định"}:
        return "review", _issue(exclusion)
    state = verification[0] if verification else None
    if state == "stable":
        return "clean", "SQL chạy lại hai lần, kết quả khớp"
    if state not in {None, "schema_ok"}:
        return "review", f"Chưa xác nhận được SQL khi kiểm tra lại ({state})"
    if exclusion or cached == "timeout":
        return "review", "Cần chạy lại SQL bị timeout hoặc không ổn định"
    if state == "schema_ok" and cached in {"ok", "empty", "null"}:
        if cached == "ok":
            return "clean", "SQL đã chạy và khớp với SQLite hiện tại"
        return "clean", "SQL cho kết quả rỗng/NULL, không bị đánh dấu thiếu dữ liệu"
    return "review", f"Chưa có lần chạy thành công đủ căn cứ ({cached})"


def _remove_duplicates(decisions):
    groups = defaultdict(list)
    for item in decisions:
        if item["status"] == "clean":
            groups[_shape(item["sample"])[:3]].append(item)
    for group in groups.values():
        if len(group) < 2:
            continue
        if len({_shape(item["sample"])[3] for item in group}) != 1:
            for item in group:
                item.update(status="review", reason="Cùng đầu vào tiếng Anh, SQL khác nhau")
            continue
        for item in group[1:]:
            item.update(
                status="rejected",
                reason="Trùng hoàn toàn đầu vào và SQL",
                duplicate_of=group[0]["sample"]["id"],
            )


def _example(row, data_dir, *, split="train"):
    return Example(
        id=row["id"],
        dataset="vibird",
        split=split,
        db_id=row["db_id"],
        question=_text(row["question"]),
        evidence=normalize_english_evidence(row.get("evidence")),
        gold_sql=row["SQL"],
        db_path=db_path("vibird", split, row["db_id"], data_dir),
    )


def _sft_record(row, data_dir, descriptions):
    example = _example(row, data_dir)
    messages = zero_shot_messages(example, descriptions=descriptions)
    messages.append({"role": "assistant", "content": f"```sql\n{example.gold_sql.strip()}\n```"})
    return {"messages": messages}


def _write_jsonl(path, rows):
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def _coverage(rows, metadata, descriptions, data_dir, *, split):
    db_ids = {row["db_id"] for row in rows}
    per_db = [item for item in metadata["columns_by_database"] if item["db_id"] in db_ids]
    missing = [item for item in metadata["missing_columns"] if item["db_id"] in db_ids]
    examples = [_example(row, data_dir, split=split) for row in rows]
    effective = [
        {**row, "evidence": " ".join(fact.text for fact in facts)} if facts else row
        for row, example in zip(rows, examples, strict=True)
        for facts in [select_grounded_evidence(example, descriptions)]
    ]
    return {
        "samples": len(rows),
        "questions_present": sum(bool(_text(row.get("question"))) for row in rows),
        "evidence": evidence_counts(effective),
        "databases": len(db_ids),
        "databases_without_schema": len(db_ids) - len(per_db),
        "columns": sum(item["columns"] for item in per_db),
        "columns_described": sum(item["columns_described"] for item in per_db),
        "columns_missing": sum(item["columns_missing"] for item in per_db),
        "columns_unverified": sum(item["columns_unverified"] for item in per_db),
        "missing_columns_by_database": [
            {"db_id": item["db_id"], "columns_missing": item["columns_missing"]}
            for item in per_db
            if item["columns_missing"]
        ],
        "missing_columns": missing,
        "without_selected_descriptions": sum(
            not select_column_descriptions(_example(row, data_dir, split=split), descriptions)
            for row in effective
        ),
    }


def _export(data_dir, decisions, descriptions, report, train_metadata, dev_metadata, dev_rows):
    out = data_dir / SFT_DIR
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        stage = Path(tmp)
        _write_jsonl(stage / "column_descriptions.jsonl", descriptions)
        index = load_column_descriptions(stage / "column_descriptions.jsonl")
        for item in decisions:
            if item["status"] == "clean":
                item["selected_descriptions"] = select_column_descriptions(
                    _example(item["sample"], data_dir), index
                )
        for status in STATUSES:
            _write_jsonl(stage / f"{status}.jsonl", (i for i in decisions if i["status"] == status))
        clean = [item["sample"] for item in decisions if item["status"] == "clean"]
        _write_jsonl(stage / "sft.jsonl", (_sft_record(row, data_dir, index) for row in clean))
        report["coverage"] = {
            "sft": _coverage(clean, train_metadata, index, data_dir, split="train"),
            "dev": _coverage(dev_rows, dev_metadata, index, data_dir, split="dev"),
        }
        report["paths"] = {name: (SFT_DIR / name).as_posix() for name in (*FILES, "report.json")}
        report["output_sha256"] = {name: _sha256(stage / name) for name in FILES}
        (stage / "report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        for name in (*FILES, "report.json"):
            (stage / name).replace(out / name)
    return report


def read_after_report(root, data_dir):
    root, data_dir = Path(root), Path(data_dir)
    out = data_dir / SFT_DIR
    path = out / "report.json"
    if not path.is_file():
        return None
    report = json.loads(path.read_bytes())
    if report.get("policy") != POLICY:
        raise ValueError("Đầu ra dùng quy tắc lọc cũ; chạy lại 04_sang_loc_vibird.ipynb.")
    _, _, hashes = _read_inputs(root, data_dir)
    if any(report.get(field) != value for field, value in hashes.items()):
        raise ValueError("Kết quả xử lý không cùng Train/split hiện tại; chạy lại notebook B.")
    if report.get("repairs_sha256") != _sha256(root / REPAIRS_FILE):
        raise ValueError("Danh sách sửa mẫu đã thay đổi; chạy lại 04_sang_loc_vibird.ipynb.")
    if report.get("semantic_reviews_sha256") != _sha256(root / REVIEWS_FILE):
        raise ValueError(
            "Danh sách câu cần rà soát đã thay đổi; chạy lại 04_sang_loc_vibird.ipynb."
        )
    if report.get("evidence_rules_sha256") != _sha256(root / EVIDENCE_RULES_FILE):
        raise ValueError("Nguồn evidence đã thay đổi; chạy lại 04_sang_loc_vibird.ipynb.")
    if report.get("column_notes_sha256") != _sha256(root / COLUMN_NOTES_FILE):
        raise ValueError("Ghi chú cột đã thay đổi; chạy lại 04_sang_loc_vibird.ipynb.")
    for name in FILES:
        path = out / name
        if not path.is_file() or _sha256(path) != report.get("output_sha256", {}).get(name):
            raise ValueError(f"Đầu ra bị thiếu hoặc đã thay đổi ({name}); chạy lại notebook B.")
    return report


def build_dataset(root, data_dir, *, retry_timeouts=True):
    root, data_dir = Path(root), Path(data_dir)
    rows, split, hashes = _read_inputs(root, data_dir)
    dev_rows = json.loads((data_dir / "vibird" / "vibird_dev.json").read_bytes())
    metadata, descriptions = inspect_metadata(data_dir, rows)
    dev_metadata, dev_descriptions = inspect_metadata(data_dir, dev_rows, split="dev")
    notes_source = (root / COLUMN_NOTES_FILE).read_bytes()
    descriptions, note_checks = attach_verified_column_notes(
        data_dir, metadata, descriptions, json.loads(notes_source)["notes"]
    )
    evidence_source = (root / EVIDENCE_RULES_FILE).read_bytes()
    descriptions, rule_checks = attach_verified_rules(
        data_dir, descriptions + dev_descriptions, json.loads(evidence_source)["rules"]
    )
    with TemporaryDirectory() as tmp:
        metadata_path = Path(tmp) / "descriptions.jsonl"
        _write_jsonl(metadata_path, descriptions)
        metadata_index = load_column_descriptions(metadata_path)
    baseline = _baseline(root, rows, split, hashes, metadata)
    exclusions = split["excluded"]
    tune_dbs = set(split["tune_dbs"])
    candidates = [r for r in rows if r["db_id"] not in tune_dbs]
    repair_source = (root / REPAIRS_FILE).read_bytes()
    repair_data = json.loads(repair_source)
    if repair_data["source_sha256"] != hashes["source_sha256"]:
        raise ValueError("Danh sách sửa mẫu không cùng phiên bản với ViBIRD Train hiện tại.")
    repairs = repair_data["repairs"]
    if not repairs.keys() <= {r["id"] for r in candidates}:
        raise ValueError("Danh sách sửa có mẫu không thuộc các cơ sở dữ liệu dành cho fit.")
    repaired = {
        r["id"]: _apply_curated_repair(r, repairs[r["id"]])
        for r in candidates
        if r["id"] in repairs
    }
    cached = gold_status({"train": candidates}, root / "outputs" / "gold_check")
    cached = cached.set_index("id")["status"].to_dict()
    saved_predictions = root / "outputs" / "vibird-train-vi" / "none" / "gold" / "predictions.jsonl"
    logged = _index(_jsonl(saved_predictions)) if saved_predictions.is_file() else {}
    for row in candidates:
        previous = logged.get(row["id"], {})
        if previous.get("sql") != row["SQL"] or previous.get("db_id") != row["db_id"]:
            cached[row["id"]] = "không xác định được SQL của kết quả lưu"

    candidates = [repaired.get(r["id"], r) for r in candidates]
    review_source = (root / REVIEWS_FILE).read_bytes()
    reviews = load_semantic_reviews(root / REVIEWS_FILE, hashes["source_sha256"], candidates)
    supplementary = {}
    enriched = []
    for row in candidates:
        if evidence_status(row.get("evidence")) == "missing":
            facts = select_grounded_evidence(_example(row, data_dir), metadata_index)
            if facts:
                supplementary[row["id"]] = [
                    {"id": fact.rule_id, "text": fact.text, "source": fact.source} for fact in facts
                ]
                row = {**row, "evidence": " ".join(fact.text for fact in facts)}
        enriched.append(row)
    candidates = enriched
    evidence = {r["id"]: evidence_status(r.get("evidence")) for r in candidates}
    checks = []
    for row in candidates:
        qid = row["id"]
        previous = exclusions.get(qid)
        retry = bool(
            qid not in repairs
            and retry_timeouts
            and (
                (previous and _issue(previous) in {"Timeout", "Thực thi không ổn định"})
                or (not previous and cached[qid] == "timeout")
            )
        )
        checks.append((row, retry))
    print(
        f"Đối chiếu SQLite: {len(checks):,} câu; chạy lại tối đa 2 lần: "
        f"{sum(retry for _, retry in checks):,} câu.",
        flush=True,
    )

    def verify(check):
        row, retry = check
        return row["id"], _verify_candidate(data_dir, row, retry)

    def verify_repair(row, repair):
        literal = repair.get("sql_literal")
        if literal:
            qid = row["id"]
            if _issue(exclusions.get(qid, "")) != "Giá trị cần xác minh" or cached[qid] not in {
                "empty",
                "null",
            }:
                return "literal_unconfirmed", "Thiếu kết quả gốc rỗng hoặc NULL để đối chiếu."
            if issue := _verify_literal(data_dir, row, literal):
                return issue
        return _verify_candidate(data_dir, row, retry=True)

    # Limit concurrent full result reads and do not retain any result rows in artifacts.
    with ThreadPoolExecutor(max_workers=4) as pool:
        verified = dict(pool.map(verify, checks))
    for row in repaired.values():
        verified[row["id"]] = verify_repair(row, repairs[row["id"]])

    decisions = []
    for row in candidates:
        qid = row["id"]
        verification = verified.get(qid)
        repair = repairs.get(qid)
        status, reason = _decide(
            row,
            exclusion=None if repair and "sql_literal" in repair else exclusions.get(qid),
            evidence=evidence[qid],
            cached=cached[qid],
            verification=verification,
        )
        missing_literals = None
        if qid in reviews and status != "rejected":
            status, reason = "review", "Câu hỏi và SQL có điểm cần xác minh"
        elif status == "clean" and evidence[qid] == "missing":
            missing_literals = ungrounded_literals(row)
            if missing_literals is None:
                status, reason = "review", "Chưa phân tích được SQL để kiểm tra evidence"
            elif missing_literals:
                status, reason = "review", "Giá trị SQL chưa có căn cứ trong câu hỏi/evidence"
        if repair and status == "clean":
            reason = (
                "Đã xác minh và sửa cách ghi giá trị SQL"
                if "sql_literal" in repair
                else "Đã rà soát và sửa gợi ý"
            )
        english_sample = {
            k: v
            for k, v in row.items()
            if k not in {"question_vi", "evidence_vi", "translation_method"}
        }
        item = {
            "sample": english_sample,
            "status": status,
            "reason": reason,
            "prior_exclusion": exclusions.get(qid),
            "saved_gold_status": cached[qid],
            "verification": verification,
        }
        if repair:
            item["curated_repair"] = repair
        if qid in reviews:
            item["semantic_review"] = reviews[qid]
        if missing_literals:
            item["ungrounded_literals"] = missing_literals
        if qid in supplementary:
            item["supplementary_evidence"] = supplementary[qid]
        decisions.append(item)
    _remove_duplicates(decisions)
    decisions_by_db = defaultdict(Counter)
    for item in decisions:
        decisions_by_db[item["sample"]["db_id"]][item["status"]] += 1
    totals = Counter(i["status"] for i in decisions)
    retried = Counter(verified[r["id"]][0] for r, retry in checks if retry)
    curated = Counter(i["status"] for i in decisions if "curated_repair" in i)
    return _export(
        data_dir,
        decisions,
        descriptions,
        {
            **hashes,
            "language": "en",
            "before": baseline,
            "metadata": metadata,
            "fit_counts": {label: totals[label] for label in STATUSES},
            "decision_reasons": _counts_by(
                Counter((i["status"], i["reason"]) for i in decisions), "status", "reason"
            ),
            "by_database": [
                {"db_id": db, **{label: count[label] for label in STATUSES}}
                for db, count in sorted(decisions_by_db.items())
            ],
            "policy": POLICY,
            "semantic_reviews_sha256": hashlib.sha256(review_source).hexdigest(),
            "evidence_rules_sha256": hashlib.sha256(evidence_source).hexdigest(),
            "column_notes_sha256": hashlib.sha256(notes_source).hexdigest(),
            "column_notes": note_checks,
            "evidence_rules": rule_checks,
            "evidence_supplemented": sum(
                item["status"] == "clean" and item["sample"]["id"] in supplementary
                for item in decisions
            ),
            "repairs_sha256": hashlib.sha256(repair_source).hexdigest(),
            "curation_counts": {
                "Số mẫu rà soát và chỉnh sửa": len(repairs),
                "Số mẫu chỉnh sửa đưa vào SFT": curated["clean"],
                "Số mẫu chỉnh sửa không đưa vào SFT": len(repairs) - curated["clean"],
            },
            "retry_counts": {
                "Bật chạy lại": retry_timeouts,
                "Timeout mỗi lần (giây)": TIMEOUT,
                "Giới hạn số dòng mỗi lần thử lại": RETRY_ROW_LIMIT,
                "Số câu thử chạy lại": sum(retried.values()),
                "SQL chạy ổn định": retried["stable"],
                "Mẫu clean được khôi phục": sum(
                    i["status"] == "clean"
                    and i["verification"][0] == "stable"
                    and "curated_repair" not in i
                    for i in decisions
                ),
                **{f"Trạng thái {key}": count for key, count in sorted(retried.items())},
            },
        },
        metadata,
        dev_metadata,
        dev_rows,
    )
