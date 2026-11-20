"""Human review of hand labels: the error analysis and the translation check.

Each task reads a sample and Claude's first-pass labels from its folder under
outputs/ and writes the reviewer's labels to review.jsonl there, one line per
example, rewritten in full on every save. A fixed, stratified subset of 30
examples per task is labelled blind: the first label saved for it, before
Claude's label is shown, is kept separately for the agreement figures.

    errors       outputs/error_analysis/      scripts/error_sample.py
    translation  outputs/translation_check/   scripts/translation_sample.py
"""

from __future__ import annotations

import json
import os
import random
import tempfile
import time
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from threading import Lock

from vitext2sql.data import ROOT

BLIND_TOTAL = 30
MAX_NOTE = 1_000


@dataclass
class Task:
    name: str
    title: str
    folder: Path
    field: str  # name of the main label in labels.jsonl
    choices: dict[str, str]
    flags: dict[str, str]
    strata: tuple[str, ...]  # sample fields the blind subset is balanced over
    hidden: tuple[str, ...] = ()  # sample fields never sent to the page
    seed: str = "blind-20261120"

    def __post_init__(self):
        self.lock = Lock()

    @property
    def sample(self) -> Path:
        return self.folder / "sample.jsonl"

    @property
    def labels(self) -> Path:
        return self.folder / "labels.jsonl"

    @property
    def review(self) -> Path:
        return self.folder / "review.jsonl"

    def key(self, row: dict) -> str:
        return "/".join(str(row[f]) for f in self.strata) + "/" + row["id"]

    def available(self) -> bool:
        return self.sample.is_file() and self.labels.is_file()

    @cached_property
    def items(self) -> tuple[dict, ...]:
        labels = {self.key(row): row for row in _read(self.labels)}
        items = []
        for row in _read(self.sample):
            label = labels.get(self.key(row))
            if label is None:
                raise RuntimeError(f"no Claude label for {self.key(row)} in {self.labels}")
            claude = {"label": label[self.field], "note": label.get("note", "")}
            claude |= {f: bool(label.get(f)) for f in self.flags}
            if "count_zero" in label:
                claude["count_zero"] = label["count_zero"]
            shown = {k: v for k, v in row.items() if k not in self.hidden}
            items.append(shown | {"key": self.key(row), "claude": claude})
        cells: dict[tuple, list[str]] = {}
        for item in items:
            cells.setdefault(tuple(item[f] for f in self.strata), []).append(item["key"])
        rng = random.Random(self.seed)
        per_cell = -(-BLIND_TOTAL // len(cells))  # ceiling
        pool = sorted(
            k
            for cell in sorted(cells)
            for k in rng.sample(cells[cell], min(per_cell, len(cells[cell])))
        )
        blind = set(rng.sample(pool, min(BLIND_TOTAL, len(pool))))
        return tuple(item | {"blind_subset": item["key"] in blind} for item in items)

    def reviews(self) -> dict[str, dict]:
        return {row["key"]: row for row in _read(self.review)}

    def state(self) -> dict:
        with self.lock:
            reviews = self.reviews()
        return {
            "task": self.name,
            "title": self.title,
            "choices": self.choices,
            "flags": self.flags,
            "items": list(self.items),
            "reviews": reviews,
            "summary": self.summary(reviews),
        }

    def summary(self, reviews: dict[str, dict]) -> dict:
        items = {item["key"]: item for item in self.items}
        blind = [r for r in reviews.values() if r.get("blind")]
        return {
            "total": len(items),
            "reviewed": len(reviews),
            "blind_total": sum(item["blind_subset"] for item in items.values()),
            "blind_done": len(blind),
            "blind_agree": sum(
                r["blind"]["label"] == items[r["key"]]["claude"]["label"] for r in blind
            ),
            "changed": sum(
                r["label"] != items[r["key"]]["claude"]["label"] for r in reviews.values()
            ),
        }

    def validate(self, payload: dict) -> dict:
        item = {i["key"]: i for i in self.items}.get(payload.get("key"))
        if item is None:
            raise ValueError("Không tìm thấy câu này trong mẫu.")
        label = {"label": payload.get("label")}
        if label["label"] not in self.choices:
            raise ValueError("Nhãn không hợp lệ.")
        for flag in self.flags:
            if not isinstance(payload.get(flag), bool):
                raise ValueError("Cờ không hợp lệ.")
            label[flag] = payload[flag]
        note = payload.get("note", "")
        if not isinstance(note, str) or len(note) > MAX_NOTE:
            raise ValueError(f"Ghi chú tối đa {MAX_NOTE:,} ký tự.")
        if not isinstance(payload.get("blind"), bool):
            raise ValueError("Trạng thái gán mù không hợp lệ.")
        if payload["blind"] and not item["blind_subset"]:
            raise ValueError("Câu này không thuộc tập gán mù.")
        return {"item": item, "label": label, "note": note.strip(), "blind": payload["blind"]}

    def save(self, payload: dict) -> dict:
        """Store one review. The blind label comes from the first save made blind."""
        checked = self.validate(payload)
        item = checked["item"]
        with self.lock:
            reviews = self.reviews()
            blind = reviews.get(item["key"], {}).get("blind")
            if blind is None and checked["blind"]:
                blind = checked["label"]
            reviews[item["key"]] = {
                "key": item["key"],
                "id": item["id"],
                **{f: item[f] for f in self.strata},
                **checked["label"],
                self.field: checked["label"]["label"],
                "note": checked["note"],
                "blind": blind,
                "updated": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            }
            self._write(reviews)
            return {"review": reviews[item["key"]], "summary": self.summary(reviews)}

    def _write(self, reviews: dict[str, dict]) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.folder, prefix=".review-", suffix=".jsonl")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            for item in self.items:
                if item["key"] in reviews:
                    f.write(json.dumps(reviews[item["key"]], ensure_ascii=False) + "\n")
        os.replace(tmp, self.review)


def _read(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


TASKS = {
    task.name: task
    for task in (
        Task(
            name="errors",
            title="Lỗi của mô hình",
            folder=ROOT / "outputs" / "error_analysis",
            field="category",
            choices={
                "schema": "Chọn sai cột hoặc bảng",
                "filter": "Thiếu, thừa hoặc sai điều kiện lọc, kể cả giá trị viết khác dạng lưu",
                "join": "Nối sai bảng, sai khóa nối hoặc thiếu điều kiện nối",
                "aggregation": "Sai hàm gộp, thiếu GROUP BY hoặc DISTINCT",
                "structure": "Sai cấu trúc logic: giao (cả A và B), phủ định, lượng từ, tự nối",
                "order_limit": "Sai sắp xếp hoặc cực trị",
                "output": "Cột trả về thừa, thiếu, khác thứ tự hoặc khác định dạng",
                "evidence": "Không theo hoặc hiểu sai kiến thức ngoài (ViBIRD)",
                "question": "Câu hỏi tiếng Việt dịch sai, mất ý hoặc không phải câu hỏi",
                "gold": "SQL chuẩn sai, quá khắt khe hoặc câu hỏi mơ hồ; câu dự đoán hợp lý",
            },
            flags={
                "acceptable": "Câu trả lời chấp nhận được",
                "vietnamese": "Lỗi dính tới tiếng Việt",
            },
            strata=("model", "dataset"),
        ),
        Task(
            name="translation",
            title="Chất lượng bản dịch",
            folder=ROOT / "outputs" / "translation_check",
            field="quality",
            choices={
                "ok": "Đúng nghĩa với bản gốc",
                "minor": "Vụng hoặc dùng từ lỏng, nhưng SQL đúng không đổi",
                "meaning": "Mất, thêm hoặc đổi một ràng buộc: SQL đúng sẽ khác",
                "broken": "Không dùng được: không phải câu hỏi, lẫn ngôn ngữ khác",
            },
            flags={
                "term": "Thuật ngữ hoặc tên cần giữ nguyên bị dịch sai",
                "evidence": "Lỗi nằm ở kiến thức ngoài (evidence)",
            },
            strata=("dataset", "split"),
            hidden=("outcome", "sources", "pool_sizes"),  # labels must not see model results
        ),
    )
}
